# embeds text + stores it in a faiss index (one index per subject) so we can do
# real RAG - find the most relevant bits of the uploaded syllabus for a given
# topic instead of just chopping the first N chars off the raw text.
#
# using all-MiniLM-L6-v2, it's small (~80mb) and runs fine on cpu. tried bge-m3
# first but it's way bigger and slower, not worth it for "install and it just works"
#
# chunks get tagged with topic_id but retrieval right now just ranks by
# similarity to the query, doesn't filter by topic - stuff from other topics
# just naturally scores lower and drops out of top-k
import os
import pickle
from typing import List, Dict, Any, Optional
import numpy as np

# not importing faiss / sentence_transformers up top on purpose - they're both
# pretty big optional deps, if only one is installed (or neither) this file
# should still import fine. same pattern as ocr.py / image_lookup.py
# or missing install here degrades gracefully instead of crashing anything
# that merely imports this file.

_model = None  # lazily-loaded SentenceTransformer instance
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBED_DIM = 384  # all-MiniLM-L6-v2 output dimension

def get_embedding_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return _model

def embed_texts(texts: List[str]) -> np.ndarray:
    model = get_embedding_model()
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return embeddings.astype("float32")

class SubjectFAISSIndex:
    """One FAISS index + metadata store per subject_id."""

    def __init__(self, subject_id: str, base_dir: str = "./faiss_indexes"):
        import faiss  # lazy import — see module docstring

        self.subject_id = subject_id
        self.dir = os.path.join(base_dir, subject_id)
        os.makedirs(self.dir, exist_ok=True)
        self.index_path = os.path.join(self.dir, "index.faiss")
        self.meta_path = os.path.join(self.dir, "metadata.pkl")
        self.dimension = EMBED_DIM

        self.index = None
        self.metadata: List[Dict[str, Any]] = []  # parallel to vectors

        self._load()

    def _load(self):
        import faiss

        if os.path.exists(self.index_path) and os.path.exists(self.meta_path):
            self.index = faiss.read_index(self.index_path)
            with open(self.meta_path, "rb") as f:
                self.metadata = pickle.load(f)
        else:
            # Inner product = cosine when vectors are normalized
            self.index = faiss.IndexFlatIP(self.dimension)
            self.metadata = []

    def save(self):
        import faiss

        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "wb") as f:
            pickle.dump(self.metadata, f)

    def add_chunks(self, chunks: List[Dict[str, Any]]):
        """
        chunks = [
          {"text": "...", "topic_id": "CS101-U1-T1", "source": "optional"},
          ...
        ]
        """
        if not chunks:
            return

        texts = [c["text"] for c in chunks]
        embeddings = embed_texts(texts)

        self.index.add(embeddings)
        for c in chunks:
            self.metadata.append({
                "text": c["text"],
                "topic_id": c["topic_id"],
                "source": c.get("source", ""),
                "subject_id": self.subject_id,
            })
        self.save()

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        if self.index.ntotal == 0:
            return []

        q_emb = embed_texts([query])
        scores, indices = self.index.search(q_emb, min(top_k, self.index.ntotal))

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            meta = self.metadata[idx].copy()
            meta["score"] = float(score)
            results.append(meta)
        return results

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
    # splits on blank lines first since syllabus text is naturally paragraph-shaped,
    # then glues short paragraphs together up to chunk_size. only falls back to
    # dumb character splitting if one single paragraph is longer than chunk_size
    # by itself. point is to not cut a chunk mid-topic - a chunk mixing two
    # different topics scores worse for both when we search against it later
    if not text:
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = [text.strip()] if text.strip() else []

    chunks: List[str] = []
    current = ""

    def flush_current():
        if current.strip():
            chunks.append(current.strip())

    for para in paragraphs:
        if len(para) > chunk_size:
            # single paragraph too big on its own, flush what we have and just
            # chop this one up by character count
            flush_current()
            current = ""
            start = 0
            while start < len(para):
                end = start + chunk_size
                piece = para[start:end].strip()
                if piece:
                    chunks.append(piece)
                start = end - overlap
                if start < 0:
                    start = 0
                if end >= len(para):
                    break
            continue

        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            flush_current()
            current = para

    flush_current()
    return [c for c in chunks if len(c) > 20]

def ingest_document_for_topic(
    subject_id: str,
    topic_id: str,
    document_text: str,
    source: str = "manual",
    base_dir: str = "./faiss_indexes",
) -> int:
    # doc -> chunks -> embed -> stick in faiss, tagged with topic_id
    # returns how many chunks got added
    chunks_text = chunk_text(document_text)
    chunks = [
        {"text": t, "topic_id": topic_id, "source": source}
        for t in chunks_text
    ]
    index = SubjectFAISSIndex(subject_id, base_dir=base_dir)
    index.add_chunks(chunks)
    return len(chunks)


def retrieve_context_for_topic(
    subject_id: str,
    query: str,
    top_k: int = 4,
    base_dir: str = "./faiss_indexes",
) -> List[str]:
    # actual rag retrieval - embed the query (usually topic title + unit name)
    # and grab the top_k closest chunks from that subject's syllabus text.
    # empty list if there's no index yet / nothing ingested, caller should
    # just treat that as "no retrieval, use the fallback" not an error
    index = SubjectFAISSIndex(subject_id, base_dir=base_dir)
    results = index.search(query, top_k=top_k)
    return [r["text"] for r in results]

def retrieve_context_with_meta(
    subject_id: str,
    query: str,
    top_k: int = 4,
    base_dir: str = "./faiss_indexes",
) -> List[Dict[str, Any]]:
    # same as retrieve_context_for_topic but keeps the full metadata (source,
    # score, which topic it was tagged under) instead of just the text.
    # this is what feeds the explainability panel - so someone can actually
    # see which chunk of which document a lesson pulled from
    index = SubjectFAISSIndex(subject_id, base_dir=base_dir)
    return index.search(query, top_k=top_k)