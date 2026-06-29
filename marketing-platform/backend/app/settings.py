from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="/opt/marketing/marketing.env", extra="ignore")

    firebase_project_id: str = ""
    allowed_emails: str = ""  # comma-separated; empty = any authenticated user
    webhook_secret: str = "change-me"
    database_path: str = "/var/lib/marketing/marketing.db"
    n8n_base_url: str = "https://n8nmarketing.hipercube.ia.br"
    n8n_api_key: str = ""
    agent_root: str = "/opt/ai-social-agent"


settings = Settings()
