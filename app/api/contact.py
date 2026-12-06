import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from app.core.logger import logger

router = APIRouter(prefix="/api/contact", tags=["Contacto"])

class ContactForm(BaseModel):
    nombre: str
    email: EmailStr
    proyecto: str

SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
FROM_EMAIL = "arturo.martinez@onmedia.com.py"
TO_EMAIL = "admin@onmedia.com.py"

@router.post("/send")
def send_contact_email(form: ContactForm):
    if not SENDGRID_API_KEY:
        logger.error("❌ SENDGRID_API_KEY no configurada")
        raise HTTPException(status_code=500, detail="Servicio de email no configurado")

    try:
        message = Mail(
            from_email=FROM_EMAIL,
            to_emails=TO_EMAIL,
            subject=f"Nuevo contacto: {form.nombre}",
            plain_text_content=f"""
Nuevo contacto desde OnMedia:

Nombre: {form.nombre}
Email: {form.email}
Proyecto: {form.proyecto}

---
Este email fue enviado desde el formulario de contacto de onmedia.com.py
            """
        )

        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)

        logger.info(f"📧 Email enviado de {form.email} a {TO_EMAIL} (Status: {response.status_code})")
        return {"status": "success", "message": "Email enviado correctamente"}

    except Exception as e:
        logger.error(f"❌ Error enviando email con SendGrid: {e}")
        raise HTTPException(status_code=500, detail="Error enviando email")

