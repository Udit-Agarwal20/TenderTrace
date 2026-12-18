from pathlib import Path

from pydantic import PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    local: bool = False
    origin: str = "http://localhost:3000"

    @property
    def origins(self) -> list[str]:
        return [
            item.strip().rstrip("/")
            for item in self.origin.split(",")
            if item.strip() and item.strip() != "*"
        ]

    database_url: str = ""
    supabase_url: str = ""
    supabase_key: str = ""
    gemini_api_key: SecretStr = SecretStr("")
    gemini_free_tier_confirmed: bool = False
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_dimensions: int = 768
    # Local ceilings only. Lower them to match the dedicated project's limits.
    gemini_rpm: PositiveInt = 5
    gemini_tpm: PositiveInt = 30000
    gemini_rpd: PositiveInt = 20
    gemini_embedding_rpm: PositiveInt = 10
    gemini_embedding_tpm: PositiveInt = 30000
    gemini_embedding_rpd: PositiveInt = 50
    ai_daily_attempts: int = 80
    ai_daily_tokens: int = 400000
    ai_service_daily_tokens: int = 2000000
    ai_enabled: bool = False
    live_demo: bool = False
    demo_daily_limit: PositiveInt = 1
    live_evaluation: bool = False
    max_requests: int = 120
    max_tokens: int = 4000
    max_mb: int = 25
    max_pages: int = 100
    data: Path = ROOT / "backend/.local"


cfg = Settings()
