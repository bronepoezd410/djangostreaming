"""Local exact cosine retrieval. No network calls in the request path."""
from functools import lru_cache
from pathlib import Path
from threading import Lock
from tempfile import NamedTemporaryFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / ".semantic"
LOCK = Lock()


def passage(row):
    # Keep plot and Russian labels before potentially long cast lists.
    return " ".join([row["title"], row.get("synopsis", row["text"]),
                     *row["genres"], *row.get("tags", []), *row.get("atmosphere", []),
                     *row["countries"], *(name for group in row["people"].values() for name in group)])


@lru_cache(maxsize=2)
def encoder(model):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    folder = ROOT / model
    if not all((folder / f).is_file() for f in ("tokenizer.json", "model_quantized.onnx")):
        raise FileNotFoundError("Run tools/download_search.py first")
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=192 if model == "e5" else 128)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>") or 0)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(folder / "model_quantized.onnx"), options,
                                   providers=["CPUExecutionProvider"])
    return tokenizer, session


def encode(model, texts, query=False):
    tok, session = encoder(model)
    prefix = ("query: " if query else "passage: ") if model == "e5" else ""
    tokens = tok.encode_batch([prefix + text for text in texts])
    ids = np.asarray([t.ids for t in tokens], dtype=np.int64)
    mask = np.asarray([t.attention_mask for t in tokens], dtype=np.int64)
    inputs = dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
    output = session.run(None, {k.name: inputs[k.name] for k in session.get_inputs()})[0]
    vectors = (output * mask[:, :, None].astype(np.float32)).sum(axis=1)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9)


def build(model, rows):
    folder = ROOT / model
    docs = [passage(row) for row in rows]
    vectors = np.vstack([encode(model, docs[i:i+8]) for i in range(0, len(docs), 8)])
    with NamedTemporaryFile(dir=folder, delete=False) as tmp:
        np.savez(tmp, vectors=vectors, keys=[r["id"] for r in rows])
    Path(tmp.name).replace(folder / "index.npz")
    return vectors.shape


@lru_cache(maxsize=2)
def read_index(path, stamp):
    with np.load(path, allow_pickle=False) as data:
        return data["keys"].tolist(), data["vectors"]


def rank(text, model="e5"):
    path = ROOT / model / "index.npz"
    with LOCK:
        keys, vectors = read_index(path, path.stat().st_mtime_ns)
        scores = np.einsum("ij,j->i", vectors, encode(model, [text], query=True)[0])
    return [keys[i] for i in np.argsort(-scores, kind="stable")]
