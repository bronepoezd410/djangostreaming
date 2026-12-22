"""Download pinned ONNX assets. No Hugging Face account or runtime network needed."""
import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

MODELS = {
    "e5": ("multilingual-e5-small", "761b726dd34fb83930e26aab4e9ac3899aa1fa78",
           "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
           "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
    "mini": ("paraphrase-multilingual-MiniLM-L12-v2", "2c4055b12046f11709e9df2c122e59ffbdc2f900",
             "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
             "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441"),
}


def download(model):
    folder = Path(__file__).resolve().parents[1] / "StreamingCepu/.semantic" / model
    folder.mkdir(parents=True, exist_ok=True)
    name, revision, weights, tokenizer = MODELS[model]
    for file, digest in [("onnx/model_quantized.onnx", weights), ("tokenizer.json", tokenizer)]:
        path = folder / Path(file).name
        if path.exists():
            with path.open("rb") as current:
                if hashlib.file_digest(current, "sha256").hexdigest() == digest:
                    print("Verified", path.name)
                    continue
        url = f"https://huggingface.co/Xenova/{name}/resolve/{revision}/{file}"
        h = hashlib.sha256()
        with NamedTemporaryFile(dir=folder, delete=False) as tmp:
            temp = Path(tmp.name)
        try:
            with urlopen(url, timeout=120) as source, temp.open("wb") as target:
                while chunk := source.read(1024 * 1024):
                    h.update(chunk)
                    target.write(chunk)
            if h.hexdigest() != digest:
                raise ValueError(f"Unexpected digest for {file}")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="e5", choices=MODELS)
    download(parser.parse_args().model)
