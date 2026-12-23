import math
import re
from typing import List, Tuple

from django.conf import settings
from pypdf import PdfReader

from .models import Document, DocumentChunk

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was",
    "were", "have", "has", "had", "not", "but", "what", "when", "where",
    "how", "can", "will", "your", "about", "into", "our", "you", "they",
}


def extract_text_from_pdf(file_obj) -> str:
    """Extract concatenated text from an uploaded PDF file."""
    reader = PdfReader(file_obj)
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text.strip())
    return "\n\n".join(pages)


def chunk_text(text: str, max_words: int = 120, overlap: int = 20) -> List[str]:
    """Split text into overlapping word chunks for retrieval."""
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, max_words - overlap)
    for start in range(0, len(words), step):
        piece = " ".join(words[start : start + max_words]).strip()
        if piece:
            chunks.append(piece)
        if start + max_words >= len(words):
            break
    return chunks


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 2 and t not in STOPWORDS]


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


def _get_openai_client():
    if not settings.OPENAI_API_KEY:
        return None
    from openai import OpenAI
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def index_document(document: Document) -> int:
    """Extract text (if PDF), chunk it, embed chunks if OpenAI is configured, and save."""
    text = (document.raw_text or "").strip()
    if document.source_file and not text:
        document.source_file.open("rb")
        try:
            text = extract_text_from_pdf(document.source_file)
        finally:
            document.source_file.close()
        document.raw_text = text

    pieces = chunk_text(text)
    DocumentChunk.objects.filter(document=document).delete()

    client = _get_openai_client()
    embeddings = [None] * len(pieces)
    if client and pieces:
        try:
            resp = client.embeddings.create(model=settings.OPENAI_EMBED_MODEL, input=pieces)
            embeddings = [item.embedding for item in resp.data]
        except Exception:
            embeddings = [None] * len(pieces)

    objs = [
        DocumentChunk(document=document, index=i, content=piece, embedding=embeddings[i])
        for i, piece in enumerate(pieces)
    ]
    DocumentChunk.objects.bulk_create(objs)
    document.chunk_count = len(objs)
    document.save(update_fields=["raw_text", "chunk_count"])
    return len(objs)


def retrieve_top_chunks(document: Document, question: str, top_k: int = 3) -> Tuple[List[dict], str]:
    """Return top matching chunks with scores using OpenAI embeddings or local keyword fallback."""
    chunks = list(document.chunks.all())
    if not chunks:
        return [], "demo_fallback"

    client = _get_openai_client()
    if client and all(c.embedding for c in chunks):
        try:
            q_vec = client.embeddings.create(model=settings.OPENAI_EMBED_MODEL, input=[question]).data[0].embedding
            scored = [
                {"index": c.index, "content": c.content, "score": round(_cosine_similarity(q_vec, c.embedding), 3)}
                for c in chunks
            ]
            scored.sort(key=lambda x: x["score"], reverse=True)
            return scored[:top_k], "openai_rag"
        except Exception:
            pass

    q_tokens = set(_tokenize(question))
    scored = []
    for c in chunks:
        c_tokens = _tokenize(c.content)
        overlap = sum(1 for t in c_tokens if t in q_tokens)
        score = round(min(0.96, overlap / max(1, len(q_tokens))), 2) if q_tokens else 0.0
        scored.append({"index": c.index, "content": c.content, "score": score})
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k], "demo_fallback"


def answer_question(document: Document, question: str) -> dict:
    """Generate a grounded answer with citations for the given document and question."""
    citations, mode = retrieve_top_chunks(document, question, top_k=3)
    if not citations:
        return {
            "answer": "This document has no indexed text yet. Please upload a text-based PDF or paste text first.",
            "citations": [],
            "mode": "demo_fallback",
        }

    client = _get_openai_client()
    if client:
        context = "\n\n".join([f"[Chunk {c['index'] + 1}]: {c['content']}" for c in citations])
        try:
            completion = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Answer the user's question strictly using the provided document chunks. "
                            "Cite chunk numbers like [Chunk 1]. If the answer is not present, say so clearly."
                        ),
                    },
                    {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
                ],
                temperature=0.2,
            )
            return {
                "answer": completion.choices[0].message.content.strip(),
                "citations": citations,
                "mode": "openai_rag",
            }
        except Exception:
            mode = "demo_fallback"

    best = citations[0]
    if best["score"] > 0:
        answer = f"Based on '{document.title}' [Chunk {best['index'] + 1}]: {best['content']}"
    else:
        answer = (
            f"No strong keyword match was found in '{document.title}'. "
            f"Closest passage [Chunk {best['index'] + 1}]: {best['content']}"
        )
    return {"answer": answer, "citations": citations, "mode": mode}
