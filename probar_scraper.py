import sys
import os
from dotenv import load_dotenv

# 1. Forzar a Python a leer el archivo .env
load_dotenv()

# 2. Leer el token de Apify
APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")
print(f"Token detectado: {APIFY_TOKEN[:10]}...")

# Asegurar que Python reconozca la carpeta 'app'
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import SessionLocal
from app.models.models import Keyword
from app.scrapers.base import save_items_with_matches
from app.scrapers.social_scraper import fetch_all_social
from app.scrapers.ads_scraper import fetch_all_ads

def ejecutar_prueba_completa():
    db = SessionLocal()
    keywords = db.query(Keyword).filter(Keyword.is_active == True).all()
    
    if not keywords:
        print("❌ No hay palabras clave activas.")
        return

    print(f"✅ Radares activos detectados: {[k.term for k in keywords]}")
    collected_items = []

    # 1. Probar Redes Sociales (Instagram y X)
    print("\n📱 Conectando con Apify para Redes Sociales...")
    social_items = fetch_all_social(keywords)
    print(f"   -> Se descargaron {len(social_items)} posts de redes.")
    collected_items.extend(social_items)

    # 2. Probar Anuncios (Meta y Google)
    print("\n📢 Conectando con Apify para Anuncios...")
    ads_items = fetch_all_ads(keywords)
    print(f"   -> Se descargaron {len(ads_items)} anuncios.")
    collected_items.extend(ads_items)

    # Guardar en Base de Datos
    matches = save_items_with_matches(db, collected_items, keywords)
    print(f"\n🚀 TOTAL DE COINCIDENCIAS SOCIAL/ADS GUARDADAS: {matches}")
    
    db.close()

if __name__ == "__main__":
    ejecutar_prueba_completa()