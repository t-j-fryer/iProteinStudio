"""Write the public command and argument index using studioctl's own parser."""
import argparse
import contextlib
import io
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Sources/iProteinStudio/Resources/pipeline/mcp"))
import studioctl


def usage(*args):
    old = sys.argv
    output = io.StringIO()
    try:
        sys.argv = ["studioctl", *args, "--help"]
        with contextlib.redirect_stdout(output):
            try:
                studioctl.main()
            except SystemExit as done:
                if done.code != 0:
                    raise
    finally:
        sys.argv = old
    return output.getvalue()


def reference():
    names = re.search(r"\{([\w,-]+)\}", usage()).group(1).split(",")
    lines = ["# Command reference", "",
             "Generated from the public commands in the Studio CLI parser. Use "
             "`studioctl tools --profile run` for the request fields accepted by the installed bridge. "
             "See the [terminal walkthrough](../CLI.md) for a complete example.", ""]
    for name in names:
        if name.startswith("_"):
            continue
        help_text = usage(name)
        synopsis = " ".join(help_text.split("\n\n", 1)[0].split()).removeprefix("usage: ")
        lines.extend([f"## {name}", "", f"`{synopsis}`", ""])
        tool = studioctl.REQUEST_COMMANDS.get(name)
        if tool:
            lines.extend([f"Request schema: `{tool}`. Pass a JSON file or `-` for standard input.", ""])
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    opts = p.parse_args()
    path = ROOT / "docs/reference/CLI_REFERENCE.md"
    value = reference()
    if opts.check:
        if path.read_text() != value:
            raise SystemExit("Regenerate with python3 tools/build_cli_reference.py")
    else:
        path.write_text(value)
