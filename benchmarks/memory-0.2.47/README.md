# Three-size memory measurements, iProteinStudio 0.2.47

[Observations CSV](observations.csv) transcribes the 51 audited cells released
on November 28, 2026. Each row records the exact engine profile, total amino
acids and sampled peak process-tree physical footprint in GiB. One independent
request was measured per profile and size on an Apple M4 Max with 40 GPU cores
and 64 GiB unified memory. Prediction peaks include cold loading. See the
[measurement guide](../../docs/reference/MEMORY_BENCHMARK.md) for conditions and limits.

The [source JSON](https://github.com/t-j-fryer/iProteinStudio/blob/v0.2.47-beta/Sources/iProteinStudio/Resources/pipeline/scripts/memory_profiles.json)
is pinned to `v0.2.47-beta`. Reproduce the CSV from that checkout:

```sh
python3 - <<'PY' > observations.csv
import csv
import json
import sys
from pathlib import Path

source = Path('Sources/iProteinStudio/Resources/pipeline/scripts/memory_profiles.json')
observations = json.loads(source.read_text())['three_size_reference']['profiles']
writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['profile', 'total_amino_acids', 'sampled_peak_gib'])
for profile, points in sorted(observations.items()):
    for point in points:
        writer.writerow([profile, point['aa'], f"{point['peak_gib']:.2f}"])
PY
```
