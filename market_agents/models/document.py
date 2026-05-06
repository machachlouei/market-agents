from pydantic import BaseModel


class RawDocument(BaseModel):
    """A document as loaded from disk, before normalization."""
    id: str
    source_path: str
    doc_type: str    # "ppm", "pitch_deck", "filing", "memo", "unknown"
    raw_text: str


class NormalizedDocument(BaseModel):
    """A document after normalization (NFC, whitespace, dehyphenation), before indexing."""
    id: str
    source_path: str
    doc_type: str
    text: str


class Chunk(BaseModel):
    id: str          # "{doc_id}:chunk:{n}"
    document_id: str
    text: str
    index: int


class Document(BaseModel):
    """A document after indexing — chunks have been embedded and stored."""
    id: str
    source_path: str
    doc_type: str
    chunks: list[Chunk]
