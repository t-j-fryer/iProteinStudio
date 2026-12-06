"""Render numerical examples for each main figure and the calibration supplement."""
import argparse
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from check_analysis import table
from pathlib import Path

COLORS = ["#23658b","#d38d3a","#48937c","#9574a5"]


def save(fig, directory, name):
    for ax in fig.axes:
        ax.spines[["right","top"]].set_visible(False)
    fig.savefig(directory/(name+".pdf"),bbox_inches="tight")
    plt.close(fig)


def main(directory):
    directory.mkdir(parents=True,exist_ok=True)
    frame=pd.read_csv(table("1c","Figure_1c_throughput.csv"))
    fig,ax=plt.subplots(figsize=(5.5,2.4),layout="constrained")
    ax.barh(frame.label,frame.rate,color=COLORS,edgecolor="black")
    ax.invert_yaxis()
    ax.set_xlabel("AF3-confirmed designs per accounted hour")
    save(fig,directory,"1c_throughput")

    frame=pd.read_csv(table("2d","threshold_plotted_values.csv"))
    frame=frame.loc[frame.target.eq("TNFA")]
    fig,axes=plt.subplots(1,2,figsize=(8,3.6),layout="constrained")
    policies=dict(zip(["native","iterative","beam","native_beam_noise"],COLORS))
    for ax,measure in zip(axes,["designs","families"]):
        for (policy,assessment),rows in frame[frame.measure.eq(measure)].groupby(["policy","assessment"]):
            rows=rows.sort_values("threshold")
            ax.plot(rows.threshold,rows.rate,color=policies[policy],ls="-" if assessment=="ESM" else "--",
                    label=f"{policy.replace('_',' ')} · {assessment}",lw=1.3)
        ax.set(xlabel="ipSAE(min) threshold",ylabel=measure.title()+" per accounted hour")
    axes[1].legend(fontsize=7,frameon=False,bbox_to_anchor=(1,1),loc="upper left")
    save(fig,directory,"2d_tnfa")

    frame=pd.read_csv(table("3a","scatter_main_data.csv"))
    fig,ax=plt.subplots(figsize=(6,3.4),layout="constrained")
    shapes=dict(zip(frame.target.unique(),["o","s","^","D"]))
    for i,(model,rows) in enumerate(frame.groupby("model")):
        for row in rows.itertuples():
            ax.errorbar(row.mean_time_s,row.peak_process_footprint_GiB,xerr=row.sd_time_s,fmt="none",color=COLORS[i],lw=.75)
            ax.scatter(row.mean_time_s,row.peak_process_footprint_GiB,marker=shapes[row.target],s=47,
                       color=COLORS[i],edgecolor="black",lw=.6)
        ax.scatter([],[],color=COLORS[i],label=model)
    for target,marker in shapes.items():
        ax.scatter([],[],marker=marker,color="grey",label=target.replace("_"," "))
    ax.set(xscale="log",xlabel="Prediction time (s)",ylabel="Peak process footprint (GiB)")
    ax.legend(frameon=False,fontsize=7,loc="upper left",bbox_to_anchor=(1,1))
    save(fig,directory,"3a_mac_benchmark")

    frame=pd.DataFrame(json.loads(table("4f","build_audit.plotted_values.json").read_text()))
    rows=frame[frame.criterion.eq("both") & frame.geometry.eq("on")]
    fig,ax=plt.subplots(figsize=(5.5,2.8),layout="constrained")
    rows.pivot(index="route",columns="metric",values="rate").plot.barh(ax=ax,color=COLORS[:2],edgecolor="black")
    ax.set(xlabel="Passing designs or families per accounted hour",ylabel="")
    ax.legend(frameon=False)
    save(fig,directory,"4f_joint_motif_criteria")

    frame=pd.read_csv(table("S8b","thresholds.csv"))
    fig,ax=plt.subplots(figsize=(4,2.8),layout="constrained")
    for metric,color in zip(["precision","recall"],COLORS):
        ax.plot(frame.threshold,frame[metric],marker="o",ms=3,color=color,label=metric)
    ax.set(xlabel="ESMFold2-Full ipSAE(min) cutoff",ylabel="Fraction",ylim=(0,1.02))
    ax.legend(frameon=False)
    save(fig,directory,"S8b_calibration")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory",type=Path)
    main(parser.parse_args().output_directory)
