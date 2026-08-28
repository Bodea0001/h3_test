from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatasetConfig(BaseModel):
    latitude: float = Field(default=56, ge=-90, le=90)
    longitude: float = Field(default=38, ge=-180, le=180)
    radius: int = Field(default=7, gt=0, description="расстояние в км")
    resolution: int = Field(default=12, ge=0, le=15)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_nested_delimiter="_",
        env_nested_max_split=1,
    )

    dataset: DatasetConfig = DatasetConfig()


settings = Settings()
