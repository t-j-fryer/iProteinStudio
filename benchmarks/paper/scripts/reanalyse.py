"""Recount designs/families and verify publication endpoints from anonymous records."""
import argparse
from pathlib import Path
import math

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "analysis"


def counts(rows, mask):
    passing = rows.loc[mask.fillna(False)]
    return passing.design_id.nunique(), passing.family_id.nunique()


def compare(records, reference, fields):
    keys = ["dataset", "target", "route_key", "cutoff"]
    actual = pd.DataFrame(records).set_index(keys).sort_index()
    expected = reference.set_index(keys).sort_index()
    pd.testing.assert_frame_equal(actual[fields], expected[fields], check_dtype=False,
                                  check_exact=False, rtol=1e-10, atol=1e-10)
    return actual.reset_index()


def analyse(cutoffs):
    times = pd.read_csv(DATA / "timing.csv")
    records = []
    for name, accounts in times.groupby("dataset"):
        rows = pd.read_csv(DATA / (name + ".csv.gz"))
        for entry in accounts.itertuples():
            pool = rows.loc[rows.target.eq(entry.target) & rows.route_key.eq(entry.route_key)]
            assert len(pool) and entry.accounted_gpu_hours > 0
            for cutoff in cutoffs:
                if name == "mac50":
                    esm = pool.esm_ipsae_min.ge(cutoff) & pool.esm_on_epitope
                    af = pool[{.5:"af3_votes_05",.65:"af3_votes_065"}[cutoff]].ge(3)
                else:
                    esm = pool.full_ceiling.ge(cutoff)
                    af = pool.af3_ceiling.ge(cutoff)
                    if name == "workstation_rfd3":
                        # Some TNFα assessments were supplied as threshold-specific verdicts.
                        flags = pool[f"af_{cutoff}"]
                        af = af.where(flags.isna(), flags.eq(True))
                ed, ef = counts(pool, esm)
                jd, jf = counts(pool, esm & af)
                records.append(dict(dataset=name,target=entry.target,route_key=entry.route_key,
                                    cutoff=cutoff,esm_outputs=ed,esm_families=ef,both_outputs=jd,
                                    both_families=jf,accounted_gpu_hours=entry.accounted_gpu_hours))
    ref = pd.read_csv(DATA / "published_endpoints.csv")
    methods = pd.read_csv(DATA / "comparison_methods.csv.gz")
    comparison = pd.read_csv(DATA / "comparison_endpoints.csv")
    comparison["dataset"] = "comparison_methods"
    comp_rows = []
    for entry in pd.read_csv(DATA / "comparison_timing.csv").itertuples():
        method, _, suffix = entry.route_key.partition("/")
        direct = suffix == "native_af3"
        pool = methods.loc[methods.target.eq(entry.target) & methods.route_key.eq(method)]
        if direct:
            pool = pool.loc[pool.native_selected]
        for cutoff in cutoffs:
            esm = pool.esm.ge(cutoff) & pool.esm_distance.le(8)
            af = pool[f"af_{cutoff}_8"]
            d, f = counts(pool, af if direct else esm & af)
            ed, ef = counts(pool, esm)
            comp_rows.append(dict(dataset="comparison_methods",target=entry.target,route_key=entry.route_key,
                                  cutoff=cutoff,both_outputs=d,both_families=f,esm_outputs=ed,esm_families=ef,
                                  accounted_gpu_hours=entry.accounted_gpu_hours))
    metrics = ["esm_outputs","esm_families","both_outputs","both_families","accounted_gpu_hours"]
    compare(records,ref,metrics)
    compare(comp_rows,comparison.rename(columns={"af3_designs":"both_outputs","af3_families":"both_families"}),metrics[2:])
    result = pd.DataFrame(records + comp_rows).rename(columns={"both_outputs":"af3_outputs","both_families":"af3_families"})
    for col in ["af3_outputs","af3_families","esm_outputs","esm_families"]:
        result[col + "_per_hour"] = result[col] / result.accounted_gpu_hours
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="Optional destination for recomputed rates")
    args = parser.parse_args()
    rates = analyse([.5,.65])
    if args.output:
        rates.to_csv(args.output,index=False)
    monomers = rates.loc[rates.target.isin(["PDL1","InsulinR","IL7RA","PDGFRB"]) & rates.cutoff.eq(.5)]
    matrix = monomers.pivot(index="target", columns="route_key", values="af3_outputs_per_hour")
    for key in ["rfd4/native","bindcraft2/native_af3","boltzgen/native_af3","complexa/native_af3"]:
        ratios = (matrix["rfd4/esmfold2_beam4x4"] / matrix[key].where(matrix[key]>0)).dropna()
        print(f"{key}: {math.exp(ratios.map(math.log).mean()):.2f} fold across {len(ratios)} monomers")
    print(f"Checked {len(rates)} route, target and cutoff combinations.")


if __name__ == "__main__":
    main()
