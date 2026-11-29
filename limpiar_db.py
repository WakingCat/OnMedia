from app.db.database import SessionLocal
from app.models.models import Mention, MentionMatch

def limpiar_historial():
    db = SessionLocal()
    try:
        # Borramos las relaciones y luego las menciones
        borrados_matches = db.query(MentionMatch).delete()
        borrados_menciones = db.query(Mention).delete()
        
        db.commit()
        print(f"✅ Limpieza completada: Se borraron {borrados_menciones} resultados históricos (incluyendo supermercados).")
        print("ℹ️ Tus palabras clave (Nestlé, Amandau, etc.) siguen guardadas y activas.")
    except Exception as e:
        db.rollback()
        print(f"❌ Error al limpiar la base de datos: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    limpiar_historial()