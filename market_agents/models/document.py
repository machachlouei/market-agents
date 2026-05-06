from pydantic import BaseModel


class Chunk(BaseModel):
    id: str          # "{doc_id}:chunk:{n}"
    document_id: str
    text: str
    index: int


class Document(BaseModel):
    id: str
    source_path: str
    doc_type: str    # "ppm", "pitch_deck", "filing", "memo", "unknown"
    chunks: list[Chunk]
