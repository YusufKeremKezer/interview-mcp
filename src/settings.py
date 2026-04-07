from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    GOOGLE_API_KEY: str
    SERPER_API_KEY: str = ""
    BATCH_SIZE: int = 10
    model_config = {"env_file": ".env", "extra": "ignore"}

settings = Settings()