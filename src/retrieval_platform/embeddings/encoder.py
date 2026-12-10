"""Embedding encoders.

Two backends behind one interface:

- SentenceTransformerEncoder: a pretrained Sentence Transformers model
  (default 'sentence-transformers/all-MiniLM-L6-v2'). Needs the model weights
  to be downloadable or present in the local Hugging Face cache.
- LSAEncoder: TF-IDF (word 1-2 grams + character 3-5 grams) reduced with
  truncated SVD (latent semantic analysis), fitted on the indexed chunks.
  Fully offline and deterministic; used for the measured results in this repo
  because the build environment could not download pretrained model weights.

The LSA model is fitted once per full index build and then frozen; incremental
updates encode new chunks with the frozen model (vocabulary drift is reported
by the index health check as `encoder_fitted_on_chunks` vs active chunks).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Protocol

import joblib
import numpy as np
from scipy.sparse import hstack
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from ..common.text import tokenize


class Encoder(Protocol):
    name: str
    version: str
    dim: int

    def encode(self, texts: list[str]) -> np.ndarray: ...


def _l2(x: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(x, axis=1, keepdims=True)
    n[n == 0] = 1.0
    return (x / n).astype(np.float32)


def _tok(text: str) -> list[str]:
    return tokenize(text)


class LSAEncoder:
    name = "lsa"

    def __init__(self, n_components: int = 96, random_state: int = 13):
        self.n_components = n_components
        self.random_state = random_state
        self.word = TfidfVectorizer(tokenizer=_tok, token_pattern=None, lowercase=False, ngram_range=(1, 2),
                                    sublinear_tf=True, min_df=1)
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=1,
                                    lowercase=True)
        self.svd: TruncatedSVD | None = None
        self.version = "unfitted"
        self.dim = 0
        self.fitted_on = 0

    def _features(self, texts: list[str]):
        return hstack([self.word.transform(texts), self.char.transform(texts) * 0.5]).tocsr()

    def fit(self, texts: list[str]) -> "LSAEncoder":
        self.word.fit(texts)
        self.char.fit(texts)
        x = self._features(texts)
        k = max(2, min(self.n_components, x.shape[0] - 1, x.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=k, random_state=self.random_state, algorithm="arpack")
        self.svd.fit(x)
        self.dim = k
        self.fitted_on = len(texts)
        h = hashlib.sha256(json.dumps([self.n_components, self.random_state, texts]).encode()).hexdigest()[:12]
        self.version = f"lsa-{k}d-{h}"
        return self

    def encode(self, texts: list[str]) -> np.ndarray:
        if self.svd is None:
            raise RuntimeError("LSAEncoder must be fitted before encoding")
        return _l2(self.svd.transform(self._features(texts)))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @staticmethod
    def load(path: Path) -> "LSAEncoder":
        return joblib.load(path)


class SentenceTransformerEncoder:
    name = "sentence-transformers"

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", device: str = "cpu",
                 batch_size: int = 32):
        from sentence_transformers import SentenceTransformer  # imported lazily: heavy

        self.model = SentenceTransformer(model_name, device=device)
        self.model_name = model_name
        self.batch_size = batch_size
        self.dim = int(self.model.get_sentence_embedding_dimension())
        self.version = f"st-{model_name.split('/')[-1]}"

    def fit(self, texts: list[str]) -> "SentenceTransformerEncoder":
        return self  # pretrained; nothing to fit

    def encode(self, texts: list[str]) -> np.ndarray:
        v = self.model.encode(texts, batch_size=self.batch_size, normalize_embeddings=True,
                              show_progress_bar=False)
        return np.asarray(v, dtype=np.float32)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.with_suffix(".json").write_text(json.dumps({"model_name": self.model_name}))


def make_encoder(cfg: dict):
    backend = cfg.get("backend", "lsa")
    if backend == "lsa":
        return LSAEncoder(cfg.get("lsa", {}).get("n_components", 96), cfg.get("lsa", {}).get("random_state", 13))
    if backend == "sentence-transformers":
        st = cfg.get("sentence_transformers", {})
        return SentenceTransformerEncoder(st.get("model_name", "sentence-transformers/all-MiniLM-L6-v2"),
                                          st.get("device", "cpu"))
    raise ValueError(f"unknown embedding backend {backend}")
