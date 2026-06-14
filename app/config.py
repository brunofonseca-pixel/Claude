"""Configurações do app — lidas de .env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Postgres
    database_url: str = "postgresql+psycopg://sipsim:sipsim@localhost:5432/sipsim"

    # Diretórios
    transmissao_dir: Path = Path("data/transmissao")
    xsd_dir: Path = Path("data/xsd")

    # Schemas
    xsd_diops: str = "Diops2026.xsd"  # arquivo dentro de xsd_dir/extraido-padrao/

    # App
    app_name: str = "SIPSIM-SBF"
    debug: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
