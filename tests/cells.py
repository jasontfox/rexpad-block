"""Capture the graphics cell sampler on a disposable Rex server."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import tempfile
import time

from graphics_fixtures import HEIGHT, WIDTH, pattern
from smoke import KIND, Lab, SOURCE, until


SGR = re.compile(r"\x1b\[([0-9;:]*)m")
THEME_METHOD = "com.superlogical.terminal.set_theme"
STYLE_IDS = tuple(f"S{index:02d}" for index in range(1, 18))


def pixel_sources(root):
    rgba = pattern("A", 0)
    red = bytes(channel * rgba[index + 3] // 255
                for index in range(0, len(rgba), 4)
                for channel in rgba[index:index + 3])
    ring = bytes(value for y in range(HEIGHT) for x in range(WIDTH)
                 for value in [255 if x >= 16 and
                               49 <= (x - 15.5)**2 + (y - 11.5)**2 <= 100 else 0] * 3)
    sources = {}
    arrays = []
    for name, rgb in (("pattern", red), ("ring", ring)):
        assert len(rgb) == WIDTH * HEIGHT * 3
        pixels = [rgb[index:index + 3] for index in range(0, len(rgb), 3)]
        colors = len(set(pixels))
        sources[name] = {
            "width": WIDTH, "height": HEIGHT, "sha256": hashlib.sha256(rgb).hexdigest(),
            "distinct_colors": colors,
            "available_colors": {"5": 256**3, "6": 2, "7": 2, "8": 4},
        }
        arrays.append("{" + ",".join(f'"#{pixel.hex()}"' for pixel in pixels) + "}")
    (root / "pixels.lua").write_text("return {" + ",\n".join(arrays) + "}\n")
    return sources


def call(lab, pane, method):
    return json.loads(lab.rx("block", "call", *lab.target(pane), method))


def vt_capture(lab, pane):
    return lab.rx("block", "capture", *lab.target(pane), "--format=vt", "--trim")


def escaped(vt):
    return vt.replace("\x1b", "<ESC>")


def page_capture(lab, pane, page, seq):
    return until(f"page {page} sequence {seq}", lambda: lab.capture(pane),
                 lambda screen: screen.partition("\n")[0] == f"P{page} #{seq}", 10)


def key(lab, pane, value):
    lab.rx("block", "send-key", *lab.target(pane), value)


def sample_sgr(vt, style_id):
    """Track SGR through the start of Aa09 on the matching labeled row."""
    state = {}
    groups = {
        1: "bold", 2: "dim", 3: "italic", 4: "underline", 5: "blink",
        6: "blink", 7: "reverse", 8: "conceal", 9: "strike",
    }
    resets = {22: ("bold", "dim"), 23: ("italic",), 24: ("underline",),
              25: ("blink",), 27: ("reverse",), 28: ("conceal",), 29: ("strike",),
              39: ("fg",), 49: ("bg",)}
    for row in vt.splitlines():
        plain = SGR.sub("", row)
        limit = plain.index("Aa09") if plain.startswith(style_id + " ") else None
        removed = 0
        for match in SGR.finditer(row):
            if limit is not None and match.start() - removed > limit:
                break
            removed += len(match[0])
            tokens = iter(match[1].split(";"))
            for token in tokens:
                code = int(token.split(":")[0] or "0")
                if code == 0:
                    state.clear()
                elif code in resets:
                    for group in resets[code]:
                        state.pop(group, None)
                elif code in (38, 48):
                    if ":" not in token:
                        mode = next(tokens)
                        count = {"2": 3, "5": 1}[mode]
                        token = ";".join([token, mode, *(next(tokens) for _ in range(count))])
                    state["fg" if code == 38 else "bg"] = token
                elif 30 <= code <= 37 or 90 <= code <= 97:
                    state["fg"] = token
                elif 40 <= code <= 47 or 100 <= code <= 107:
                    state["bg"] = token
                else:
                    state[groups.get(code, code)] = token
        if limit is not None:
            return list(state.values())
    raise AssertionError(f"Missing sample {style_id}")


def style_effects(vt, styles):
    assert tuple(style["id"] for style in styles) == STYLE_IDS, styles
    states = {style_id: sample_sgr(vt, style_id) for style_id in STYLE_IDS}
    effects = {}
    for style in styles:
        style_id = style["id"]
        baseline = "S05" if style_id == "S17" else "S01"
        assert style["status"] in ("accepted", "rejected"), style
        verdict = style["status"]
        if verdict == "accepted":
            verdict = "changed" if set(states[style_id]) != set(states[baseline]) else "unchanged"
        effects[style_id] = {"sgr": states[style_id], "baseline": baseline, "verdict": verdict}
    assert not states["S01"], states
    assert "48;2;32;64;96" in states["S05"], states
    assert {"1", "38;2;255;204;51", "48;2;32;64;96"} <= set(states["S13"]), states
    assert all(effects[style_id]["verdict"] == "changed" for style_id in ("S05", "S13")), effects
    return effects


def checked_sgr(vt):
    assert not any(ord(char) < 32 and char != "\n" for char in SGR.sub("", vt)), repr(vt)
    return [SGR.findall(line) for line in vt.splitlines()]


def contrast_ratio():
    def luminance(rgb):
        channels = [value / 255 for value in rgb]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055)**2.4
                  for v in channels]
        return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))

    return round((luminance((255, 204, 51)) + 0.05) /
                 (luminance((32, 64, 96)) + 0.05), 3)


def inventory(lab, pane):
    inspected = lab.rx("block", "inspect", "-s", pane[0], pane[2])
    block_help = lab.rx("block", "--help")
    session_help = lab.rx("session", "--help")
    api = lab.rx("api", "ls")
    methods = {"set_theme", "input", "write", "selection_copied", "clipboard_read"}
    block_methods = [line.split()[0] for line in inspected.splitlines()
                     if line.split() and line.split()[0] in methods]
    api_methods = re.findall(
        r"^\S+\s+(com\.superlogical\.terminal\.(?:set_theme|input|input_mode))\s", api, re.M)
    api_methods += [line.split()[0] for line in api.splitlines()
                    if line.split() and line.split()[0] in {"block.event", "client.key"}]
    assert "send-key" in block_help and "focus" in block_help
    return {
        "block_methods_and_events": sorted(block_methods),
        "api_methods": sorted(api_methods),
        "selection": "No selection injection method in block inspect, CLI help or API list",
        "session_theme": "No session theme setter in CLI help or API list"
        if "theme" not in session_help else "Session CLI advertises theme support",
        "client_checks": ["touch", "selection", "font appearance", "scale", "transparency",
                          "client theme", "flicker", "smoothness"],
    }


def theme_trials(lab, pane, gaps):
    if THEME_METHOD not in gaps["api_methods"]:
        gaps["block_theme"] = "Unavailable"
        return {}
    schema = lab.rx("api", "describe", THEME_METHOD)
    assert all(f'"{key}"' in schema for key in ("scheme", "foreground", "background")), schema
    themes = {}
    for scheme, fg, bg in (("light", "#202020", "#f8f8f8"), ("dark", "#f8f8f8", "#202020")):
        request = {"block_id": pane[2], "args": {
            "scheme": scheme, "foreground": fg, "background": bg,
        }}
        try:
            lab.rx("api", "call", "-s", pane[0], THEME_METHOD, json.dumps(request))
        except subprocess.CalledProcessError as error:
            if "(status=409 code=conflict)" not in error.stderr:
                raise
            status = "conflict"
        else:
            status = "accepted"
        vt = vt_capture(lab, pane)
        checked_sgr(vt)
        assert SGR.sub("", vt).partition("\n")[0] == "P1 #5"
        themes[scheme] = {"status": status, "foreground": fg, "background": bg, "vt": escaped(vt)}
    return themes


def interaction(lab, pane, initial_vt):
    try:
        lab.rx("block", "focus", "-s", pane[0], pane[2])
    except subprocess.CalledProcessError as error:
        if "(status=409 code=conflict)" not in error.stderr:
            raise
        focus = "conflict"
    else:
        focus = "accepted"
    before = initial_vt.splitlines()[3]
    assert "Select" in before and "7" not in SGR.findall(before), before
    key(lab, pane, "j")
    selected = until("reverse selection at row 4", lambda: vt_capture(lab, pane),
                     lambda vt: vt.splitlines()[3] != before and
                     "7" in SGR.findall(vt.splitlines()[3]), 10)
    selected_text = lab.capture(pane)
    assert selected_text.splitlines()[3] == "Select", selected_text
    exercise = call(lab, pane, "exercise")
    assert exercise == {"selected": True, "moved": True}, exercise

    observations = []
    started = time.monotonic()
    key(lab, pane, "m")

    def observe_step():
        report = call(lab, pane, "report")
        step = report["steps"]
        if step and (not observations or step != observations[-1]["step"]):
            observations.append({"step": step, "elapsed_ms": (time.monotonic() - started) * 1000})
        return report

    completed = until("motion completion", observe_step, lambda report: report["steps"] == 4, 10)
    final_text = until("final 100% capture", lambda: lab.capture(pane),
                       lambda text: "[~] 100%" in text, 10)
    assert selected_text.splitlines()[0] == final_text.splitlines()[0] == "P4 #20"
    time.sleep(1)
    idle_requests = call(lab, pane, "report")["requests"] - completed["requests"]
    assert idle_requests == 0, idle_requests
    motion = {
        "focus": focus, "steps": completed["steps"], "observations": observations,
        "skipped": sorted(set(range(1, 5)) - {sample["step"] for sample in observations}),
        "idle_requests": idle_requests, "selected_text": selected_text,
        "selected_vt": escaped(selected), "final_text": final_text,
    }
    return exercise, motion


def observe(lab):
    until("plugin availability", lambda: lab.rx("block", "types"),
          lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                            for line in types.splitlines()), 10)
    pane = lab.pane()
    page_capture(lab, pane, 1, 0)
    initial = call(lab, pane, "report")
    assert (initial["page"], initial["seq"], initial["requests"]) == (1, 0, 0), initial
    gaps = inventory(lab, pane)
    pages = []
    seq = 0
    for page in range(1, 9):
        elapsed = []
        for _ in range(5):
            started = time.monotonic()
            key(lab, pane, str(page))
            seq += 1
            screen = page_capture(lab, pane, page, seq)
            elapsed.append((time.monotonic() - started) * 1000)
        vt = vt_capture(lab, pane)
        assert SGR.sub("", vt).partition("\n")[0] == f"P{page} #{seq}", repr(vt)
        assert all(ord(char) >= 32 or char == "\n" for char in screen), repr(screen)
        pages.append({
            "page": page, "text": screen, "vt": escaped(vt),
            "bytes": len(vt.encode("utf-8")), "sgr": checked_sgr(vt),
            "median_ms": statistics.median(elapsed), "max_ms": max(elapsed),
        })
        if page == 1:
            themes = theme_trials(lab, pane, gaps)
            effects = style_effects(vt, call(lab, pane, "report")["styles"])
        elif page == 4:
            exercise, motion = interaction(lab, pane, vt)
    return {
        "pages": pages, "report": call(lab, pane, "report"), "exercise": exercise,
        "motion": motion, "gaps": gaps, "style_effects": effects, "themes": themes,
        "contrast": {"foreground": "#ffcc33", "background": "#204060", "ratio": contrast_ratio()},
    }


def run():
    if os.geteuid() == 0:
        raise RuntimeError("Run the cell sampler as an unprivileged user.")
    root = None
    try:
        with tempfile.TemporaryDirectory(prefix="rexpad-cells-") as temp:
            root = Path(temp)
            lab = Lab(root)
            shutil.copyfile(SOURCE / "tests/cells.lua", lab.module)
            sources = pixel_sources(root)
            try:
                lab.start()
                result = observe(lab)
            finally:
                if hasattr(lab, "server"):
                    lab.stop()
                    assert lab.server.poll() is not None, "Private Rex server still running"
    finally:
        if root is not None:
            assert not root.exists() and not (root / "sock").exists(), "Private Rex state remains"
    result.update(sources=sources, cleanup=True)
    exported = json.dumps(result)
    assert str(root) not in exported
    assert not re.search(r'(?:block|session|window):[0-9a-f-]{36}', exported)
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True, ensure_ascii=False))
