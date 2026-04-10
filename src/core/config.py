from pathlib import Path

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(CONFIG_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # AI API Keys
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    gemini_api_key: str = ""
    kling_access_key: str = ""
    kling_secret_key: str = ""

    # Naver
    naver_client_id: str = ""
    naver_client_secret: str = ""
    naver_blog_access_token: str = ""

    # Instagram
    instagram_access_token: str = ""
    instagram_business_account_id: str = ""

    # YouTube
    youtube_api_key: str = ""
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_refresh_token: str = ""

    # KakaoTalk
    kakao_rest_api_key: str = ""
    kakao_access_token: str = ""

    # ngrok (Instagram 이미지 공개 URL용)
    ngrok_auth_token: str = ""

    # App
    app_secret_key: str = "change-this-to-random-string"
    dashboard_password: str = "change-this"


class ShopConfig:
    """YAML 기반 샵 설정 로더"""

    def __init__(self, config_path: Path | None = None):
        self.config_path = config_path or CONFIG_DIR / "shop_config.yaml"
        self._data: dict = {}
        self.load()

    def load(self):
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._data = yaml.safe_load(f) or {}

    def save(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(self._data, f, allow_unicode=True, default_flow_style=False)

    @property
    def shop(self) -> dict:
        return self._data.get("shop", {})

    @property
    def tone(self) -> dict:
        return self._data.get("tone", {})

    @property
    def schedule(self) -> dict:
        return self._data.get("schedule", {})

    def update_shop(self, data: dict):
        self._data["shop"] = {**self.shop, **data}
        self.save()

    def update_tone(self, data: dict):
        self._data["tone"] = {**self.tone, **data}
        self.save()

    def update_schedule(self, platform: str, data: dict):
        if "schedule" not in self._data:
            self._data["schedule"] = {}
        self._data["schedule"][platform] = {
            **self._data["schedule"].get(platform, {}),
            **data,
        }
        self.save()


# 싱글톤 인스턴스
settings = Settings()
shop_config = ShopConfig()
