from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = 'GapFinder AI'
    database_url: str = 'sqlite:///./gapfinder.db'
    redis_url: str = 'redis://localhost:6379/0'
    secret_key: str = 'change-me-in-production'
    gemini_api_key: str = ''
    gemini_model: str = 'gemini-3.8-flash'
    demo_student_password: str = ''
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

settings = Settings()
