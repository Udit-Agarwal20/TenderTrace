from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    local: bool = False
    origin: str = "http://localhost:3000"
    database_url: str = ""
    supabase_url: str = ""
    supabase_key: str = ""
    ai_key: str = ""
    ai_base: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4.1-mini"
    embed_model: str = "text-embedding-3-small"
    live_evaluation: bool = False
    max_requests: int = 120
    max_tokens: int = 4000
    max_mb: int = 25
    max_pages: int = 100
    data: Path = ROOT / "backend/.local"


cfg = Settings()
