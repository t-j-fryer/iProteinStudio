"""Exact author-ID Cα comparison of saved structures. No inference or renumbering."""
from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

import gemmi
import numpy as np


def read_pose(path, sha256, chains):
    path = Path(path)
    if path.stat().st_size > 8_000_000:
        raise ValueError("Coordinate file exceeds 8 MB.")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("Saved coordinate SHA-256 changed.")
    text = data.decode()
    if path.suffix.lower() == ".pdb":
        structure = gemmi.read_pdb_string(text)
    elif path.suffix.lower() in (".cif", ".mmcif"):
        structure = gemmi.make_structure_from_block(gemmi.cif.read_string(text).sole_block())
    else:
        raise ValueError("Expected PDB or mmCIF.")
    if len(structure) != 1:
        raise ValueError("Expected exactly one coordinate model.")
    pose = {}
    for chain_id in chains:
        matches = [chain for chain in structure[0] if chain.name == chain_id]
        if len(matches) != 1:
            raise ValueError(f"Author chain {chain_id!r} is missing or ambiguous.")
        residues = {}
        for residue in matches[0]:
            info = gemmi.find_tabulated_residue(residue.name)
            if not info.is_amino_acid():
                continue
            key = (residue.seqid.num, residue.seqid.icode.strip())
            atoms = [atom for atom in residue if atom.name == "CA"]
            if key in residues or len(atoms) != 1:
                raise ValueError(f"Missing or ambiguous Cα at {chain_id}:{residue.seqid}.")
            atom = atoms[0]
            xyz = (atom.pos.x, atom.pos.y, atom.pos.z)
            if atom.has_altloc() or atom.occ <= 0 or not all(map(math.isfinite, xyz)):
                raise ValueError(f"Invalid or alternate Cα at {chain_id}:{residue.seqid}.")
            residues[key] = (info.one_letter_code.upper(), xyz)
        if not residues:
            raise ValueError(f"No protein Cα on chain {chain_id!r}.")
        pose[chain_id] = residues
    return pose


def matched(reference, mobile, chains):
    pairs = []
    for chain in chains:
        a, b = reference[chain], mobile[chain]
        if a.keys() != b.keys():
            raise ValueError(f"Author Cα residue IDs differ on chain {chain!r}.")
        for key in sorted(a):
            pairs.append((a[key], b[key]))
    if len(pairs) < 3:
        raise ValueError("At least three matched Cα atoms are required.")
    fixed = np.asarray([a[1] for a, _ in pairs], dtype=np.float64)
    moving = np.asarray([b[1] for _, b in pairs], dtype=np.float64)
    return fixed, moving, sum(a[0] != b[0] for a, b in pairs)


def rmsd(a, b):
    return float(np.sqrt(np.mean(np.sum((a - b) ** 2, axis=1))))


def align(reference, mobile, fit_chains, measure_chains):
    fixed, moving, _ = matched(reference, mobile, fit_chains)
    measured_fixed, measured_moving, substitutions = matched(reference, mobile, measure_chains)
    a, b = fixed.mean(axis=0), moving.mean(axis=0)
    fixed_centered, moving_centered = fixed - a, moving - b
    if min(np.linalg.matrix_rank(fixed_centered), np.linalg.matrix_rank(moving_centered)) < 2:
        raise ValueError("The selected Cα fit atoms are collinear.")
    u, _, vt = np.linalg.svd(moving_centered.T @ fixed_centered)
    handedness = -1 if np.linalg.det(u @ vt) < 0 else 1
    rotation = u @ np.diag([1, 1, handedness]) @ vt
    return {
        "rmsd_angstrom": rmsd(measured_fixed, (measured_moving - b) @ rotation + a),
        "fit_rmsd_angstrom": rmsd(fixed, moving_centered @ rotation + a),
        "matched_fit_ca": len(fixed),
        "matched_measure_ca": len(measured_fixed),
        "substitutions": substitutions,
        "sequence_identity": 1 - substitutions / len(measured_fixed),
    }


def compare(request):
    fit = request["fit_chains"]
    measure = request["measure_chains"]
    chains = sorted(set(fit + measure))
    poses, issues, distances = {}, [], []
    for i, source in enumerate(request["sources"]):
        try:
            poses[i] = read_pose(source["path"], source["sha256"], chains)
        except (OSError, ValueError, RuntimeError) as exc:
            issues.append({"i": i, "message": str(exc)})
    for i, j in itertools.combinations(poses, 2):
        try:
            distances.append({"i": i, "j": j, **align(poses[i], poses[j], fit, measure)})
        except (ValueError, np.linalg.LinAlgError) as exc:
            issues.append({"i": i, "j": j, "message": str(exc)})
    result = {"distances": distances, "issues": issues,
              "implementation": {"method": "proper Kabsch Cα fit", "gemmi": gemmi.__version__, "numpy": np.__version__}}
    cutoff = request.get("cutoff_angstrom")
    if cutoff is not None:
        lookup = {(row["i"], row["j"]): row["rmsd_angstrom"] for row in distances}
        neighbors = {i: set() for i in poses}
        for i, j in lookup:
            neighbors[i].add(j)
            neighbors[j].add(i)
        anchor = max(neighbors, key=lambda i: (len(neighbors[i]), -i), default=None)
        eligible = sorted(neighbors[anchor] | {anchor}) if anchor is not None and neighbors[anchor] else []
        clusters = []
        for i in eligible:
            group = next((g for g in clusters if all(lookup.get((j, i), math.inf) <= cutoff for j in g)), None)
            if group is None:
                clusters.append([i])
            else:
                group.append(i)
        result.update(clusters=clusters, representatives=[g[0] for g in clusters],
                      excluded_indices=sorted(set(range(len(request["sources"]))) - set(eligible)))
    return result


if __name__ == "__main__":
    json.dump(compare(json.load(sys.stdin)), sys.stdout, allow_nan=False)
