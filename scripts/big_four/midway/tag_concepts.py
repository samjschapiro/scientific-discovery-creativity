"""Tag papers with OpenAlex (MAG) concepts using OpenAlex's own concept tagger, V3, on Midway3.

Port of ourresearch/openalex-concept-tagging V3/003_Deploy/model_to_api/container/mag_model/predictor.py, with the
same cleaning, tokenisation (title cut to 32 tokens, abstract to 256), thresholds (level 0-1 concepts at score >= 0.32,
others at >= 0.41, among the top 20; the top concept if none passes) and ancestor-chain completion. Only the Flask
server is removed. Abstracts are plain text; as in the original's inverted-abstract path they are dropped unless they
have more than 30 and fewer than 1000 words.

Model files: s3://openalex-public-models/openalex-concept-tagger-model-files/V3/ (public), in MODEL below.
Environment: TensorFlow 2.15 (the last release with Keras 2, which this SavedModel needs), in VENV below.

Input parquet: id, title, abstract, doc_type (one of Journal, Conference, Repository, Thesis, Book, BookChapter, or
null), journal (venue name or null).
Output parquet: id, concept_id (OpenAlex concept id as an integer, as in works_to_concepts), score, chained (true if
added only to complete a chain to a level-0 concept).

Usage (from the folder holding this script):
    $VENV/bin/python tag_concepts.py input.parquet output.parquet
"""
import os
import pickle
import re
import sys

import numpy as np
import pandas as pd
import tensorflow as tf

MODEL = f"/scratch/midway3/{os.environ['USER']}/sdc_tagger/model"
BATCH = 64


def load(name):
    with open(os.path.join(MODEL, name), "rb") as f:
        return pickle.load(f)


level_0_1_ids = load("level_0_1_ids.pkl")
doc_vocab = load("doc_type_vocab.pkl")
journal_vocab = load("journal_name_vocab.pkl")
title_vocab = load("paper_title_vocab.pkl")
tag_id_vocab = load("tag_id_vocab.pkl")
ancestors = load("ancestor_chains.pkl")

raw = tf.keras.models.load_model(os.path.join(MODEL, "model"), compile=False)
raw.trainable = False
model = tf.keras.Model(inputs=raw.inputs, outputs=tf.math.top_k(raw.outputs, k=250))
model.trainable = False
for layer in model.layers:
    if isinstance(layer, tf.keras.layers.Dropout) and hasattr(layer, "rate"):
        layer.rate = 0.0


def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = re.sub("[^a-zA-Z0-9 ]+", " ", text.lower())
    return re.sub(" +", " ", text).strip()


def clean_abstract(text):
    if not isinstance(text, str) or not 30 < len(text.split()) < 1000:
        return ""
    return clean_text(text)


def tok_feature(x, vocab):
    return [vocab.get(x, vocab.get("[UNK]"))] if x else [vocab.get("[NONE]")]


def tok_text(x):
    return [title_vocab.get(w, title_vocab.get("[UNK]")) for w in x.split(" ")] if x else [title_vocab.get("[NONE]")]


def tags_for(score, pred):
    score_of = dict(zip(pred, score))
    picked = []
    for i in range(20):
        if (pred[i] in level_0_1_ids and score[i] >= 0.32) or score[i] >= 0.41:
            picked.append(pred[i])
    if not picked:
        picked = [pred[0]]
    chain = []
    for p in picked:
        if p in chain:
            continue
        chains = ancestors[p]["anc_ids"]
        if chains:
            if len(chains) == 1:
                chain += chains[0]
            else:
                chain += chains[int(np.argmax([np.sum([score_of.get(x, 0.0) for x in c]) for c in chains]))]
    rows = [(p, score_of[p], False) for p in picked]
    rows += [(x, score_of.get(x, 0.0), True) for x in set(chain) if x not in picked]
    return [(tag_id_vocab.get(p), float(s), c) for p, s, c in rows]


def main(inp, outp):
    df = pd.read_parquet(inp)
    out = []
    for b in range(0, len(df), BATCH):
        d = df.iloc[b:b + BATCH]
        titles = [tok_text(clean_text(t))[:32] for t in d["title"]]
        abstracts = [tok_text(clean_abstract(a))[:256] for a in d["abstract"]]
        docs = [tok_feature(x if isinstance(x, str) else None, doc_vocab) for x in d["doc_type"]]
        journals = [tok_feature(x.lower() if isinstance(x, str) else None, journal_vocab) for x in d["journal"]]
        res = model([tf.ragged.constant(titles).to_tensor(shape=[None, 32]),
                     tf.ragged.constant(abstracts).to_tensor(shape=[None, 256]),
                     tf.convert_to_tensor(docs), tf.convert_to_tensor(journals)])
        scores, preds = res.values.numpy()[0], res.indices.numpy()[0]
        for pid, s, p in zip(d["id"], scores, preds):
            out += [(pid, cid, sc, ch) for cid, sc, ch in tags_for(s.tolist(), p.tolist())]
        print(f"{b + len(d)}/{len(df)}", flush=True)
    pd.DataFrame(out, columns=["id", "concept_id", "score", "chained"]).to_parquet(outp, index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
