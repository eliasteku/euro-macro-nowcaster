"""Application configuration settings."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the Eurozone Macro Nowcaster backend."""

    model_config = SettingsConfigDict(env_prefix="NOWCASTER_", extra="ignore")

    app_name: str = "Eurozone Inflation & EUR/USD Nowcaster"
    fred_base_url: str = "https://fred.stlouisfed.org/graph/fredgraph.csv"
    ecb_base_url: str = "https://data-api.ecb.europa.eu/service/data"
    cache_dir: Path = Path(__file__).resolve().parent.parent / ".cache"
    cache_ttl_seconds: int = 21600  # 6 hours
    http_timeout_seconds: float = 20.0
    default_start_date: str = "2000-01-01"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]


settings = Settings()
