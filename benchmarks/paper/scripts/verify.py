"""Verify file inventory, public-data exclusions, panel links and archive integrity."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT/"SHA256SUMS"
ALLOWED = {".csv",".gz",".json",".xlsx",".py",".md",".txt"}
BLOCKED = re.compile(rb"[ACDEFGHIKLMNPQRSTVWY]{10,}|/Users/|/home/|(?:file|s3)://|Validation/output/|(?:^|[\s\x22])(?:ATOM  |HETATM)|(?:^|\s)_atom_site\.|(?:^|[\s\x22])[^\s\x22]*\.(?:pdb|cif|fasta|a3m|sdf)(?:\b|$)|(?:ghp_|github_pat_|AKIA)[A-Za-z0-9]{12,}",re.M)
HEADERS = {"sequence","binder_sequence","target_sequence","smiles","pdb_text","coordinates","xyz","sequence_sha256","structure_sha256","candidate_id","design_name","original_design_name","attachment_frame","rotation","centre","stubs"}


def check_keys(value):
    if isinstance(value,dict):
        assert not HEADERS.intersection(value), "Unexpected identifying or structural JSON field"
        for item in value.values():
            check_keys(item)
    if isinstance(value,list):
        for item in value:
            check_keys(item)


def check_data(path):
    if path.suffix==".xlsx":
        with ZipFile(path) as workbook:
            assert workbook.testzip() is None
            assert not any(re.search(r"externalLinks|embeddings|media/|vbaProject",n) for n in workbook.namelist())
            for name in workbook.namelist():
                if name.endswith((".xml",".rels")):
                    raw=workbook.read(name)
                    assert not BLOCKED.search(raw) and b'TargetMode="External"' not in raw, (path.name,name)
                    ElementTree.fromstring(raw)
        return
    raw = gzip.decompress(path.read_bytes()) if path.suffix==".gz" else path.read_bytes()
    assert not BLOCKED.search(raw), f"Restricted value in {path.relative_to(ROOT)}"
    if path.suffix==".json":
        check_keys(json.loads(raw))
    elif path.suffix in (".gz",".csv"):
        fields = next(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        assert not HEADERS.intersection(fields), (path.name,fields)


def main():
    expected = {}
    for line in MANIFEST.read_text().splitlines():
        digest, rel = line.split("  ",1)
        assert rel not in expected
        expected[rel] = digest
    actual = {p.relative_to(ROOT).as_posix():p for p in ROOT.rglob("*")
              if p.is_file() and p!=MANIFEST and "__pycache__" not in p.parts and p.name!=".DS_Store"}
    assert expected.keys()==actual.keys(), "Inventory differs from SHA256SUMS"
    for rel,path in actual.items():
        assert not path.is_symlink() and path.suffix in ALLOWED, rel
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected[rel], rel
        if path.suffix in (".xlsx",".gz",".csv",".json"):
            check_data(path)
    index = list(csv.DictReader((ROOT/"figures/Panel_Index.csv").open()))
    panels = {r["Panel"] for r in index}
    assert len(panels)==len(index)==64
    for row in index:
        for filename in row["Numerical files"].split("; "):
            if filename:
                assert "figures/"+filename in actual, (row["Panel"],filename)
    print(f"Verified {len(actual)} files and {len(index)} panels, "
          f"{sum(bool(r['Numerical files']) for r in index)} with numerical or categorical data.")


if __name__=="__main__":
    main()
