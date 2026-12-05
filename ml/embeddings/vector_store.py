import numpy as np
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def _transformer_sim(model, text1: str, text2: str) -> float:
    try:
        embs = model.encode([text1, text2])
        sim = float(cosine_similarity([embs[0]], [embs[1]])[0][0])
        return max(0.0, min(1.0, sim))
    except Exception:
        return -1.0


def _jaccard_sim(text1: str, text2: str) -> float:
    w1 = set(text1.lower().split())
    w2 = set(text2.lower().split())
    if not w1 or not w2:
        return 0.0
    return float(len(w1.intersection(w2)) / len(w1.union(w2)))


def _tfidf_sim(text1: str, text2: str) -> float:
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    try:
        tfidf_matrix = vectorizer.fit_transform([text1, text2])
        sim = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        return max(0.0, min(1.0, sim))
    except Exception:
        return _jaccard_sim(text1, text2)


class VectorStore:
    """Semantic Vector Store with embedding calculation & TF-IDF Cosine similarity."""

    def __init__(self):
        self.use_transformer = False
        self.model = None
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.use_transformer = True
        except Exception:
            self.use_transformer = False

    def compute_similarity(self, text1: str, text2: str) -> float:
        if not text1 or not text2:
            return 0.0
        if text1.strip().lower() == text2.strip().lower():
            return 1.0
        if self.use_transformer and self.model:
            sim = _transformer_sim(self.model, text1, text2)
            if sim >= 0.0:
                return sim
        return _tfidf_sim(text1, text2)


vector_store = VectorStore()
