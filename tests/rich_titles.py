"""Capture Rich with title-only headings on disposable Rex servers."""

import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from graphics_fixtures import feed
from smoke import KIND, Lab, until
from treatments import behavior, install, record, timing


MODE = "rich_titles"
HEADING = re.compile(r"^(?:Review|Delivery|Empty|Pinned) +[0-9]+%$")
SGR = re.compile(r"<ESC>\[[0-9;:]*m")


def capture(mode):
    with TemporaryDirectory(prefix="rexpad-rich-titles-") as temp:
        root = Path(temp)
        lab = Lab(root)
        install(lab, mode)
        try:
            lab.start()
            until("plugin availability", lambda: lab.rx("block", "types"),
                  lambda types: any(KIND in line and re.search(r"\bavailable\b", line)
                                    for line in types.splitlines()))
            lab.write(feed("short", 0))
            pane = lab.pane()
            result = {"short": record(lab, pane, "short")}
            if mode == MODE:
                result["timing"] = timing(lab, pane)
            lab.write(feed("long", 0))
            result["long"] = record(lab, pane, "long")
            if mode == MODE:
                result["checks"] = behavior(lab, pane)
        finally:
            if hasattr(lab, "server"):
                lab.stop()
                assert lab.server.poll() is not None
    assert not root.exists()
    return result


def assert_rows(actual, restrained, rich):
    assert len(actual) == len(restrained) == len(rich)
    for row, restrained_row, rich_row in zip(actual, restrained, rich):
        heading = HEADING.fullmatch(SGR.sub("", restrained_row))
        expected = restrained_row if heading else rich_row
        assert row == expected, (row, expected)


def run():
    actual = capture(MODE)
    restrained = capture("restrained")
    rich = capture("rich")
    for name in ("short", "long"):
        sample = actual[name]
        restrained_sample = restrained[name]
        rich_sample = rich[name]
        assert sample["grid"] == restrained_sample["grid"] == rich_sample["grid"]
        for kind in ("text", "vt"):
            assert_rows(sample[kind].splitlines(), restrained_sample[kind].splitlines(),
                        rich_sample[kind].splitlines())
        widths = sample["widths"].keys()
        assert widths == restrained_sample["widths"].keys() == rich_sample["widths"].keys()
        for width, metrics in sample["widths"].items():
            restrained_metrics = restrained_sample["widths"][width]
            rich_metrics = rich_sample["widths"][width]
            assert_rows(metrics["lines"], restrained_metrics["lines"], rich_metrics["lines"])
            for key in ("complete", "wrapped", "continuations"):
                assert metrics[key] == rich_metrics[key], (name, width, key)
    return {"modes": {MODE: actual}, "cleanup": True}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2, sort_keys=True))
