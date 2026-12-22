"""Private stateless transport. Only the current public vectors stay in RAM."""
import hashlib
import json
from threading import Lock

import numpy as np

from .semantic import encode

CORPORA = ("films", "guides", "help")
INDEX = {}
LOCK = Lock()
MAX_BYTES = 4 * 1024 * 1024


def retrieve(corpus, documents, query, limit):
    # Reconcile the entire corpus before ranking, never mix old and new generations.
    fingerprints = {key: hashlib.sha256(text.encode()).hexdigest() for key, text in documents.items()}
    with LOCK:
        previous = INDEX.get(corpus, {})
        changed = [key for key, digest in fingerprints.items()
                   if key not in previous or previous[key][0] != digest]
        current = {key: previous[key] for key, digest in fingerprints.items()
                   if key in previous and previous[key][0] == digest}
        for start in range(0, len(changed), 8):
            keys = changed[start:start+8]
            vectors = encode("e5", [documents[key] for key in keys])
            for key, vector in zip(keys, vectors, strict=True):
                current[key] = (fingerprints[key], vector)
        INDEX[corpus] = current
        hits = []
        if query and current:
            keys = sorted(current)
            matrix = np.stack([current[key][1] for key in keys])
            vector = encode("e5", [query], query=True)[0]
            scores = np.einsum("ij,j->i", matrix, vector)
            hits = [keys[i] for i in np.argsort(-scores, kind="stable")[:limit]]
        return {"hits": hits, "indexed": len(current), "updated": len(changed)}


def application(environ, start_response):
    def respond(status, body):
        start_response(status, [("Content-Type", "application/json"), ("Cache-Control", "no-store")])
        return [json.dumps(body).encode()]

    if environ["PATH_INFO"] == "/health":
        return respond("200 OK", {"status": "alive"})
    if environ["REQUEST_METHOD"] != "POST" or environ["PATH_INFO"] != "/v1/retrieve":
        return respond("404 Not Found", {})
    try:
        size = int(environ.get("CONTENT_LENGTH") or "0")
        if not 0 < size <= MAX_BYTES:
            return respond("413 Payload Too Large", {})
        data = json.loads(environ["wsgi.input"].read(size))
        corpus, docs = data["corpus"], data["documents"]
        query, limit = data["query"], data["limit"]
        if not (corpus in CORPORA and isinstance(query, str) and len(query) <= 255
                and type(limit) is int and 1 <= limit <= (5000 if corpus == 'films' else 10)
                and isinstance(docs, dict) and len(docs) <= 5000
                and all(len(k) <= 80 and isinstance(v, str) and len(v) <= 8192 for k, v in docs.items())):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        return respond("400 Bad Request", {})
    try:
        result = retrieve(corpus, docs, query, limit)
    except Exception:
        # Never log submitted text or the request body.
        return respond("503 Service Unavailable", {"error": "encoder unavailable"})
    return respond("200 OK", result)
