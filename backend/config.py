from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    openai_api_key: str
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "all-MiniLM-L6-v2"

    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index: str = "medical_knowledge"
    elasticsearch_embedding_dim: int = 384

    # how many docs to pull back from ES before re-ranking
    retrieval_candidates: int = 20
    retrieval_top_k: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
