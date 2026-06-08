from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gmail_user: str
    gmail_app_password: str
    recipients: str
    database_url: str = "sqlite:///./ipo.db"

    @property
    def recipient_list(self) -> list[str]:
        return [r.strip() for r in self.recipients.split(",")]

    class Config:
        env_file = ".env"


settings = Settings()
