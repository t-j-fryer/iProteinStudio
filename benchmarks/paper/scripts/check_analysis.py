"""Check secondary endpoints, AF3 voting, calibration, and the Figure 1c comparison."""
from pathlib import Path
import json
import math
import pandas as pd
from reanalyse import analyse, counts, DATA, ROOT


def table(panel, basename):
    index = pd.read_csv(ROOT/"figures/Panel_Index.csv").set_index("Panel")
    paths = [ROOT/"figures"/p for p in index.loc[panel,"Numerical files"].split("; ")]
    return next(p for p in paths if p.name==basename or p.name.startswith(Path(basename).stem+"-"))


def main():
    rates = analyse([.5,.65])
    overview = pd.read_csv(table("1c","Figure_1c_throughput.csv"))
    results = rates.loc[rates.target.eq("PDL1") & rates.cutoff.eq(.5)].set_index("route_key")
    for row in overview.itertuples():
        r = results.loc[row.route]
        assert row.count == r.af3_outputs and math.isclose(row.hours, r.accounted_gpu_hours)
        assert math.isclose(row.rate,r.af3_outputs_per_hour)
    # Native selections have an independent ESM readout under the native timing account.
    esm_ref = pd.read_csv(table("2c","native_subset_esm_fig2ce.csv"))
    native = rates[rates.route_key.str.endswith("/native_af3")].copy()
    native["method"] = native.route_key.str.partition("/")[0]
    keys = ["target","method","cutoff"]
    observed = native.set_index(keys).sort_index()
    expected = esm_ref.loc[esm_ref.panel.eq("2c")].set_index(keys).sort_index()
    pd.testing.assert_frame_equal(observed[["esm_outputs","esm_families","accounted_gpu_hours"]],
                                  expected[["esm_outputs","esm_families","accounted_gpu_hours"]],check_dtype=False)
    pairs = pd.read_csv(DATA/"comparison_methods.csv.gz")
    samples = pd.read_csv(DATA/"comparison_af3_samples.csv.gz")
    for cutoff in [.5,.65]:
        samples["pass"] = samples.all_hotspots_8A & samples.ipsae_min_pooled_target.ge(cutoff)
        by_design = samples.groupby(["target","design_id"])["pass"].sum().ge(3)
        result = pairs.join(by_design.rename("recomputed"),on=["target","design_id"])
        assert result.recomputed.eq(result[f"af_{cutoff}_8"]).all()
    transfer = pd.read_csv(table("S3a","confirmation.csv"))
    for row in transfer.itertuples():
        method,_,suffix = row.route_key.partition("/")
        pool = pairs[pairs.target.eq(row.target) & pairs.route_key.eq(method)]
        gate = pool.native_selected if suffix=="native_af3" else pool.esm.ge(.5) & pool.esm_distance.le(8)
        pool = pool[gate]
        passes = pool.groupby("design_id")["af_0.5_8"].max()
        per_family = pool.groupby(["family_id","design_id"])["af_0.5_8"].max().groupby(level=0).mean()
        assert len(passes)==row.assessed_qualifiers and passes.sum()==row.af3_passes
        if len(per_family):
            assert math.isclose(per_family.mean(),row.family_balanced_confirmation,abs_tol=1e-12)
    cal = pd.read_csv(DATA/"predictor_calibration.csv.gz")
    cal = cal.loc[cal.prediction_engine.eq("esmfold2_full")]
    refs = pd.read_csv(next((ROOT/"figures").rglob("thresholds.csv")))
    for row in refs.itertuples():
        selected = cal[cal.prediction_ipsae_min.gt(row.threshold)]
        assert len(selected)==row.retained and selected.affinity_validated_hit.sum()==row.validated_hits
        assert math.isclose(row.recall,selected.affinity_validated_hit.sum()/cal.affinity_validated_hit.sum())
    for dataset,filename,using in [("pdl1_nanobodies","nanobody_joint_rates.csv","arm"),("tnfa_nanobodies","rates.csv","route")]:
        candidates = pd.read_csv(DATA/(dataset+".csv.gz"),low_memory=False)
        expected = pd.read_csv(table("2e",filename))
        for row in expected.itertuples():
            cutoff = row.ipsae_cutoff
            if dataset=="pdl1_nanobodies":
                pool = candidates.loc[candidates.route.eq(getattr(row,using))]
                esm = pool[f"esm_{cutoff}"].eq(True)
                both = pool[f"both_{cutoff}"].eq(True)
            else:
                pool = candidates.loc[candidates.design_method.eq(getattr(row,using))]
                esm = pool[f"full_{cutoff}"].eq(True)
                both = esm & pool[f"af3_{cutoff}"].eq(True)
            assert counts(pool,esm)==(row.esm_outputs,row.esm_families),(dataset,row.arm,cutoff)
            assert counts(pool,both)==(row.both_outputs,row.both_families),(dataset,row.arm,cutoff)
    tags = pd.read_csv(DATA/"tag_designs.csv.gz")
    for row in pd.read_csv(table("3d","current_rates.csv")).itertuples():
        pool = tags.loc[tags.route.eq(row.route)]
        for gate in ["60_8","70_5"]:
            d,f = counts(pool,pool["pass_"+gate])
            assert (d,f)==(getattr(row,"designs_"+gate),getattr(row,"families_"+gate))
            assert math.isclose(d/row.accounted_hours,getattr(row,"designs_per_hour_"+gate))
    motif = pd.read_csv(DATA/"biotin_motif.csv.gz")
    values = json.loads(table("4f","build_audit.plotted_values.json").read_text())
    for row in values:
        pool = motif[motif.route.eq(row["route"])]
        binding, apo = pool.binding_score.ge(1.7), pool.apo_rmsd_A.le(2)
        hit = {"binding":binding, "apo":apo, "both":binding & apo}[row["criterion"]]
        if row["geometry"]=="on":
            hit &= pool.geometry_pass
        n = counts(pool, hit)[{"designs":0,"families":1}[row["metric"]]]
        assert n == row["count"] and math.isclose(n/row["accounted_hours"],row["rate"])
    totals = pd.read_csv(table("4d","ligand_routes.csv"))
    boltz = pd.read_csv(DATA/"biotin_boltz.csv.gz")
    nesso = pd.read_csv(DATA/"biotin_nesso.csv.gz")
    for row in totals.itertuples():
        is_nesso = row.key=="rfd4/nesso_fast_beam13"
        pool = nesso if is_nesso else boltz.loc[boltz.route.eq(row.key)]
        d,f = counts(pool,pool.geometry_pass.eq(True) & pool.score.ge(1.3 if is_nesso else 1.7))
        assert (d,f)==(row.passing_designs,row.passing_families),row.key
        assert math.isclose(d/row.accounted_hours,row.designs_per_hour)
    print(f"Reproduced Figure 1c, native ESM endpoints, {len(samples):,} AF3 sample votes at both cutoffs, "
          f"{len(refs)} calibration thresholds, {len(totals)} ligand routes and {len(values)} motif measurements.")


if __name__=="__main__":
    main()
