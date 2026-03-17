from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    GOOGLE_API_KEY: str
    SERPER_API_KEY: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}
