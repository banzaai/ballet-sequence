"""Build and query a transition graph from an EmbeddingIndex.

Usage:
  - Import functions and pass an existing EmbeddingIndex instance.
  - Or run as a script to build & persist a graph for the sample dataset.
"""
from pathlib import Path
import json
from typing import Optional, Dict, List
from embeddings import EmbeddingIndex, normalize_text
import faiss
def build_transition_graph(emb_index: EmbeddingIndex, top_k: int = 5, min_score: Optional[float] = None, persist: bool = False, batch_size: int = 512) -> Dict[str, List[Dict]]:
    import numpy as np
    import faiss

    if not hasattr(emb_index, 'X') or emb_index.X is None:
        raise RuntimeError("emb_index has no embeddings (X)")

    X = np.ascontiguousarray(emb_index.X, dtype=np.float32)
    n, dim = X.shape
    ids = emb_index.ids
    if len(ids) != n:
        raise RuntimeError(f"ids length {len(ids)} != embeddings rows {n}")

    # ensure faiss index exists and matches X
    idx_obj = getattr(emb_index, 'index', None)
    need_build = False
    if idx_obj is None:
        need_build = True
    else:
        if getattr(idx_obj, 'd', None) != dim or getattr(idx_obj, 'ntotal', None) != n:
            need_build = True

    if need_build:
        idx = faiss.IndexFlatIP(dim)
        idx.add(X)
        emb_index.index = idx
        # optional: attempt to persist emb_index.cache_dir / 'faiss.index'

    # compute how many neighbors to request (include self)
    k_search = min(top_k + 1, n) if n > 0 else 1

    # Perform batched searches to avoid passing the whole X at once to faiss
    try:
        # preallocate containers
        all_idxs = np.empty((n, k_search), dtype=np.int64)
        all_scores = np.empty((n, k_search), dtype=np.float32)

        for start in range(0, n, batch_size):
            end = min(n, start + batch_size)
            batch_X = np.ascontiguousarray(X[start:end])
            # faiss expects float32 contiguous arrays
            scores_b, idxs_b = emb_index.index.search(batch_X, k_search)
            all_idxs[start:end] = idxs_b
            all_scores[start:end] = scores_b

        scores = all_scores
        idxs = all_idxs
    except Exception as e:
        raise RuntimeError(f"FAISS batched search failed: {e}") from e

    graph = {}
    for i in range(n):
        neigh = []
        for j, score in zip(idxs[i], scores[i]):
            # faiss may return -1 for missing neighbors; skip those
            if int(j) < 0:
                continue
            if j == i:
                continue
            if min_score is not None and float(score) < min_score:
                continue
            neigh.append({"term": ids[int(j)], "score": float(score)})
            if len(neigh) >= top_k:
                break
        graph[ids[i]] = neigh

    emb_index.transition_graph = graph

    # persist if requested
    if persist:
        try:
            save_transition_graph(graph, emb_index)
        except Exception:
            # don't fail the build on persistence errors
            pass

    return graph


# new helpers: save/load graph to emb_index.cache_dir or .embeddings_cache
def _graph_cache_path(emb_index: EmbeddingIndex) -> Path:
    cache_dir = getattr(emb_index, 'cache_dir', None)
    if cache_dir is None:
        base = Path('.') / '.embeddings_cache'
    else:
        base = Path(cache_dir)
    base.mkdir(parents=True, exist_ok=True)
    return base / 'transition_graph.json'


def save_transition_graph(graph: Dict[str, List[Dict]], emb_index: EmbeddingIndex) -> Path:
    path = _graph_cache_path(emb_index)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(graph, fh, ensure_ascii=False, indent=2)
    return path


def load_transition_graph(emb_index: EmbeddingIndex) -> Optional[Dict[str, List[Dict]]]:
    path = _graph_cache_path(emb_index)
    if not path.exists():
        return None
    with open(path, 'r', encoding='utf-8') as fh:
        graph = json.load(fh)
    emb_index.transition_graph = graph
    return graph


def recommend_next(emb_index: EmbeddingIndex, term: str, k: int = 5, min_score: Optional[float] = None) -> List[Dict]:
    """Return recommended next steps for a given term.

    If emb_index.transition_graph is not present, the function will build it on-demand using k.
    """
    norm = normalize_text(term)
    graph = getattr(emb_index, "transition_graph", None)
    # try loading cached graph first
    if graph is None:
        graph = load_transition_graph(emb_index)
    if graph is None:
        graph = build_transition_graph(emb_index, top_k=k, min_score=min_score)
    neigh = graph.get(norm) or []
    if min_score is not None:
        neigh = [n for n in neigh if n["score"] >= min_score]
    return neigh[:k]


def setup_transition_graph(emb: EmbeddingIndex, term: str):
    return recommend_next(emb, term, k=5)

if __name__ == "__main__":
    emb = EmbeddingIndex()
    # persist the built graph so the app/service can load it later without rebuilding
    graph = build_transition_graph(emb, top_k=5, persist=True)