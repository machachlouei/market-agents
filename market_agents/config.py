from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    anthropic_api_key: str
    model: str = "claude-sonnet-4-6"
    max_tokens: int = 4096
    embedding_model: str = "all-MiniLM-L6-v2"
    chroma_path: str = "data/chroma"
    chunk_size: int = 2000  # characters (~500 tokens)
    chunk_overlap: int = 200
    top_k: int = 5
    traces_dir: str = "traces"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
