#!/usr/bin/env python3
"""Inert author/audit stand-in for the two T4 documentation examples."""
import json
from pathlib import Path
import sys

action = sys.argv[3]
output = Path(sys.argv[sys.argv.index("--output") + 1])
settings = json.loads((output / "settings.json").read_text())
if action == "author":
    target = Path(settings["source"])
    assert target.is_absolute() and target.is_file()
    (output / "annotated.cif").write_text("data_fixture\n")
    (output / "condition_spec.json").write_text("{}")
    (output / "target_identity.json").write_text(json.dumps({
        "chains": [{"output_chain": settings["target_chain"], "sequence": "A"}]
    }))
elif action == "audit":
    assert (output / "annotated.cif").is_file()
    (output / "feature_audit.json").write_text("{}")
else:
    raise SystemExit("The planning fixture only supports author and audit")
