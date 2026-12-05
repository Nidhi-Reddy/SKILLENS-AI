import numpy as np
from typing import List, Dict, Any
from sklearn.cluster import KMeans

class HistoricalCandidateModel:
    """Historical Successful Candidate Capability Vector Model and Clustering."""

    def __init__(self, n_clusters: int = 3):
        self.n_clusters = n_clusters
        self.kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        self.is_fitted = False
        self.feature_names: List[str] = []

    def fit_historical_candidates(self, candidate_vectors: List[Dict[str, float]]) -> Dict[str, Any]:
        if not candidate_vectors:
            return {"status": "no_data"}

        # Collect unique skill feature names
        all_skills = set()
        for vec in candidate_vectors:
            all_skills.update(vec.keys())
        self.feature_names = sorted(list(all_skills))

        # Build feature matrix X
        X = []
        for vec in candidate_vectors:
            row = [vec.get(sk, 0.0) for sk in self.feature_names]
            X.append(row)

        X = np.array(X)
        if len(X) < self.n_clusters:
            self.n_clusters = max(1, len(X))
            self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)

        self.kmeans.fit(X)
        self.is_fitted = True

        cluster_stats = {}
        for c_idx in range(self.n_clusters):
            centroid = self.kmeans.cluster_centers_[c_idx]
            top_skills = {}
            for s_idx, s_name in enumerate(self.feature_names):
                top_skills[s_name] = float(centroid[s_idx])
            cluster_stats[f"cluster_{c_idx}"] = {
                "sample_count": int(np.sum(self.kmeans.labels_ == c_idx)),
                "skill_means": top_skills
            }

        return cluster_stats

    def get_benchmark_relevance(self, skill_name: str) -> float:
        """Returns average benchmark proficiency required by historical top candidates."""
        if not self.is_fitted or skill_name not in self.feature_names:
            return 0.7  # Default prior
        idx = self.feature_names.index(skill_name)
        means = self.kmeans.cluster_centers_[:, idx]
        return float(np.mean(means))
