import os
import requests
from datetime import datetime, timezone
import concurrent.futures
from typing import List

# El token se lee desde tu archivo .env (ej. APIFY_TOKEN=apify_api_XXXXX)
APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")

def fetch_meta_ads(keyword: str) -> List[dict]:
    alerts = []
    if not APIFY_TOKEN:
        return alerts

    # Conecta con el Actor "Facebook Ads Scraper" de Apify
    url = f"https://api.apify.com/v2/acts/apify~facebook-ads-scraper/run-sync-get-dataset-items?token={APIFY_TOKEN}"
    payload = {
        "searchTerms": [keyword],
        "country": "PY",
        "activeStatus": "ACTIVE",
        "maxItems": 15
    }
    
    try:
        res = requests.post(url, json=payload, timeout=60)
        if res.status_code in (200, 201):
            for ad in res.json():
                page_name = ad.get("pageName", "Anunciante")
                ad_id = ad.get("id", "")
                
                alerts.append({
                    "url": ad.get("adArchiveUrl", f"https://www.facebook.com/ads/library/?id={ad_id}"),
                    "channel_type": "ADS",
                    "source_name": f"Meta Ads - {page_name}",
                    "title": f"Anuncio de {page_name}",
                    "summary": ad.get("text", "Contenido multimedia")[:500],
                    "media_url": ad.get("imageUrl") or ad.get("videoPreviewImageUrl") or "",
                    "published_at": datetime.now(timezone.utc)
                })
    except Exception as e:
        print(f"⚠️ Error en Meta Ads ({keyword}): {e}")
        
    return alerts

def fetch_google_ads(keyword: str) -> List[dict]:
    alerts = []
    if not APIFY_TOKEN:
        return alerts
        
    # Conecta con el Actor "Google Ads Transparency Scraper" de Apify
    url = f"https://api.apify.com/v2/acts/curious_coder~google-ads-transparency-scraper/run-sync-get-dataset-items?token={APIFY_TOKEN}"
    payload = {
        "searchQuery": keyword,
        "region": "PY",
        "maxItems": 15
    }
    
    try:
        res = requests.post(url, json=payload, timeout=60)
        if res.status_code in (200, 201):
            for ad in res.json():
                advertiser = ad.get("advertiserName", "Anunciante")
                
                alerts.append({
                    "url": ad.get("adUrl", "https://adstransparency.google.com/"),
                    "channel_type": "ADS",
                    "source_name": f"Google Ads - {advertiser}",
                    "title": "Anuncio de Búsqueda / Display",
                    "summary": ad.get("adBody", "Contenido multimedia")[:500],
                    "media_url": ad.get("imageUrl") or ad.get("videoUrl") or "",
                    "published_at": datetime.now(timezone.utc)
                })
    except Exception as e:
        print(f"⚠️ Error en Google Ads ({keyword}): {e}")
        
    return alerts

def fetch_all_ads(active_keywords) -> List[dict]:
    if not APIFY_TOKEN:
        return []

    collected_ads = []
    # Usamos un Set para no buscar la misma palabra dos veces si varios clientes la tienen
    unique_terms = {kw.term for kw in active_keywords}

    print(f"🔎 Buscando pautas publicitarias para {len(unique_terms)} marcas...")
    
    # Ejecuta las peticiones a Meta y Google en paralelo para no frenar el backend
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = []
        for term in unique_terms:
            futures.append(executor.submit(fetch_meta_ads, term))
            futures.append(executor.submit(fetch_google_ads, term))
            
        for future in concurrent.futures.as_completed(futures):
            collected_ads.extend(future.result())
            
    return collected_ads