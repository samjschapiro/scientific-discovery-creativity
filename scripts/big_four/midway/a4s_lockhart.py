"""Content surprise and emergence (Lockhart et al. 2026) for Agents4Science 2025 papers and the 2025 comparison papers,
from Jeff Lockhart's saved models in /project/jevans/tip, on Midway3.

Content surprise (oac26s_surprise in merged_oa, the l_surprise of our builds): Lockhart's hypergraph embedding model
over each paper's level >= 2 OpenAlex concept names (model12_all_oa, oa_c26s_vecs, saved 2024-12-06; vocabulary
vectors/oa_c26s_vocab.tsv). For a paper with concept set S and year-t embeddings E (50 dims), novelty =
sum_k prod_{i in S} E[i,k] / prod_{i in S} sum_k E[i,k] (hyperEmbed.HyperEmbed.get_novelty) and surprise = -ln(novelty),
scored with the model of the year before publication. Lockhart's training data end in early 2024 (3.9M papers for 2023,
7,266 for 2024), so the 2024 model is barely trained: we score with the 2023 model (surprise_m2023, used) and also report
the 2024 model (surprise_m2024). Before scoring, the formula is checked against Lockhart's saved scores for 2023 papers
under the 2022 model.

Emergence (DiscAtoms; network_model/OA_js/results/DiscAtoms/papers_labeling.py): a paper's embedding is the normalised
mean of its keywords' embeddings (Emb_KW_PerYear/5yr_windows/<year>.pkl; keywords = lower-cased level >= 2 concept
names); distance = 1 - cosine to the nearest emerging-area centroid (<subject>_sorted_validkws_1p.json) among the
paper's own level-0 subjects. Latest year available: 2023. Emergence is then the reversed percent rank of distance within
subject (done downstream among the comparison papers, as in our extraction of Lockhart's emergence).

Concepts for both groups come from tag_concepts.py, so both are tagged the same way.

Inputs (A4S = /scratch/.../sdc_a4s): a4s_tags.parquet, human2025_tags.parquet, concept_names.parquet
Output: A4S/lockhart.parquet  id, group, n_c26s (concepts found in the surprise vocabulary), surprise_m2023,
        surprise_m2024, n_kw (keywords with an embedding), emer_distance, emer_subject, emer_keyword

Usage: python a4s_lockhart.py
"""
import glob
import json
import os

import duckdb
import numpy as np
import pandas as pd
import torch

TIP = "/project/jevans/tip"
M12 = f"{TIP}/model12_all_oa"
MODELS = f"{M12}/saved_models/oa_c26s_vecs/2024-12-06"
DA = f"{TIP}/network_model/OA_js/results"
A4S = f"/scratch/midway3/{os.environ['USER']}/sdc_a4s"
EMER_YEAR = 2023


def emb(year):
    return torch.load(f"{MODELS}/model_{year}.pt", map_location="cpu")["embedding.weight"].double().numpy()


def surprise(E, idx):
    if not idx:
        return np.nan
    e = E[idx]
    return float(-np.log(e.prod(axis=0).sum() / e.sum(axis=1).prod()))


# 0. Check the formula against Lockhart's saved scores (2023 papers, 2022 model).
E22 = emb(2022)
lines = []
for f in sorted(glob.glob(f"{M12}/oa_c26s_vecs/2023/*.csv"))[:3]:
    lines += [l.strip().split(";") for l in open(f) if l.strip()]
ours = pd.DataFrame({"UID": [l[0] for l in lines], "mine": [surprise(E22, [int(i) for i in l[1:]]) for l in lines]})
saved = duckdb.connect().execute(f"""SELECT UID, surprise FROM read_csv('{M12}/scores/oa_c26s_vecs/2024-12-06/scores_2023_*.tsv.gz',
    delim='\t', header=true) WHERE modelyear = 2022 AND UID IN (SELECT UID FROM ours)""").df()
chk = ours.merge(saved, on="UID")
print(f"formula check: {len(chk)} papers, max abs diff {np.abs(chk.mine - chk.surprise.astype(float)).max():.2e}, "
      f"corr {np.corrcoef(chk.mine, chk.surprise.astype(float))[0, 1]:.6f}", flush=True)

# 1. Concepts of the focal papers.
con = duckdb.connect()
tags = con.execute(f"""SELECT t.id, t.grp, n.display_name nm, n.level FROM (
    SELECT id, 'a4s' grp, concept_id FROM read_parquet('{A4S}/a4s_tags.parquet')
    UNION ALL SELECT id, 'human' grp, concept_id FROM read_parquet('{A4S}/human2025_tags.parquet')) t
  JOIN read_parquet('{A4S}/concept_names.parquet') n USING (concept_id)""").df()
vocab = pd.read_csv(f"{M12}/vectors/oa_c26s_vocab.tsv", sep="\t", keep_default_na=False)
v_idx = dict(zip(vocab["term"], vocab["index"]))
hi = tags[tags.level >= 2]
cover = hi.nm.isin(v_idx).mean()
print(f"level >= 2 concept tags found in the surprise vocabulary: {cover:.3f}", flush=True)

E23, E24 = emb(2023), emb(2024)
keys = pd.read_pickle(f"{DA}/Emb_KW_PerYear/5yr_windows/{EMER_YEAR}.pkl")
k_emb = dict(zip(keys["Keyword"], keys["Embedding"]))
areas, area_subj = [], []
for f in sorted(glob.glob(f"{DA}/DiscAtoms/{EMER_YEAR}/*_sorted_validkws_1p.json")):
    subj = os.path.basename(f).replace("_sorted_validkws_1p.json", "")
    for a in json.load(open(f)):
        areas.append(a)
        area_subj.append(subj)
cent = np.stack([np.mean(np.stack([k_emb[k] for k in a if k in k_emb]), axis=0) for a in areas])  # area centroids
cent = (cent.T / np.linalg.norm(cent, axis=1)).T
area_subj = np.array(area_subj)
print(f"emerging areas {EMER_YEAR}: {len(areas)} in {len(set(area_subj))} subjects", flush=True)

rows = []
for (pid, grp), g in tags.groupby(["id", "grp"]):
    c26 = sorted({v_idx[n] for n in g.loc[g.level >= 2, "nm"] if n in v_idx})
    kws = [k_emb[n.lower()] for n in g.loc[g.level >= 2, "nm"] if n.lower() in k_emb]
    subjs = {n.lower().replace(" ", "_") for n in g.loc[g.level == 0, "nm"]}
    d = subj = kw = None
    m = np.isin(area_subj, list(subjs))
    if kws and m.any():
        p = np.mean(kws, axis=0)
        p = p / np.linalg.norm(p)
        dist = 1 - cent[m] @ p
        j = int(np.argmin(dist))
        d, subj, kw = float(dist[j]), area_subj[m][j], areas[np.flatnonzero(m)[j]][-1]
    rows.append({"id": pid, "group": grp, "n_c26s": len(c26), "surprise_m2023": surprise(E23, c26),
                 "surprise_m2024": surprise(E24, c26), "n_kw": len(kws), "emer_distance": d, "emer_subject": subj,
                 "emer_keyword": kw})
out = pd.DataFrame(rows)
out.to_parquet(f"{A4S}/lockhart.parquet", index=False)
print(out.groupby("group").agg(n=("id", "size"), surprise=("surprise_m2023", "median"),
      surprise_24=("surprise_m2024", "median"), has_emer=("emer_distance", lambda x: x.notna().mean()),
      distance=("emer_distance", "median")).round(3), flush=True)
