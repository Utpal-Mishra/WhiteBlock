"""Local attributed retrieval; no network or model required."""
import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlparse

REGIONS = frozenset({"dublin", "cork", "wicklow", "kildare", "ireland"})
STOPWORDS = {"a", "an", "the", "is", "it", "in", "on", "of", "for", "to", "can", "i", "and", "at", "how", "what"}

def tokens(text):
    return set(re.findall(r"\w+", text.casefold())) - STOPWORDS

@dataclass(frozen=True)
class Document:
    document_id: str
    source_url: str
    retrieved_on: str
    corpus: str
    text: str
    region: str | None = None
    authority: str | None = None
    effective_from: str | None = None
    context_only: bool = True

    def __post_init__(self):
        if self.corpus not in {"external", "internal"}:
            raise ValueError("Invalid corpus")
        url = urlparse(self.source_url)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("HTTPS provenance required")
        date.fromisoformat(self.retrieved_on)
        if self.effective_from:
            date.fromisoformat(self.effective_from)
        if self.region is not None and self.region not in REGIONS:
            raise ValueError("Unsupported geography")
        if not self.document_id.strip() or not self.text.strip() or not self.context_only:
            raise ValueError("Empty or non-context document")

def ingest(records):
    documents = [Document(**record) for record in records]
    if len({d.document_id for d in documents}) != len(documents):
        raise ValueError("Duplicate document ID")
    return documents

def retrieve(documents, query, corpus, limit=5, *, region=None, as_of=None):
    if corpus not in {"external", "internal"} or not 1 <= limit <= 20 or (region is not None and region not in REGIONS):
        raise ValueError("Invalid retrieval parameters")
    today = as_of or date.today()
    terms = tokens(query)
    matches = []
    for doc in documents:
        if doc.corpus != corpus:
            continue
        if doc.region not in {None, "ireland", region}:
            continue
        if date.fromisoformat(doc.retrieved_on) > today or (doc.effective_from and date.fromisoformat(doc.effective_from) > today):
            continue
        score = len(terms & tokens(doc.text))
        if score:
            matches.append((score, doc))
    matches.sort(key=lambda pair: (-pair[0], pair[1].document_id))
    return [{"document_id": d.document_id, "source_url": d.source_url,
             "retrieved_on": d.retrieved_on, "corpus": d.corpus,
             "region": d.region, "authority": d.authority, "effective_from": d.effective_from,
             "context_only": True, "excerpt": d.text[:1200], "score": score}
            for score, d in matches[:limit]]
