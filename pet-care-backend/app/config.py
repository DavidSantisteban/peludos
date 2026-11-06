from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Base de datos
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    DATABASE_URL: str

    # JWT
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    # CORS: origenes del frontend autorizados a llamar a la API,
    # separados por comas (p. ej. el dev-server de Angular en el puerto 4200).
    BACKEND_CORS_ORIGINS: str = "http://localhost:4200,http://127.0.0.1:4200"

    @property
    def cors_origins(self) -> list[str]:
        """Orígenes permitidos como lista limpia (sin espacios ni vacíos)."""
        return [
            origen.strip()
            for origen in self.BACKEND_CORS_ORIGINS.split(",")
            if origen.strip()
        ]

    class Config:
        env_file = ".env"


settings = Settings()