from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Google Gemini API Key
    GOOGLE_API_KEY: str
    
    # App Settings
    PROJECT_NAME: str = "Tree Blog Agent"
    DEBUG: bool = True
    
    # Pydantic v2 Config
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()