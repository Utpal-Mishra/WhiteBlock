"""Local lexical retrieval; no model, network or vector database required."""
import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlparse

def tokens(text):
    return set(re.findall(r"\w+", text.casefold()))

@dataclass(frozen=True)
class Document:
    document_id: str
    source_url: str
    retrieved_on: str
    corpus: str
    text: str

    def __post_init__(self):
        if self.corpus not in {"external", "internal"}:
            raise ValueError("Invalid corpus")
        url = urlparse(self.source_url)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("HTTPS provenance required")
        date.fromisoformat(self.retrieved_on)
        if not self.document_id.strip() or not self.text.strip():
            raise ValueError("Empty document")

def ingest(records):
    documents = [Document(**record) for record in records]
    if len({d.document_id for d in documents}) != len(documents):
        raise ValueError("Duplicate document ID")
    return documents

def retrieve(documents, query, corpus, limit=5):
    if corpus not in {"external", "internal"} or not 1 <= limit <= 20:
        raise ValueError("Invalid retrieval parameters")
    terms = tokens(query)
    matches = []
    for doc in documents:
        if doc.corpus != corpus:
            continue
        score = len(terms & tokens(doc.text))
        if score:
            matches.append((score, doc))
    matches.sort(key=lambda pair: (-pair[0], pair[1].document_id))
    return [{"document_id": d.document_id, "source_url": d.source_url,
             "retrieved_on": d.retrieved_on, "corpus": d.corpus,
             "excerpt": d.text[:1200], "score": score}
            for score, d in matches[:limit]]
