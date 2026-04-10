"""설정 로더 테스트"""

from pathlib import Path

from src.core.config import Settings, ShopConfig


def test_settings_defaults():
    """Settings가 기본값으로 초기화되는지 확인"""
    s = Settings(
        _env_file=None,  # .env 파일 무시
    )
    assert s.anthropic_api_key == ""
    assert s.openai_api_key == ""
    assert s.app_secret_key == "change-this-to-random-string"


def test_shop_config_load(tmp_path: Path):
    """ShopConfig YAML 로드/저장 테스트"""
    yaml_content = """
shop:
  name: "테스트샵"
  address: "서울시 강남구"
  phone: "02-1234-5678"
tone:
  brand_voice: "친근한"
  formality: "존댓말"
  forbidden_words: ["최저가"]
schedule:
  naver_blog:
    frequency: "3/week"
    days: ["mon", "wed", "fri"]
    time: "10:00"
"""
    config_path = tmp_path / "test_config.yaml"
    config_path.write_text(yaml_content, encoding="utf-8")

    config = ShopConfig(config_path)

    assert config.shop["name"] == "테스트샵"
    assert config.shop["address"] == "서울시 강남구"
    assert config.tone["brand_voice"] == "친근한"
    assert config.tone["forbidden_words"] == ["최저가"]
    assert "naver_blog" in config.schedule


def test_shop_config_update(tmp_path: Path):
    """ShopConfig 업데이트 + 저장 테스트"""
    yaml_content = """
shop:
  name: "원래이름"
tone:
  brand_voice: "전문적인"
"""
    config_path = tmp_path / "test_config.yaml"
    config_path.write_text(yaml_content, encoding="utf-8")

    config = ShopConfig(config_path)
    config.update_shop({"name": "새이름", "phone": "010-0000-0000"})

    assert config.shop["name"] == "새이름"
    assert config.shop["phone"] == "010-0000-0000"

    # 파일에 저장되었는지 확인
    reloaded = ShopConfig(config_path)
    assert reloaded.shop["name"] == "새이름"
