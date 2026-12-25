"""Compare ten checklist views on disposable Rex servers."""

import json
from pathlib import Path
import re
import shutil
from statistics import median
from tempfile import TemporaryDirectory
from time import monotonic

from graphics_fixtures import feed
from smoke import KIND, SOURCE, Lab, until
from viewer import highlighted, keypress, styled_chars


MODES = ("baseline", "quiet", "mark", "shade", "gap", "circle", "right",
         "indent", "restrained", "rich")
FULL = ("baseline", "restrained", "rich")
VIEW_IMPORT = 'require("rexpad_view")'
VIEW = Path(__file__).with_name("treatment_view.lua")
PROBE = """
        treatments = function(self)
            assert(self.cache.status == "ready")
            local groups = self.cache.groups
            local tiny = {width = 1, height = 1}
            function tiny:print(x, y, text)
                assert(x == 1 and y == 1 and self.text == nil)
                self.text = text
            end
            view.draw(tiny, view.layout(groups, 1), "unavailable")
            assert(tiny.text == "U")

            local metrics = {}
            for _, width in ipairs({20, 32, 48, 80, 120}) do
                local lines = view.layout(groups, width)
                local count, overflow = view.visible(lines, 1, 12)
                local total, shown, texts = {}, {}, {}
                for i, line in ipairs(lines) do
                    assert(rex.text.width(line.text) <= width, "layout overflow")
                    if line.kind == "task" then
                        total[line.id] = (total[line.id] or 0) + 1
                        if i <= count then
                            shown[line.id] = (shown[line.id] or 0) + 1
                        end
                    end
                    if i <= count then
                        texts[#texts + 1] = line.text
                    end
                end
                if overflow then
                    texts[#texts + 1] = "..."
                end
                local complete, wrapped, continuations = 0, 0, 0
                for id, rows in pairs(total) do
                    if shown[id] == rows then
                        complete = complete + 1
                    end
                    if rows > 1 then
                        wrapped = wrapped + 1
                        continuations = continuations + rows - 1
                    end
                end
                local last, hidden = lines[count], lines[count + 1]
                if last and hidden and last.id and last.id == hidden.id then
                    assert(shown[last.id] < total[last.id])
                end
                metrics[tostring(width)] = {
                    lines = texts, complete = complete, wrapped = wrapped,
                    continuations = continuations,
                }
            end
            return metrics
        end,
"""
GRID_KEYS = ("columns", "rows", "cell_width_px", "cell_height_px")
CONTROL = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]")


def install(lab, mode):
    shutil.copyfile(VIEW, lab.root / VIEW.name)
    view = f'require("treatment_view")({VIEW_IMPORT}, {json.dumps(mode)})'
    nav = lab.root / "rexpad_nav.lua"
    original = nav.read_text()
    assert original.count(VIEW_IMPORT) == 1
    nav.write_text(original.replace(VIEW_IMPORT, view))

    source = (SOURCE / "rexpad.lua").read_text()
    methods = "    methods = {\n"
    assert source.count(methods) == 1
    lab.module.write_text(f"local view = {view}\n" + source.replace(methods, methods + PROBE))


def wait_text(lab, pane, *parts, absent=()):
    return until(f"screen with {parts!r}, excluding {absent!r}", lambda: lab.capture(pane),
                 lambda frame: all(part in frame for part in parts)
                 and all(part not in frame for part in absent))


def capture_vt(lab, pane):
    return lab.rx("block", "capture", *lab.target(pane), "--format=vt", "--trim")


def record(lab, pane, name):
    plain = wait_text(lab, pane, f"{name}-0 Read notes")
    vt = capture_vt(lab, pane).replace("\x1b", "<ESC>")
    size = json.loads(lab.rx("block", "call", *lab.target(pane), "size"))
    widths = json.loads(lab.rx("block", "call", *lab.target(pane), "treatments"))
    grid = {key: size[key] for key in GRID_KEYS}
    if name == "long":
        assert all(part in plain for part in ("Cafe\u0301", "東京", "🚀", "שלום")), plain
        assert all(width["complete"] < 45 for width in widths.values()), widths
    assert all(not CONTROL.search(frame) for frame in (plain, vt)), (plain, vt)
    return {"text": plain, "vt": vt, "grid": grid, "widths": widths}


def timing(lab, pane):
    samples = []
    for index in range(1, 6):
        update = feed("short", index)
        started = monotonic()
        lab.write(update)
        wait_text(lab, pane, f"short-{index} Read notes",
                  absent=(f"short-{index - 1} Read notes",))
        samples.append((monotonic() - started) * 1000)
    return {
        "samples_ms": samples, "median_ms": median(samples), "max_ms": max(samples),
        "over_one_second": sum(sample > 1000 for sample in samples),
        "vt_bytes": len(capture_vt(lab, pane).encode("utf-8")),
    }


def selected_row(lab, pane, label):
    assert highlighted(lab, pane) == "a"
    row, hits = [], []
    for char, underline, reverse in styled_chars(capture_vt(lab, pane) + "\n"):
        if char == "\n":
            if label in "".join(row):
                assert hits == ["a"], (label, hits)
                return
            row, hits = [], []
        else:
            row.append(char)
            if underline and reverse:
                hits.append(char)
    raise AssertionError(f"Selected row missing: {label}")


def behavior(lab, pane):
    checks = {}
    keypress(lab, pane, "j")
    wait_text(lab, pane, "long-0 Read notes", absent=("Review",))
    checks["scroll"] = True

    keypress(lab, pane, "j", "j")
    wait_text(lab, pane, "Pinned", absent=("Check rendering",))
    keypress(lab, pane, "f")
    wait_text(lab, pane, "Check rendering")
    checks["follow"] = True

    changed = feed("long", 0)
    changed["groups"][0]["items"][1]["status"] = "done"
    changed["groups"][2]["items"][-1].update(status="active", text="FINAL ACTIVE")
    lab.write(changed)
    wait_text(lab, pane, "FINAL ACTIVE", absent=("long-0 Read notes", "Check rendering"))
    keypress(lab, pane, "g")
    wait_text(lab, pane, "long-0 Read notes", absent=("FINAL ACTIVE",))
    keypress(lab, pane, "f")
    wait_text(lab, pane, "FINAL ACTIVE", absent=("long-0 Read notes",))
    checks["active_change"] = True

    keypress(lab, pane, "ctrl+f", "a")
    wait_text(lab, pane, "1/44 a", "long-0 Read notes")
    selected_row(lab, pane, "long-0 Read notes")
    keypress(lab, pane, "enter")
    wait_text(lab, pane, "1/44 a", "long-0 Read notes")
    checks["search"] = True

    keypress(lab, pane, "n")
    wait_text(lab, pane, "2/44 a", "Compare the narrow display", absent=("1/44 a",))
    selected_row(lab, pane, "Compare the narrow display")
    checks["cycle"] = True

    keypress(lab, pane, "escape")
    wait_text(lab, pane, absent=("1/44 a", "2/44 a"))
    keypress(lab, pane, "g")
    wait_text(lab, pane, "long-0 Read notes", absent=("FINAL ACTIVE", "2/44 a"))
    keypress(lab, pane, "f")
    wait_text(lab, pane, "FINAL ACTIVE", absent=("long-0 Read notes", "2/44 a"))
    checks["escape"] = True

    lab.write(b"{")
    warning = wait_text(lab, pane, "Unavailable")
    assert warning.splitlines()[0] == "Unavailable"
    checks["warning"] = True

    recovered = feed("short", 0)
    recovered["groups"][0]["items"][0]["text"] = "Safe\x1b[31m\x7fDEL\x85Done"
    lab.write(recovered)
    plain = wait_text(lab, pane, "Safe [31m DEL Done", absent=("Unavailable",))
    vt = capture_vt(lab, pane)
    assert not CONTROL.search(plain)
    assert "Safe [31m DEL Done" in vt and "<ESC>[31m" not in vt.replace("\x1b", "<ESC>")
    assert not CONTROL.search(vt.replace("\x1b", ""))
    checks["recovery"] = True
    return checks


def experiment(lab, mode):
    until("plugin availability", lambda: lab.rx("block", "types"),
          lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                            for line in types.splitlines()))
    lab.write(feed("short", 0))
    pane = lab.pane()
    result = {"short": record(lab, pane, "short")}
    if mode in FULL:
        result["timing"] = timing(lab, pane)
    lab.write(feed("long", 0))
    result["long"] = record(lab, pane, "long")
    if mode in FULL:
        result["checks"] = behavior(lab, pane)
    return result


def run():
    modes = {}
    grid = None
    for mode in MODES:
        root = None
        try:
            with TemporaryDirectory(prefix="rexpad-treatments-") as temp:
                root = Path(temp)
                lab = Lab(root)
                install(lab, mode)
                try:
                    lab.start()
                    modes[mode] = experiment(lab, mode)
                finally:
                    if hasattr(lab, "server"):
                        lab.stop()
                        assert lab.server.poll() is not None
        finally:
            if root is not None:
                assert not root.exists()
                assert not (root / "sock").exists()
        for record_type in ("short", "long"):
            observed = modes[mode][record_type]["grid"]
            if grid is None:
                grid = observed
            assert observed == grid, (mode, record_type, observed, grid)
    return {"modes": modes, "cleanup": True}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2, sort_keys=True))
