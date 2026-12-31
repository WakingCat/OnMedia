import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.core.logger import logger
from app.db.database import engine, SessionLocal, get_db
from app.models.models import Base, User, MentionMatch
from app.api import auth, admin, clipping, stats, contact
from app.api.deps import get_current_admin, get_current_user
from app.scrapers.runner import is_scraper_running, run_all_scrapers


def bootstrap_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin_email = settings.ADMIN_EMAIL.lower().strip()
        existing_admin = db.query(User).filter(User.email == admin_email).first()
        if not existing_admin:
            admin_user = User(
                email=admin_email,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                company_name="OnMedia Admin",
                role="admin"
            )
            db.add(admin_user)
            db.commit()
            logger.info(f"🔐 Cuenta administrador creada: {admin_email}")
    except Exception as e:
        logger.error(f"Error creando admin: {e}", exc_info=True)
    finally:
        db.close()

async def background_scraper_loop():
    while True:
        try:
            logger.info(
                "⏰ Ejecutando ciclo automático de scrapers "
                f"(cada {settings.SCRAPER_INTERVAL_SECONDS // 60} minutos)..."
            )
            await asyncio.to_thread(run_all_scrapers)
            await asyncio.sleep(settings.SCRAPER_INTERVAL_SECONDS)
        except Exception as e:
            logger.error(f"Error en background scraper: {e}", exc_info=True)
            await asyncio.sleep(60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Iniciando OnMedia SaaS API...")
    bootstrap_database()
    task = asyncio.create_task(background_scraper_loop())
    yield
    logger.info("🛑 Deteniendo OnMedia SaaS API...")
    task.cancel()

app = FastAPI(
    title="OnMedia SaaS API",
    description="Plataforma de monitoreo inteligente de menciones de marca",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:8000", "https://onmedia.com.py", "https://www.onmedia.com.py"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(clipping.router)
app.include_router(stats.router)
app.include_router(contact.router)

os.makedirs("frontend/static/media_cache", exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

@app.get("/")
@app.get("/index.html")
def serve_index():
    return FileResponse("frontend/index.html")

@app.get("/links")
@app.get("/links.html")
def serve_links():
    return FileResponse("frontend/links.html")

@app.get("/admin.html")
def serve_admin():
    return FileResponse("frontend/admin.html")

@app.get("/media.html")
def serve_media():
    return FileResponse("frontend/media.html")

@app.patch("/api/matches/{match_id}/read")
def mark_match_as_read(match_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    match = db.query(MentionMatch).filter(MentionMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Mención no encontrada")

    match.is_read = True
    db.commit()
    logger.info(f"📌 Mención {match_id} marcada como leída por {current_user.email}")
    return {"status": "ok", "id": match_id, "is_read": True}

@app.post("/api/scrapers/run")
def force_refresh(current_user: User = Depends(get_current_admin)):
    try:
        logger.info(f"🔄 Administrador solicitó ciclo manual: {current_user.email}")
        if is_scraper_running():
            return {
                "status": "running",
                "message": "Ya hay un ciclo en curso; se están cargando las menciones",
            }
        scan_result = run_all_scrapers()
        if scan_result == "running":
            return {
                "status": "running",
                "message": "El ciclo fue iniciado por el proceso automático",
            }
        if scan_result == "error":
            raise RuntimeError("El ciclo de monitoreo terminó con errores")
        return {"status": "success", "message": "Datos actualizados correctamente"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al escanear: {e}", exc_info=True)
        return {"status": "error", "message": "Fallo en el escaneo"}


@app.get("/api/scrapers/status")
def scraper_status(current_user: User = Depends(get_current_admin)):
    return {
        "status": "running" if is_scraper_running() else "idle",
        "message": (
            "Actualizando menciones"
            if is_scraper_running()
            else "Actualización terminada"
        ),
    }


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}
