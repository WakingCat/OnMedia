import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from app.core.logger import logger

router = APIRouter(prefix="/api/contact", tags=["Contacto"])

class ContactForm(BaseModel):
    nombre: str
    email: EmailStr
    proyecto: str

ZOHO_SMTP = "smtp.zoho.com.py"
ZOHO_PORT = 587
ZOHO_USER = "admin@onmedia.com.py"
ZOHO_PASSWORD = os.getenv("ZOHO_SMTP_PASSWORD", "j5n0qSFauF0p")
ADMIN_EMAIL = "admin@onmedia.com.py"

@router.post("/send")
def send_contact_email(form: ContactForm):
    try:
        # Crear mensaje
        msg = MIMEMultipart()
        msg['From'] = ZOHO_USER
        msg['To'] = ADMIN_EMAIL
        msg['Subject'] = f"Nuevo contacto: {form.nombre}"

        # Cuerpo del email
        body = f"""
Nuevo contacto desde OnMedia:

Nombre: {form.nombre}
Email: {form.email}
Proyecto: {form.proyecto}

---
Este email fue enviado desde el formulario de contacto de onmedia.com.py
        """

        msg.attach(MIMEText(body, 'plain'))

        # Enviar email
        with smtplib.SMTP(ZOHO_SMTP, ZOHO_PORT) as server:
            server.starttls()
            server.login(ZOHO_USER, ZOHO_PASSWORD)
            server.send_message(msg)

        logger.info(f"📧 Email enviado de {form.email} a {ADMIN_EMAIL}")
        return {"status": "success", "message": "Email enviado correctamente"}

    except Exception as e:
        logger.error(f"❌ Error enviando email: {e}")
        raise HTTPException(status_code=500, detail="Error enviando email")
