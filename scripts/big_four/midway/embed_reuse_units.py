"""Step 2 of the reuse effective-rank pipeline (Midway3, GPU): embed the text units.

Model: sentence-transformers/all-MiniLM-L6-v2 through transformers (mean pooling over the attention mask, then L2
normalisation, as the model card specifies), fp16, MAX_LEN tokens. Weights come from HF_HOME (downloaded on the
login node; compute nodes run offline). Array task i embeds shards i, i + n_tasks, ...; within a shard texts are
batched by length and the embeddings written back in file order.

Usage: python embed_reuse_units.py <task_id> <n_tasks>
Output: /scratch/midway3/$USER/sdc_reuse/emb/emb_XX.npy (float16, rows aligned with units_XX.parquet)
"""
import glob, os, sys, time
import numpy as np
import pyarrow.parquet as pq
import torch
from transformers import AutoModel, AutoTokenizer

MODEL, MAX_LEN, BATCH = "sentence-transformers/all-MiniLM-L6-v2", 128, 1024
OUT = f"/scratch/midway3/{os.environ['USER']}/sdc_reuse"
task, n_tasks = int(sys.argv[1]), int(sys.argv[2])
os.makedirs(f"{OUT}/emb", exist_ok=True)
t0 = time.time()
def log(*a): print(f"[{time.time() - t0:7.0f}s]", *a, flush=True)

tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModel.from_pretrained(MODEL, torch_dtype=torch.float16).cuda().eval()
log("device:", torch.cuda.get_device_name(0))
shards = sorted(glob.glob(f"{OUT}/units/units_*.parquet"))[task::n_tasks]
for path in shards:
    name = os.path.basename(path).replace("units_", "emb_").replace(".parquet", ".npy")
    if os.path.exists(f"{OUT}/emb/{name}"):
        log("skip", name); continue
    texts = pq.read_table(path, columns=["text"]).column("text").to_pylist()
    order = np.argsort([len(t) for t in texts])
    emb = np.zeros((len(texts), model.config.hidden_size), dtype=np.float16)
    with torch.inference_mode():
        for i in range(0, len(order), BATCH):
            idx = order[i:i + BATCH]
            enc = tok([texts[j] for j in idx], padding=True, truncation=True, max_length=MAX_LEN, return_tensors="pt").to("cuda")
            h = model(**enc).last_hidden_state
            m = enc["attention_mask"].unsqueeze(-1).to(h.dtype)
            v = (h * m).sum(1) / m.sum(1).clamp(min=1)
            v = torch.nn.functional.normalize(v.float(), dim=1)
            emb[idx] = v.cpu().numpy().astype(np.float16)
    np.save(f"{OUT}/emb/{name}.part.npy", emb)
    os.rename(f"{OUT}/emb/{name}.part.npy", f"{OUT}/emb/{name}")
    log(name, len(texts), "units")
log("done")
