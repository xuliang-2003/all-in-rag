"""Quantized BGE embeddings, with an on-disk cache keyed by corpus and model."""
import hashlib
import os
from urllib.request import urlopen

from photos import CACHE

VERSION = "75c43b069aac4d136ba6bc1122f995fedcfd2781"
URL = f"https://huggingface.co/Xenova/bge-small-zh-v1.5/resolve/{VERSION}/"
FILES = {
    "tokenizer.json": "48cea5d44424912a6fd1ea647bf4fe50b55ab8b1e5879c3275f80e339e8fae26",
    "onnx/model_quantized.onnx": "15b717c382bcb518ba457b93ea6850ede7f4f1cd8937454aa06972366cd19bcc",
}


def download():
    CACHE.mkdir(exist_ok=True)
    for name, checksum in FILES.items():
        target = CACHE / name.split("/")[-1]
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == checksum:
            continue
        with urlopen(URL + name, timeout=90) as response:
            data = response.read(32_000_000)
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError("Model checksum mismatch")
        target.write_bytes(data)


class Vectors:
    def __init__(self, texts):
        import faiss
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        self.tokenizer = Tokenizer.from_file(str(CACHE / "tokenizer.json"))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=256)
        options = ort.SessionOptions()
        options.intra_op_num_threads = min(4, os.cpu_count() or 1)
        self.session = ort.InferenceSession(str(CACHE / "model_quantized.onnx"), options,
                                            providers=["CPUExecutionProvider"])
        key = hashlib.sha256((VERSION + "/256/" + "\0".join(texts)).encode()).hexdigest()
        path = CACHE / f"{key}.npy"
        if path.exists():
            matrix = np.load(path, allow_pickle=False)
        else:
            order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
            batches = [self.encode([texts[j] for j in order[i:i+16]])
                       for i in range(0, len(order), 16)]
            matrix = np.vstack(batches)[np.argsort(order)]
            temp = path.with_suffix(".tmp.npy")
            np.save(temp, matrix)
            temp.replace(path)
        self.index = faiss.IndexFlatIP(matrix.shape[1])
        self.index.add(matrix)

    def encode(self, texts):
        np = self.np
        tokens = self.tokenizer.encode_batch(texts)
        inputs = {name: np.array([getattr(t, attr) for t in tokens], dtype=np.int64)
                  for name, attr in [("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                     ("token_type_ids", "type_ids")]}
        cls = self.session.run(None, inputs)[0][:, 0, :]
        return np.ascontiguousarray(cls / np.linalg.norm(cls, axis=1, keepdims=True))

    def rank(self, question):
        q = self.encode(["为这个句子生成表示以用于检索相关文章：" + question])
        _, hits = self.index.search(q, self.index.ntotal)
        return hits[0].tolist()


if __name__ == "__main__":
    download()
