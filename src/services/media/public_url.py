"""로컬 미디어 파일을 공개 URL로 변환하는 서비스

Instagram Graph API는 이미지/영상을 공개 URL로 전달해야 함.
로컬 서버의 /media 엔드포인트를 ngrok으로 터널링하여 공개 URL을 생성.
"""

import logging
from pathlib import Path

from pyngrok import ngrok, conf as ngrok_conf

from src.core.config import settings, PROJECT_ROOT

logger = logging.getLogger(__name__)

MEDIA_DIR = PROJECT_ROOT / "storage" / "media"

_tunnel = None
_public_base_url: str | None = None


def start_tunnel(port: int = 8000) -> str:
    """ngrok 터널을 시작하고 공개 URL을 반환"""
    global _tunnel, _public_base_url

    if _public_base_url:
        return _public_base_url

    ngrok_token = settings.ngrok_auth_token
    if ngrok_token:
        ngrok.set_auth_token(ngrok_token)

    _tunnel = ngrok.connect(port, "http")
    _public_base_url = _tunnel.public_url
    logger.info(f"ngrok tunnel started: {_public_base_url}")
    return _public_base_url


def stop_tunnel():
    """ngrok 터널 종료"""
    global _tunnel, _public_base_url
    if _tunnel:
        ngrok.disconnect(_tunnel.public_url)
        _tunnel = None
        _public_base_url = None
        logger.info("ngrok tunnel stopped")


def get_public_url(local_path: str) -> str | None:
    """로컬 미디어 파일 경로를 공개 URL로 변환

    Args:
        local_path: storage/media/ 기준 상대 경로 또는 절대 경로

    Returns:
        공개 URL (예: https://xxxx.ngrok-free.app/media/images/photo.jpg)
    """
    if not _public_base_url:
        logger.warning("ngrok tunnel not active, cannot generate public URL")
        return None

    path = Path(local_path)
    if path.is_absolute():
        try:
            relative = path.relative_to(MEDIA_DIR)
        except ValueError:
            logger.error(f"Path not under media dir: {local_path}")
            return None
    else:
        # storage/media/images/photo.jpg → images/photo.jpg
        relative_str = local_path.replace("storage/media/", "").replace("storage\\media\\", "")
        relative = Path(relative_str)

    url = f"{_public_base_url}/media/{relative.as_posix()}"
    return url


def get_public_base() -> str | None:
    """현재 공개 베이스 URL 반환"""
    return _public_base_url
