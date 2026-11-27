"""AntiFold log probabilities with Studio's exact-position nanobody sampler."""
import csv
import os
from pathlib import Path
import random
import subprocess
import time

from .contract import residue_letter, seal, sha, verify


def parent_logits(root, pdb, chains, output):
    # All siblings of this parent use the same logits and their own sampling seed.
    directory = Path(output) / 'antifold_parents' / sha(pdb)
    receipt = directory / 'logits_completed.json'
    if receipt.is_file():
        return Path(verify(receipt)['csv']), receipt

    attempt = directory / ('attempt_' + str(time.time_ns()))
    attempt.mkdir(parents=True)
    chain_table = attempt / 'chains.csv'
    with chain_table.open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['pdb', 'Hchain', *(f'Agchain{i}' for i in range(len(chains) - 1))])
        writer.writerow([pdb.stem, *chains])

    repo = root / 'src/AntiFold'
    command = [str(root / 'venvs/NanoHunter_antifold/bin/python'), 'antifold/main.py',
               '--pdb_dir', str(pdb.parent), '--pdbs_csv', str(chain_table),
               '--out_dir', str(attempt / 'logits'), '--custom_chain_mode', '--nanobody_mode',
               '--model_path', str(repo / 'models/model.pt'), '--num_seq_per_target', '0',
               '--batch_size', '1', '--num_threads', '1', '--seed', '42']
    log = attempt / 'antifold.log'
    with log.open('w') as handle:
        process = subprocess.run(command, cwd=repo, stdout=handle, stderr=subprocess.STDOUT,
                                 env=dict(os.environ, PYTORCH_ENABLE_MPS_FALLBACK='1',
                                          KMP_USE_SHM='0', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1'))
    if process.returncode:
        raise RuntimeError(f'AntiFold exited with status {process.returncode}. See {log}.')
    output_csv = attempt / 'logits' / (pdb.stem + '_' + ''.join(chains) + '.csv')
    if not output_csv.is_file():
        raise ValueError(f'AntiFold did not return logits for the selected chains. See {log}.')
    seal(receipt, dict(csv=str(output_csv)), [pdb, chain_table, log, output_csv])
    return output_csv, receipt


def design(root, pdb, chains, output, original, mutable, temperature, seed, omit):
    from protein_structure import read_protein_atoms
    from sample_antifold_positions import load_chain_rows, sample_sequence

    binder = [atom for atom in read_protein_atoms(pdb) if atom.chain == 'A' and atom.atom == 'CA']
    numbers = [atom.residue_number for atom in binder]
    if len(set(numbers)) != len(original) or ''.join(residue_letter(a.residue) for a in binder) != original:
        raise ValueError('AntiFold requires unique parent residue identifiers for the nanobody.')
    output_csv, receipt = parent_logits(root, pdb, chains, output)
    rows = load_chain_rows(output_csv, 'A')
    if set(rows) != set(numbers) or any(
        str(number) != rows[number]['pdb_posins'] or amino_acid != rows[number]['pdb_res']
        for number, amino_acid in zip(numbers, original)
    ):
        raise ValueError('AntiFold logits do not match the parent nanobody residue identifiers and sequence.')
    aligned = {index: rows[number] for index, number in enumerate(numbers, 1)}
    sequence, _ = sample_sequence(original, aligned, sorted(mutable), temperature,
                                  random.Random(seed), False, set(omit))
    return sequence, receipt
