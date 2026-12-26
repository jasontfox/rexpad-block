"""Capture synthetic progress headings on a disposable Rex server."""

from itertools import groupby
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from smoke import KIND, Lab, until
from treatments import capture_vt


WIDTHS = (32, 34)
PERCENTAGES = (0, 25, 50, 75, 94, 100)
FILL = "#234341"
FOREGROUND = "#F1F4F7"

MODULE = """
local fill = rex.tui.style {bg = "#234341", fg = "#F1F4F7", bold = true}
local text = rex.tui.style {fg = "#F1F4F7", bold = true}
local title = "Planning"
local percentages = {0, 25, 50, 75, 94, 100}

rex.block_type {
    name = "local.rexpad.tasks",
    title = "Title fill",
    options = {list = "string", state_home = "string"},
    draw = function(self, frame)
        local width = tonumber(self.options.list)
        assert(frame.width >= width and frame.height >= #percentages)
        for row, percent in ipairs(percentages) do
            local label = percent .. "%"
            local heading = title .. string.rep(" ", width - #title - #label) .. label
            local filled = math.floor(width * percent / 100 + 0.5)
            if filled > 0 then
                frame:print(1, row, fill(heading:sub(1, filled)))
            end
            if filled < width then
                frame:print(filled + 1, row, text(heading:sub(filled + 1)))
            end
        end
    end,
    key = function() end,
}
"""
SGR = re.compile(r"\x1b\[([0-9;]*)m")


def styled_rows(vt):
    """Read the SGR emitted for default, bold, and truecolor text cells."""
    foreground = background = None
    bold = False
    for row in vt.splitlines():
        cells = []
        for index, token in enumerate(SGR.split(row)):
            if index % 2 == 0:
                assert "\x1b" not in token, repr(token)
                cells.extend((char, foreground, background, bold) for char in token)
                continue
            codes = iter(int(code or 0) for code in token.split(";"))
            for code in codes:
                if code == 0:
                    foreground = background = None
                    bold = False
                elif code == 1:
                    bold = True
                elif code == 22:
                    bold = False
                elif code == 39:
                    foreground = None
                elif code == 49:
                    background = None
                else:
                    assert code in (38, 48) and next(codes) == 2, token
                    color = "#" + bytes(next(codes) for _ in range(3)).hex().upper()
                    if code == 38:
                        foreground = color
                    else:
                        background = color
        yield cells


def verify(width, plain, vt):
    rows = plain.splitlines()
    styled = list(styled_rows(vt))
    assert len(rows) == len(styled) == len(PERCENTAGES)
    observations = []
    for percent, text, cells in zip(PERCENTAGES, rows, styled):
        label = f"{percent}%"
        assert text == f"Planning{label:>{width - len('Planning')}}", text
        assert "".join(cell[0] for cell in cells) == text
        assert all((fg, bold) == (FOREGROUND, True) for _, fg, _, bold in cells)
        runs = [
            {"color": color, "cells": len(list(run))}
            for color, run in groupby(cell[2] for cell in cells)
        ]
        filled = (width * percent + 50) // 100
        expected = [{"color": color, "cells": count}
                    for color, count in ((FILL, filled), (None, width - filled)) if count]
        assert runs == expected, (width, percent, runs)
        observations.append({"percent": percent, "background_runs": runs})
    return observations


def run():
    captures = {}
    with TemporaryDirectory(prefix="rexpad-title-fill-") as temp:
        root = Path(temp)
        lab = Lab(root)
        lab.module.write_text(MODULE)
        try:
            lab.start()
            until("title fill block type", lambda: lab.rx("block", "types"),
                  lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                                    for line in types.splitlines()))
            for width in WIDTHS:
                pane = lab.pane(key=str(width))
                plain = until(f"{width}-cell title-fill headings", lambda: lab.capture(pane),
                              lambda capture: capture.endswith("100%"))
                vt = capture_vt(lab, pane)
                captures[str(width)] = {
                    "text": plain,
                    "vt": vt.replace("\x1b", "<ESC>"),
                    "rows": verify(width, plain, vt),
                }
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() is not None
    assert not root.exists()
    return {
        "fill_background": FILL,
        "title_foreground": FOREGROUND,
        "widths": captures,
        "checks": {
            "plain_text_matches_vt": True,
            "title_is_bold_rgb": True,
            "percentage_is_right_aligned": True,
            "background_matches_rounded_fill_and_default_remainder": True,
            "private_server_and_directory_removed": True,
        },
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
