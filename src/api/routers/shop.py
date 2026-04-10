import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from src.core.config import shop_config, PROJECT_ROOT
from src.core.database import get_db
from src.models.shop import ShopInfo

router = APIRouter(prefix="/api/shop", tags=["shop"])

PHOTO_DIR = PROJECT_ROOT / "storage" / "media" / "photos"
PHOTO_DIR.mkdir(parents=True, exist_ok=True)


def _sync_to_db(db: Session):
    """YAML 설정을 DB에 동기화"""
    shop_row = db.query(ShopInfo).first()
    shop = shop_config.shop
    tone = shop_config.tone
    if shop_row:
        shop_row.name = shop.get("name", "")
        shop_row.address = shop.get("address", "")
        shop_row.phone = shop.get("phone", "")
        shop_row.description = shop.get("description", "")
        shop_row.services = shop.get("services")
        shop_row.tone_config = tone
    else:
        shop_row = ShopInfo(
            name=shop.get("name", ""),
            address=shop.get("address", ""),
            phone=shop.get("phone", ""),
            description=shop.get("description", ""),
            services=shop.get("services"),
            tone_config=tone,
        )
        db.add(shop_row)
    db.commit()


@router.get("", summary="샵 정보 조회", description="샵 기본 정보, 톤앤매너, 스케줄 설정을 반환합니다.")
def get_shop_info():
    return {
        "shop": shop_config.shop,
        "tone": shop_config.tone,
        "schedule": shop_config.schedule,
    }


@router.put("", summary="샵 정보 수정", description="이름, 주소, 전화번호, 소개 등을 수정합니다. YAML과 DB에 동시 반영.")
def update_shop_info(data: dict, db: Session = Depends(get_db)):
    shop_config.update_shop(data)
    _sync_to_db(db)
    return {"status": "ok", "shop": shop_config.shop}


@router.put("/tone", summary="톤앤매너 수정", description="브랜드 보이스, 말투, 타겟 독자, 금칙어 등을 수정합니다.")
def update_tone(data: dict, db: Session = Depends(get_db)):
    shop_config.update_tone(data)
    _sync_to_db(db)
    return {"status": "ok", "tone": shop_config.tone}


@router.post("/services", summary="시술 메뉴 추가", description="시술명, 가격, 설명을 입력하여 메뉴를 추가합니다.")
def add_service(service: dict, db: Session = Depends(get_db)):
    shop = shop_config.shop
    services = shop.get("services") or []
    services.append(service)
    shop_config.update_shop({"services": services})
    _sync_to_db(db)
    return {"status": "ok", "services": services}


@router.post("/photos", summary="시술 사진 업로드", description="이미지 파일을 업로드합니다. storage/media/photos/에 저장됩니다.")
async def upload_photo(file: UploadFile):
    dest = PHOTO_DIR / file.filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # YAML에 경로 추가
    shop = shop_config.shop
    photos = shop.get("photos") or []
    photo_path = str(dest.relative_to(PROJECT_ROOT))
    if photo_path not in photos:
        photos.append(photo_path)
        shop_config.update_shop({"photos": photos})

    return {"status": "ok", "path": photo_path, "photos": photos}
