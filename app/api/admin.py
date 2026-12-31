from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.models import User, Keyword
from app.schemas.schemas import UserCreate, KeywordCreate, KeywordUpdate
from app.core.security import hash_password
from app.core.keyword_limits import validate_keyword_assignment
from app.core.config import settings
from app.api.deps import get_current_admin

router = APIRouter(prefix="/api/admin", tags=["Administración"], dependencies=[Depends(get_current_admin)])


@router.get("/integrations")
def integration_status():
    return {
        "serper": {
            "configured": bool(settings.SERPER_API_KEY),
            "used_by": ["web", "social", "official_media", "press_discovery"],
        },
        "youtube": {
            "configured": bool(settings.YOUTUBE_API_KEY),
            "used_by": ["tv"],
        },
        "whatsapp": {
            "configured": bool(
                settings.WHATSAPP_PHONE_NUMBER_ID
                and settings.WHATSAPP_ACCESS_TOKEN
            ),
            "used_by": ["alerts"],
        },
        "zoho": {
            "configured": bool(
                settings.ZOHO_SMTP_USERNAME
                and settings.ZOHO_SMTP_PASSWORD
                and settings.ZOHO_ALERT_FROM
            ),
            "used_by": ["alerts"],
        },
    }


@router.post("/users")
def create_client(user_in: UserCreate, db: Session = Depends(get_db)):
    email_clean = user_in.email.lower().strip()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    new_user = User(
        email=email_clean,
        password_hash=hash_password(user_in.password),
        company_name=user_in.company_name,
        role="client"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"status": "success", "user_id": new_user.id}

@router.get("/users")
def list_clients(db: Session = Depends(get_db)):
    clients = db.query(User).filter(User.role == "client").order_by(User.id.desc()).all()
    result = []
    for c in clients:
        result.append({
            "id": c.id,
            "email": c.email,
            "company_name": c.company_name or "",
            "is_active": c.is_active,
            "active_keyword_count": sum(1 for k in c.keywords if k.is_active),
            "keyword_limit": settings.MAX_KEYWORDS_PER_USER,
            "keywords": [
                {
                    "id": k.id,
                    "term": k.term,
                    "level": k.level,
                    "category": k.category,
                    "is_active": k.is_active
                }
                for k in c.keywords
            ]
        })
    return result

@router.post("/keywords")
def create_keyword(kw_in: KeywordCreate, db: Session = Depends(get_db)):
    client = db.query(User).filter(User.id == kw_in.user_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    term = validate_keyword_assignment(db, kw_in.user_id, kw_in.term)

    new_kw = Keyword(
        user_id=kw_in.user_id,
        term=term,
        level=kw_in.level,
        category=kw_in.category
    )
    db.add(new_kw)
    db.commit()
    return {"status": "success"}

@router.put("/keywords/{keyword_id}")
def update_keyword(keyword_id: int, kw_in: KeywordUpdate, db: Session = Depends(get_db)):
    kw = db.query(Keyword).filter(Keyword.id == keyword_id).first()
    if not kw:
        raise HTTPException(status_code=404, detail="Palabra clave no encontrada")

    kw.term = validate_keyword_assignment(
        db,
        kw.user_id,
        kw_in.term,
        keyword_id=kw.id,
        activating=kw_in.is_active,
    )
    kw.level = kw_in.level
    kw.category = kw_in.category
    kw.is_active = kw_in.is_active
    db.commit()
    return {"status": "success"}

@router.delete("/keywords/{keyword_id}")
def delete_keyword(keyword_id: int, db: Session = Depends(get_db)):
    kw = db.query(Keyword).filter(Keyword.id == keyword_id).first()
    if not kw:
        raise HTTPException(status_code=404, detail="Palabra clave no encontrada")

    db.delete(kw)
    db.commit()
    return {"status": "success"}

@router.put("/users/{user_id}/password")
def change_user_password(user_id: int, password_data: dict, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if "new_password" not in password_data or not password_data["new_password"]:
        raise HTTPException(status_code=400, detail="Contraseña requerida")

    user.password_hash = hash_password(password_data["new_password"])
    db.commit()
    return {"status": "success", "message": "Contraseña actualizada"}