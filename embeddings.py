import json
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
import unicodedata
import re
from pathlib import Path

def normalize_text(s: str) -> str:
    s = s.lower().strip()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s)
    return s

def entry_text(entry: dict, fields=('definition',)) -> str:
    """Build a single string to encode for an entry.

    - fields: tuple/list of fields to include. Supported: 'term', 'definition', 'groups', 'relationships'
    - keeps order and skips missing/empty parts.
    """
    parts = []
    for f in fields:
        if f == 'term':
            if entry.get('term'):
                parts.append(entry.get('term'))
        elif f == 'definition':
            if entry.get('definition'):
                parts.append(entry.get('definition'))
        elif f == 'groups':
            groups = entry.get('groups')
            if groups:
                parts.append('Groups: ' + ', '.join(groups))
        elif f == 'relationships':
            rels = []
            for r in entry.get('relationships', []) or []:
                if not r:
                    continue
                # prefer explicit value or target
                val = r.get('value') if 'value' in r else r.get('target') if 'target' in r else ''
                rels.append(f"{r.get('type')}={val}")
            if rels:
                parts.append('Relations: ' + '; '.join(rels))
        else:
            # fallback: include raw field if present
            v = entry.get(f)
            if v:
                parts.append(str(v))
    return ' '.join(p for p in parts if p)

class EmbeddingIndex:
    def __init__(self, model_name="sentence-transformers/all-MiniLM-L6-v2", cache_dir="./embeddings_cache", force_rebuild=False, text_fields=None, dataset='./samples/combined_ballet_dictionary_v5.json'):
        self.dataset = json.load(open(dataset, "r", encoding="utf-8"))
        self.ids = [e["normalized"] for e in self.dataset]

        # Explicit: choose which fields to compose into the text passed to the encoder.
        # Default preserves previous behavior (definition only). For richer embeddings set e.g.:
        #   text_fields=['term','definition','groups','relationships']
        if text_fields is None:
            text_fields = ['definition', 'term', 'groups', 'relationships']

        # remember chosen fields so cache can validate them
        self.text_fields = list(text_fields)

        texts = [normalize_text(entry_text(e, fields=text_fields)) for e in self.dataset]

        self.model_name = model_name
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Try to load cached embeddings if they are valid for this dataset + model
        loaded = self._load_cache_if_valid()
        if loaded is not None and not force_rebuild:
            self.X = loaded
        else:
            # Model
            self.model = SentenceTransformer(model_name)
            self.X = self.model.encode(texts, normalize_embeddings=True)
            self.X = np.array(self.X, dtype=np.float32)
            # Save cache
            self._save_cache()

        # FAISS index for cosine similarity (dot product since normalized)
        faiss_path = self.cache_dir / "faiss.index"
        # Try to load prebuilt FAISS index from cache (saves time)
        if faiss_path.exists() and self._load_faiss_if_valid(faiss_path):
            # loaded into self.index
            pass
        else:
            self.index = faiss.IndexFlatIP(self.X.shape[1])
            self.index.add(self.X)
            # attempt to persist the index; failure is non-fatal
            try:
                faiss.write_index(self.index, str(faiss_path))
            except Exception:
                pass

        # Map term → index
        self.term_to_idx = {tid: i for i, tid in enumerate(self.ids)}

    def _cache_paths(self):
        return {
            "embeddings": self.cache_dir / "embeddings.npy",
            "ids": self.cache_dir / "ids.json",
            "meta": self.cache_dir / "meta.json",
            "faiss": self.cache_dir / "faiss.index",
        }

    def _load_cache_if_valid(self):
        paths = self._cache_paths()
        if not (paths["embeddings"].exists() and paths["ids"].exists() and paths["meta"].exists()):
            return None

        try:
            with open(paths["ids"], "r", encoding="utf-8") as f:
                ids_on_disk = json.load(f)
            with open(paths["meta"], "r", encoding="utf-8") as f:
                meta = json.load(f)
        except Exception:
            return None

        # Validate that the cached ids exactly match the dataset order and model
        if ids_on_disk != self.ids:
            return None
        if meta.get("model_name") != self.model_name:
            return None
        # Validate text fields used to create the embeddings
        if meta.get("text_fields") != self.text_fields:
            return None

        try:
            X = np.load(paths["embeddings"], allow_pickle=False)
            # ensure dtype is float32
            if X.dtype != np.float32:
                X = X.astype(np.float32)
        except Exception:
            return None

        # Quick shape check
        if X.shape[0] != len(self.ids):
            return None

        return X

    def _load_faiss_if_valid(self, path: Path) -> bool:
        """Try to read a FAISS index from disk and validate its dimension matches self.X.

        Returns True and sets self.index if successful, otherwise False.
        """
        try:
            idx = faiss.read_index(str(path))
            # IndexFlat and many FAISS indexes expose 'd' for vector dim
            if getattr(idx, 'd', None) != self.X.shape[1]:
                return False
            self.index = idx
            return True
        except Exception:
            return False

    def _save_cache(self):
        paths = self._cache_paths()
        # Save embeddings
        np.save(paths["embeddings"], self.X)
        # Save ids and meta
        with open(paths["ids"], "w", encoding="utf-8") as f:
            json.dump(self.ids, f, ensure_ascii=False)
        meta = {
            "model_name": self.model_name,
            "n": len(self.ids),
            "dim": int(self.X.shape[1]) if self.X.ndim == 2 else None,
            "text_fields": self.text_fields,
        }
        with open(paths["meta"], "w", encoding="utf-8") as f:
            json.dump(meta, f)
        # Save FAISS index as well if available
        try:
            faiss_path = paths.get("faiss")
            if getattr(self, 'index', None) is not None and faiss_path is not None:
                faiss.write_index(self.index, str(faiss_path))
        except Exception:
            pass

    def get_embedding(self, term):
        term = normalize_text(term)
        idx = self.term_to_idx.get(term)
        if idx is None:
            return None
        return self.X[idx]

    def nearest(self, term, k=10):
        term = normalize_text(term)
        idx = self.term_to_idx.get(term)
        if idx is None:
            return []
        # coerce and validate k
        try:
            k = int(k)
        except Exception:
            k = 10
        if k < 1:
            k = 1

        q = self.X[idx].reshape(1, -1)
        # request one extra to account for the query itself
        k_req = min(k + 1, getattr(self.index, 'ntotal', k + 1))
        try:
            scores, idxs = self.index.search(q, k_req)
        except Exception as e:
            raise RuntimeError(f"FAISS search failed in nearest(): {e}") from e

        results = []
        for i, score in zip(idxs[0], scores[0]):
            if int(i) < 0:
                continue
            if int(i) == idx:    # skip itself
                continue
            target_term = self.ids[int(i)]
            results.append((target_term, float(score)))
        return results[:k]
    
    def _ensure_model(self):
        """Load the sentence-transformers model if not already loaded (used for query encoding)."""
        if getattr(self, 'model', None) is None:
            self.model = SentenceTransformer(self.model_name)

    def encode_query(self, text: str) -> np.ndarray:
        """Encode a free-form query (normalized) into the same embedding space.

        Returns a 1D float32 numpy array (normalized).
        """
        self._ensure_model()
        t = normalize_text(text)
        emb = self.model.encode([t], normalize_embeddings=True)[0]
        emb = np.array(emb, dtype=np.float32)
        return emb

    def search_by_text(self, text: str, k: int = 5, min_score: float = None):
        """Search the index with a free-form text description and return top-k matches.

        - text: user description
        - k: number of results
        - min_score: optional float in [-1,1] to filter low-similarity results

        Returns list of (term, score, entry_dict).
        """
        try:
            k = int(k)
        except Exception:
            k = 5
        if k < 1:
            k = 1

        q = self.encode_query(text).reshape(1, -1)

        # cap requested k to ntotal to be safe
        k_req = min(k, getattr(self.index, 'ntotal', k))
        try:
            scores, idxs = self.index.search(q, k_req)
        except Exception as e:
            raise RuntimeError(f"FAISS search failed in search_by_text(): {e}") from e

        results = []
        for i, score in zip(idxs[0], scores[0]):
            if int(i) < 0:
                continue
            if min_score is not None and float(score) < min_score:
                continue
            term = self.ids[int(i)]
            entry = self.dataset[int(i)]
            results.append((term, float(score), entry))
        return results

    def find_step_by_description(self, text: str, k: int = 1, min_score: float = 0.3):
        """Convenience: return the top step(s) matching a natural-language description.

        Returns list of (term, score, definition).
        """
        results = self.search_by_text(text, k=k, min_score=min_score)
        return [(t, s, e.get('definition')) for (t, s, e) in results]
    
def startup(text="a jump", k=3, emb_index=None):
    if emb_index is None:
        emb_index = EmbeddingIndex()   
    return emb_index.find_step_by_description(text=text, k=k)

if __name__ == "__main__":
    # Simple test/demo
    emb_index = EmbeddingIndex()
    query = "a jump"
    results = emb_index.find_step_by_description(query, k=5)
    print(f"Query: {query}")
    for term, score, definition in results:
        print(f"- {term} (score: {score:.4f}): {definition}")