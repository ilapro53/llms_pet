from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    project_name: str = "Bifrost"
    environment: str = "development"
    debug: bool = True

    host: str = "0.0.0.0"
    port: int = 8000

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"

    anthropic_api_key: str = ""

    local_model_url: str = "http://ollama:11434"
    local_model_name: str = "llama3.2"

    redis_url: str = "redis://redis:6379/0"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
