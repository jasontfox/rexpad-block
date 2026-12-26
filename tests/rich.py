"""Check rich checklist text and styles on a disposable native Rex server."""

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from graphics_fixtures import feed
from smoke import KIND, SOURCE, Lab, until
from treatments import capture_vt, wait_text


CAPTURE = SOURCE / "docs/graphics/rich-capture.json"
PERCENTAGES = (0, 25, 50, 75, 94, 100)
FILLS = {32: (0, 8, 16, 24, 30, 32), 34: (0, 9, 17, 26, 32, 34)}
TASK_ROWS = {
    32: ("○ Compare the narrow display", "  with the full width checklist"),
    34: ("○ Compare the narrow display with", "  the full width checklist"),
}
SGR = re.compile(r"\x1b\[([0-9;]*)m")
BOLD, DIM, UNDERLINE, REVERSE = 1, 2, 4, 7
FILL_FG, FILL_BG = (241, 244, 247), (35, 67, 65)
ACTIVE_FG, ACTIVE_BG = (255, 204, 51), (32, 64, 96)

# Forward to the real native frame while constraining the renderer's geometry.
# These special panes provide byte hits directly, before input integration tests.
HARNESS = """
local view = require("rexpad_view")
local draw = nav.draw
local acute = { hits = { [1] = true } }
local wide = { hits = { [1] = true, [4] = true } }
local clipped = { hits = { [6] = true } }
local joined = { hits = { [5] = true } }
local unicode = {
    { title = "é", items = {}, match = acute },
    { title = "東京", items = {}, progress = 0.125, match = wide },
    { title = "ABCDEZ", items = {}, progress = 1, match = clipped },
    { title = "👩‍💻", items = {}, progress = 0.125, match = joined },
}
nav.draw = function(self, frame)
    local key = self.options.list
    local test = key == "unicode" or key == "selected" or key == "cleared"
    local width = test and 8 or assert(tonumber(key:match("^wide(%d+)$")))
    assert(frame.width >= width)
    local bounded = { width = width, height = frame.height }
    function bounded:print(x, y, content)
        assert(x >= 1 and x <= width and y >= 1 and y <= self.height)
        frame:print(x, y, content)
    end
    if test then
        local lines = view.layout(unicode, width)
        if key == "cleared" then
            lines = view.layout({ unicode[1], {
                title = unicode[2].title, items = {}, progress = unicode[2].progress,
            }, unicode[3], unicode[4] }, width)
        end
        view.draw(bounded, lines, "ready", 1, nil, key == "selected" and wide or nil)
    else
        draw(self, bounded)
    end
end
"""


def install(lab):
    source = (SOURCE / "rexpad.lua").read_text()
    anchor = 'local nav = require("rexpad_nav")\n'
    assert source.count(anchor) == 1
    lab.module.write_text(source.replace(anchor, anchor + HARNESS))


def styled_row(row):
    """Decode the SGR emitted by native block capture into per-character styles."""
    result, attrs = [], set()
    fg = bg = None
    for index, part in enumerate(SGR.split(row)):
        if index % 2 == 0:
            assert "\x1b" not in part, row
            result.extend((char, frozenset(attrs), fg, bg) for char in part)
            continue
        codes = [int(code or 0) for code in part.split(";")]
        while codes:
            code = codes.pop(0)
            if code == 0:
                attrs.clear()
                fg = bg = None
            elif code in (BOLD, DIM, UNDERLINE, REVERSE):
                attrs.add(code)
            elif code in (38, 48):
                assert len(codes) >= 4 and codes[0] == 2, row
                rgb, codes = tuple(codes[1:4]), codes[4:]
                if code == 38:
                    fg = rgb
                else:
                    bg = rgb
            else:
                raise AssertionError(f"Unexpected SGR {code} in {row!r}")
    return result


def chars(cells):
    return "".join(cell[0] for cell in cells)


def expect_style(cells, attrs=(), fg=None, bg=None):
    assert all(cell[1:] == (set(attrs), fg, bg) for cell in cells), cells


def heading(title, percent, width):
    label = f"{percent}%"
    return title.ljust(width - len(label)) + label


def expect_heading(cells, title, percent, width, filled):
    assert chars(cells) == heading(title, percent, width), cells
    expect_style(cells[:filled], (BOLD,), FILL_FG, FILL_BG)
    expect_style(cells[filled:], (BOLD,))


def capture(lab, pane):
    plain = lab.capture(pane)
    vt = capture_vt(lab, pane)
    assert SGR.sub("", vt) == plain, (plain, vt)
    return {"text": plain, "vt": vt.replace("\x1b", "<ESC>")}, [
        styled_row(row) for row in vt.splitlines()
    ]


def combined(lab, width):
    data = feed("short", 0)
    data["groups"].extend(
        {"title": "Planning", "progress": percent / 100, "items": []}
        for percent in PERCENTAGES
    )
    key = f"wide{width}"
    lab.write(data, key)
    pane = lab.pane(key)
    wait_text(lab, pane, heading("Planning", 100, width))
    evidence, rows = capture(lab, pane)
    expected = [
        heading("Review", 50, width), "✓ short-0 Read notes", "▶ Check rendering",
        *TASK_ROWS[width], "", heading("Delivery", 0, width), "○ Save evidence",
    ]
    for percent in PERCENTAGES:
        expected.extend(("", heading("Planning", percent, width)))
    assert evidence["text"].splitlines() == expected, (width, evidence["text"], expected)
    expect_heading(rows[0], "Review", 50, width, width // 2)
    expect_style(rows[1], (DIM,))
    expect_style(rows[2], (BOLD,), ACTIVE_FG, ACTIVE_BG)
    for row in rows[3:6]:
        expect_style(row)
    expect_heading(rows[6], "Delivery", 0, width, 0)
    expect_style(rows[7])
    for row, percent, filled in zip(rows[9::2], PERCENTAGES, FILLS[width], strict=True):
        expect_heading(row, "Planning", percent, width, filled)

    data["groups"][-1]["progress"] = 0
    lab.write(data, key)
    wait_text(lab, pane, absent=(heading("Planning", 100, width),))
    _, updated = capture(lab, pane)
    assert len(updated) == len(rows), updated
    expect_heading(updated[-1], "Planning", 0, width, 0)

    data["groups"][2]["items"].append({"id": 5, "status": "done", "text": "Pinned zero"})
    data["next_id"] = 6
    data["groups"][-1]["progress"] = 0.264
    data["groups"].insert(-1, {"title": "Empty", "items": []})
    lab.write(data, key)
    wait_text(lab, pane, "✓ Pinned zero", heading("Planning", 26, width))
    _, updated = capture(lab, pane)
    expect_heading(updated[9], "Planning", 0, width, 0)
    expect_heading(updated[-3], "Empty", 0, width, 0)
    expect_heading(updated[-1], "Planning", 26, width, FILLS[width][1])
    if width == 32:
        data["groups"][-1]["progress"] = 0.265
        lab.write(data, key)
        wait_text(lab, pane, heading("Planning", 27, width))
        _, updated = capture(lab, pane)
        expect_heading(updated[-1], "Planning", 27, width, 8)
    return evidence


def unicode_checks(lab):
    for key in ("unicode", "selected", "cleared"):
        pane = lab.pane(key)
        wait_text(lab, pane, "ABC 100%")
        evidence, rows = capture(lab, pane)
        expected = ["é     0%", "", "東京 13%", "", "ABC 100%", "", "👩‍💻   13%"]
        assert evidence["text"].splitlines() == expected, evidence["text"]
        expect_style(rows[0][:2], (BOLD, UNDERLINE))
        expect_style(rows[0][2:], (BOLD,))
        if key == "selected":
            expect_style(rows[2][:2], (BOLD, REVERSE, UNDERLINE))
            expect_style(rows[2][2:], (BOLD, REVERSE))
        else:
            attrs = (BOLD, UNDERLINE) if key == "unicode" else (BOLD,)
            expect_style(rows[2][:1], attrs, FILL_FG, FILL_BG)
            expect_style(rows[2][1:2], attrs)
            expect_style(rows[2][2:], (BOLD,))
        expect_style(rows[4], (BOLD,), FILL_FG, FILL_BG)
        expect_style(rows[6][:3], (BOLD, UNDERLINE), FILL_FG, FILL_BG)
        expect_style(rows[6][3:], (BOLD,))


def run():
    with TemporaryDirectory(prefix="rexpad-rich-") as temp:
        lab = Lab(Path(temp))
        install(lab)
        try:
            lab.start()
            until("checklist plugin", lambda: lab.rx("block", "types"),
                  lambda report: any(KIND in line and re.search(r"\bavailable\b", line)
                                     for line in report.splitlines()))
            widths = {str(width): combined(lab, width) for width in FILLS}
            unicode_checks(lab)
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() is not None
    return {"widths": widths}


if __name__ == "__main__":
    CAPTURE.write_text(json.dumps(run(), ensure_ascii=False, indent=2) + "\n")
    print("Rich checklist native captures passed at 32 and 34 columns")
