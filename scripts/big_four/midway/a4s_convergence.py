"""Gap and loop closing (the convergence metrics) for Agents4Science 2025 papers and 2025 comparison papers, against
the 2024 computer science concept network, on Midway3.

Holes: Jerry Luo's ph_info/computer_science/homology_papers_2024.p, with the same rules as build_oa_fields.py (H0/H1
classes with finite death whose death simplex resolves to dim+2 distinct concepts; death percentile, weak rank, among
holes of the same dimension). A paper fills a hole if its concepts include all of the hole's death concepts: within
Jerry's corpus this reproduces his 2024 filler lists exactly (300 sampled holes, 6,606 fillers, precision and recall
1.0). size_H0 / size_H1 = largest death percentile among holes filled (0 if none), as in the field build.

Concepts for both groups come from tag_concepts.py (OpenAlex's V3 tagger, document type Conference, no venue), so tag
differences cannot separate them.

Inputs (A4S = /scratch/.../sdc_a4s): a4s_tags.parquet, human2025_tags.parquet (id, concept_id, score, chained)
Output: A4S/convergence.parquet  id, group (a4s | human), cs (tagged computer science), n_concepts, size_H0, size_H1,
        n_H0, n_H1

Usage: python a4s_convergence.py
"""
import os
import pickle

import numpy as np
import pandas as pd
from scipy.stats import rankdata

JE = "/project/jevans/jerryluo8/openalex_embeddings"
A4S = f"/scratch/midway3/{os.environ['USER']}/sdc_a4s"
CS = 41008148

with open(f"{JE}/ph_info/computer_science/homology_papers_2024.p", "rb") as f:
    hp = pickle.load(f)
hp = hp[["dimension", "death", "death_concepts"]].reset_index(drop=True)
hp = hp[hp["dimension"].isin([0, 1])]
n_conc = hp["death_concepts"].apply(lambda c: len(set(c)) if c is not None else 0)
hp = hp[np.isfinite(hp["death"].astype(float)) & (n_conc == hp["dimension"] + 2)].copy()
for d in (0, 1):
    m = hp["dimension"] == d
    hp.loc[m, "pct"] = rankdata(hp.loc[m, "death"].to_numpy(float), method="max") / m.sum()
holes = [(int(r.dimension), float(r.pct), frozenset(int(c[1:]) for c in r.death_concepts)) for r in hp.itertuples()]
print(f"{len(holes)} holes (H0 {sum(h[0] == 0 for h in holes)}, H1 {sum(h[0] == 1 for h in holes)})", flush=True)

# Index holes by one of their concepts so each paper checks only holes it could fill.
by_concept = {}
for i, (_, _, cs) in enumerate(holes):
    by_concept.setdefault(min(cs), []).append(i)

rows = []
for group, path in [("a4s", f"{A4S}/a4s_tags.parquet"), ("human", f"{A4S}/human2025_tags.parquet")]:
    t = pd.read_parquet(path)
    for pid, g in t.groupby("id"):
        concepts = set(g["concept_id"].dropna().astype("int64"))
        best, count = {0: 0.0, 1: 0.0}, {0: 0, 1: 0}
        for c in concepts:
            for i in by_concept.get(c, ()):
                d, pct, need = holes[i]
                if need <= concepts:
                    best[d] = max(best[d], pct)
                    count[d] += 1
        rows.append({"id": pid, "group": group, "cs": CS in concepts, "n_concepts": len(concepts),
                     "size_H0": best[0], "size_H1": best[1], "n_H0": count[0], "n_H1": count[1]})
    print(group, "done", flush=True)

out = pd.DataFrame(rows)
out.to_parquet(f"{A4S}/convergence.parquet", index=False)
print(out.groupby(["group", "cs"]).agg(n=("id", "size"), gap_share=("size_H0", lambda x: (x > 0).mean()),
      loop_share=("size_H1", lambda x: (x > 0).mean()), concepts=("n_concepts", "mean")).round(3))
