"""Write the public command and argument index using studioctl's own parser."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Sources/iProteinStudio/Resources/pipeline/mcp"))
from studioctl import make_parser


def sections(parser):
    for action in parser._actions:
        if not isinstance(action, argparse._SubParsersAction):
            continue
        for name, command in action.choices.items():
            if name.startswith("_"):
                continue
            title = command.prog.removeprefix("studioctl ")
            yield f"## {title}\n\n```text\n{command.format_help().strip()}\n```"
            yield from sections(command)


def reference():
    os.environ["COLUMNS"] = "88"
    intro = ("# Command reference\n\n"
             "Generated with `python3 -B tools/build_cli_reference.py`. "
             "See the [terminal walkthrough](../CLI.md) for examples.\n\n")
    return intro + "\n\n".join(sections(make_parser())) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    path = ROOT / "docs/reference/CLI_REFERENCE.md"
    value = reference()
    if options.check:
        if path.read_text() != value:
            raise SystemExit("Regenerate with python3 tools/build_cli_reference.py")
    else:
        path.write_text(value)
