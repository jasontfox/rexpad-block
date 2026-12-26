"""Check Rich checklist navigation and rendering on a private native Rex server."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rich import (ACTIVE_BG, ACTIVE_FG, BOLD, FILL_BG, FILL_FG, REVERSE,
                  UNDERLINE, chars, expect_style, heading, styled_row)
from smoke import SOURCE, Lab, snapshot, until
from treatments import capture_vt
from viewer import check_log, keypress, paste, ready


DRAW = """
local draw = nav.draw
nav.draw = function(self, frame)
    local geometry = self.cache.geometry
    if not geometry then
        draw(self, frame)
        return
    end
    local bounded = { width = geometry.width, height = geometry.height }
    local rows, ends = {}, {}
    for y = 1, bounded.height do
        rows[y], ends[y] = "", 0
    end
    function bounded:print(x, y, content)
        assert(y >= 1 and y <= self.height and x > ends[y])
        local text = tostring(content)
        local width = rex.text.width(text)
        assert(x >= 1 and x <= self.width and x + width - 1 <= self.width)
        rows[y] = rows[y] .. string.rep(" ", x - ends[y] - 1) .. text
        ends[y] = x + width - 1
        if y <= frame.height and x <= frame.width then
            if ends[y] <= frame.width then
                frame:print(x, y, content)
            else
                -- Keep original styles on runs that fit the native grid.
                frame:print(x, y, rex.text.truncate(text, frame.width - x + 1))
            end
        end
    end
    draw(self, bounded)
    self.cache.render = {
        width = bounded.width, height = bounded.height, rows = rows, ends = ends,
        physical_width = frame.width, physical_height = frame.height,
    }
end
"""
METHODS = """
        set_geometry = {
            args = { width = "integer", height = "integer" },
            run = function(self, args)
                self.cache.geometry = args
                self:redraw()
                return args
            end,
        },
        render = function(self)
            return self.cache.render or {}
        end,
"""

WIDTHS = (*range(1, 9), 20, 32, 34, 48, 80, 120)
NARROW = ("1", "10", "100", "100%", " 100%", "P 100%", "Pl 100%", "Pla 100%")
MIXED = "東京 é 👩‍💻 مرحبا"
WRAPPED = "é 👩‍💻 東京 abcdefghijklmnopqr B C D"
CLIPPED = "東京 👩‍💻 é " + "q" * 30 + "BCD"


def install(lab):
    source = (SOURCE / "rexpad.lua").read_text()
    for anchor, addition in (('local nav = require("rexpad_nav")\n', DRAW),
                             ("    methods = {\n", METHODS)):
        assert source.count(anchor) == 1
        source = source.replace(anchor, anchor + addition)
    lab.module.write_text(source)


def call(lab, pane, method, *args):
    return json.loads(lab.rx("block", "call", *lab.target(pane), method, *args))


def resize(lab, pane, width, height):
    geometry = {"width": width, "height": height}
    result = call(lab, pane, "set_geometry", json.dumps(geometry))
    assert result == geometry, result
    return until(f"layout {width} × {height}", lambda: call(lab, pane, "render"),
                 lambda report: all(report.get(k) == v for k, v in geometry.items()))


def rows(lab, pane, description, accepts):
    return until(description, lambda: call(lab, pane, "render")["rows"], accepts)


def sweep(lab, pane):
    for width in (*WIDTHS, *reversed(WIDTHS[:-1])):
        report = resize(lab, pane, width, 12)
        expected = NARROW[width - 1] if width <= 8 else heading("Planning", 100, width)
        lines, ends = report["rows"], report["ends"]
        assert lines[0] == expected and ends[0] == width, (width, report)
        assert all(end <= width for end in ends), report
        if width == 6:
            assert lines[2] == "  100%", report
        if width in (7, 8):
            assert lines[2] == "東" + " " * (width - 6) + "100%", report
        if width == 20:
            assert lines[2] == "東京            100%", report
            assert lines[3:5] == ["○ " + MIXED, "  Safe [31m DEL Done"], report
        if width >= 32:
            assert lines[2].startswith("東京 ") and lines[2].endswith("100%"), report
            label = "○ " + MIXED
            if width in (32, 34):
                assert lines[3:5] == [label + " Safe [31m DEL", "  Done"], report
            else:
                assert lines[3] == label + " Safe [31m DEL Done", report
    resize(lab, pane, 32, 12)


def native(lab, pane, footer=None):
    vt = until(f"native footer {footer!r}", lambda: capture_vt(lab, pane),
               lambda value: (value.splitlines()[-1].endswith(footer) if footer else
                              value and "BCD" not in value.splitlines()[-1]))
    return [styled_row(line) for line in vt.splitlines()]


def highlights(line):
    return chars([cell for cell in line if UNDERLINE in cell[1]])


def search(lab, pane):
    data = {
        "next_id": 5,
        "groups": [
            {"title": "ABCDE", "progress": 0.0625, "items": []},
            {"title": CLIPPED, "items": [
                {"id": 1, "status": "active", "text": WRAPPED},
                {"id": 2, "status": "done", "text": "Original credit"},
                {"id": 3, "status": "pending", "text": "Original denominator"},
                {"id": 4, "status": "pending", "text": "More original denominator"},
            ]},
        ],
    }
    lab.write(data)
    keypress(lab, pane, "home")
    before = rows(lab, pane, "unfiltered original progress",
                  lambda lines: lines[0] == heading("ABCDE", 6, 32)
                  and lines[2].endswith("38%"))
    report = call(lab, pane, "render")
    assert report["physical_width"] >= 32 and report["physical_height"] >= 12, report
    original = native(lab, pane)
    keypress(lab, pane, "[Slash]")
    paste(lab, pane, "BCD", event=True)
    rows(lab, pane, "three matches", lambda lines: lines[-1] == "1/3 BCD")
    first = native(lab, pane, "1/3 BCD")
    expect_style(first[0][:1], (BOLD, REVERSE))
    assert highlights(first[0]) == "BCD", first[0]
    expect_style(first[0][1:4], (BOLD, REVERSE, UNDERLINE))
    expect_style(first[0][4:], (BOLD, REVERSE))

    keypress(lab, pane, "down")
    second = native(lab, pane, "2/3 BCD")
    expect_style(second[0][:1], (BOLD,), FILL_FG, FILL_BG)
    expect_style(second[0][1:2], (BOLD, UNDERLINE), FILL_FG, FILL_BG)
    expect_style(second[0][2:4], (BOLD, UNDERLINE))
    expect_style(second[0][4:], (BOLD,))
    assert second[1] == [], second[1]
    assert chars(second[2]) == before[2] and chars(second[2]).endswith("38%"), second[2]
    expect_style(second[2], (BOLD, REVERSE))
    assert "".join(map(highlights, second[3:5])) == "BCD", second
    for line in second[3:5]:
        for cell in line:
            attrs = (BOLD, UNDERLINE) if UNDERLINE in cell[1] else (BOLD,)
            expect_style([cell], attrs, ACTIVE_FG, ACTIVE_BG)

    keypress(lab, pane, "down")
    third = native(lab, pane, "3/3 BCD")
    assert [highlights(line) for line in third[3:5]] == ["B", "CD"], third
    for line in third[3:5]:
        for cell in line:
            attrs = (BOLD, REVERSE, UNDERLINE) if UNDERLINE in cell[1] else (BOLD, REVERSE)
            expect_style([cell], attrs)
    keypress(lab, pane, "enter", "n")
    native(lab, pane, "1/3 BCD")
    keypress(lab, pane, "shift+n")
    native(lab, pane, "3/3 BCD")
    small = resize(lab, pane, 32, 3)
    assert small["rows"][0].startswith("▶") and small["rows"][-1] == "3/3 BCD", small
    wide = resize(lab, pane, 120, 12)
    assert wide["rows"][2].startswith(CLIPPED) and wide["rows"][3] == "▶ " + WRAPPED, wide
    assert wide["rows"][-1] == "3/3 BCD", wide
    resize(lab, pane, 32, 12)
    keypress(lab, pane, "escape")
    rows(lab, pane, "restored full rows", lambda lines: lines == before)
    assert native(lab, pane) == original

    keypress(lab, pane, "[Slash]")
    query = "\u0301 💻"
    paste(lab, pane, query, event=True)
    unicode = native(lab, pane, "1/2 " + query)
    assert highlights(unicode[0]) == "👩‍💻é", unicode[0]
    assert highlights(unicode[1]) == "é👩‍💻", unicode[1]
    keypress(lab, pane, "escape")
    rows(lab, pane, "restored after Unicode query", lambda lines: lines == before)
    assert native(lab, pane) == original


def follow_and_warning(lab, pane):
    data = snapshot("Follow", tuple(f"Task {i:02}" for i in range(1, 25)))
    items = data["groups"][0]["items"]
    items[1]["id"], items[8]["id"] = items[8]["id"], items[1]["id"]
    items[1]["status"] = items[8]["status"] = "active"
    resize(lab, pane, 32, 5)
    lab.write(data)
    rows(lab, pane, "first active by source order",
         lambda lines: "▶ Task 02" in lines and "▶ Task 09" not in lines)
    keypress(lab, pane, "end")
    rows(lab, pane, "manual scroll suspends follow",
         lambda lines: "○ Task 24" in lines and "▶ Task 02" not in lines)
    lab.rx("block", "send", *lab.target(pane), "\x1b[<64;10;3M")
    rows(lab, pane, "wheel moves up one row",
         lambda lines: lines[0] == "○ Task 19" and lines[-1] == "...")
    keypress(lab, pane, "f")
    rows(lab, pane, "follow resumes", lambda lines: lines[0] == "▶ Task 02")
    items[1]["status"] = "pending"
    lab.write(data)
    rows(lab, pane, "active ID changes", lambda lines: lines[0] == "▶ Task 09")
    small = resize(lab, pane, 32, 2)
    assert small["rows"] == ["▶ Task 09", "..."], small

    keypress(lab, pane, "[Slash]")
    lab.write(b"invalid snapshot")
    lab.expect(pane, "unavailable")
    tiny = resize(lab, pane, 8, 1)
    assert tiny["rows"] == ["Unavaila"], tiny
    tiny = resize(lab, pane, 8, 2)
    assert tiny["rows"] == ["Unavaila", "0/0"], tiny
    lab.write(data)
    lab.expect(pane, "ready", absent=("Unavaila",))


def main():
    with TemporaryDirectory(prefix="rexpad-rich-interaction-") as temp:
        lab = Lab(Path(temp))
        install(lab)
        try:
            lab.start()
            ready(lab)
            data = snapshot("東京", (MIXED + " Safe\x1b[31m\x7fDEL\x85Done",))
            data["groups"][0]["progress"] = 1
            data["groups"].insert(0, {"title": "Planning", "progress": 1, "items": []})
            lab.write(data)
            pane = lab.pane()
            sweep(lab, pane)
            print("Rich resize and mixed-script wrapping passed.", flush=True)
            search(lab, pane)
            print("Rich search and native VT styling passed.", flush=True)
            follow_and_warning(lab, pane)
            print("Rich active follow and warning priority passed.", flush=True)
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() is not None
                check_log(lab)


if __name__ == "__main__":
    main()
