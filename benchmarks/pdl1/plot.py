"""Reproduce Figure 1c PD-L1 rates from the four recorded workflow accounts."""
import argparse
import csv
from html import escape
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with Path(__file__).with_name("figure1c.csv").open() as source:
        rows = list(csv.DictReader(source))
    rates = [int(row["passing_designs"]) / float(row["accounted_hours"]) for row in rows]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="660" height="260" viewBox="0 0 660 260">',
           '<title>PD-L1 designs passing AF3 per accounted workflow hour</title>',
           '<rect width="100%" height="100%" fill="white"/>',
           '<g font-family="sans-serif" font-size="14">']
    for i, (row, rate) in enumerate(zip(rows, rates)):
        y = 24 + 49*i
        label = escape(row["route"] + " · " + row["hardware"])
        svg.extend([f'<text x="12" y="{y}">{label}</text>',
                    f'<rect x="12" y="{y+5}" width="{rate*2}" height="12" fill="#718a98" stroke="black"/>',
                    f'<text x="{20+rate*2}" y="{y+17}">{rate:.2f}</text>'])
        print(f"{row['route']}: {rate:.2f}/hour")
    for i in (2, 3):
        print(f"Beam / {rows[i]['route']}: {rates[0]/rates[i]:.1f}×")
    svg.extend(['<text x="12" y="229">AF3-confirmed designs per accounted workflow hour</text>',
                '<text x="12" y="249">Separate AF3 time excluded. See README for the two screening routes.</text>',
                '</g></svg>'])
    args.output.write_text("\n".join(svg) + "\n")

if __name__ == "__main__":
    main()
