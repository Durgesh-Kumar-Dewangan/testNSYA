from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./sya.db"
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    UPLOAD_DIR: str = "./uploads"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # llm generation settings (see llm_client.py). tries providers in this
    # order, first one that works wins. skips anything without an api key set.
    #   ollama  - local, free, needs ollama running on your machine
    #   mistral - cloud, free tier at console.mistral.ai
    #   groq    - cloud, free tier, fast, console.groq.com
    #   gemini  - cloud, free tier, aistudio.google.com/apikey
    LLM_PROVIDER_ORDER: str = "ollama,mistral,groq,gemini"

    MISTRAL_API_KEY: str = ""
    MISTRAL_MODEL: str = "mistral-small-latest"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.1-8b-instant"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    # pre-generate the first topic of each unit right after upload so it's
    # not waiting on a live llm call the first time someone opens it.
    # also generates the next topic in the background when one gets marked
    # complete. turn off if you want tighter control over api usage -
    # everything still generates fine on-demand either way
    PREGENERATE_UNIT_ENTRY_TOPICS: bool = True
    PREGENERATE_NEXT_ON_COMPLETE: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def llm_provider_order_list(self) -> List[str]:
        return [p.strip().lower() for p in self.LLM_PROVIDER_ORDER.split(",") if p.strip()]

    class Config:
        env_file = ".env"
        extra = "ignore"

@lru_cache()
def get_settings() -> Settings:
    return Settings()