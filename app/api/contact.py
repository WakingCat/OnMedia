import os
import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from app.core.logger import logger

router = APIRouter(prefix="/api/contact", tags=["Contacto"])

class ContactForm(BaseModel):
    nombre: str
    email: EmailStr
    proyecto: str

MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY")
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN")
ADMIN_EMAIL = os.getenv("CONTACT_TO_EMAIL", "arturo.martinez@onmedia.com.py")

@router.post("/send")
def send_contact_email(form: ContactForm):
    if not MAILGUN_API_KEY or not MAILGUN_DOMAIN:
        logger.error("❌ Mailgun credentials not configured")
        raise HTTPException(status_code=500, detail="Email service not configured")

    try:
        url = f"https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages"

        auth = ("api", MAILGUN_API_KEY)

        data = {
            "from": f"Mailgun Sandbox <postmaster@{MAILGUN_DOMAIN}>",
            "to": ADMIN_EMAIL,
            "subject": f"Nuevo contacto: {form.nombre}",
            "text": f"""
Nuevo contacto desde OnMedia:

Nombre: {form.nombre}
Email: {form.email}
Proyecto: {form.proyecto}

---
Este email fue enviado desde el formulario de contacto de onmedia.com.py
            """
        }

        response = requests.post(url, auth=auth, data=data, timeout=10)

        if response.status_code == 200:
            logger.info(f"📧 Email enviado de {form.email} a {ADMIN_EMAIL} via Mailgun")
            return {"status": "success", "message": "Email enviado correctamente"}
        else:
            logger.error(f"❌ Mailgun error: {response.status_code} - {response.text}")
            raise HTTPException(status_code=500, detail="Error enviando email")

    except Exception as e:
        logger.error(f"❌ Error enviando email con Mailgun: {e}")
        raise HTTPException(status_code=500, detail="Error enviando email")



