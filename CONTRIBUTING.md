# Guía de Contribución - OnMedia

¡Gracias por tu interés en contribuir a OnMedia! Aquí está cómo hacerlo correctamente.

## 🎯 Estándares de Código

### Python
- Seguir PEP 8
- Usar `black` para formateo automático: `black app/`
- Lint con `flake8`: `flake8 app/`
- Type hints en funciones: `def process(data: dict) -> str:`

### Commits
```bash
# ✅ BUENO
git commit -m "feat: agregar scraper de TikTok"
git commit -m "fix: corregir bug en autenticación JWT"
git commit -m "docs: actualizar README con instrucciones"

# ❌ MALO
git commit -m "cambios varios"
git commit -m "arreglos"
```

## 🔄 Flujo de Trabajo

1. **Fork** el repositorio
2. **Crea una rama**: `git checkout -b feature/tu-feature`
3. **Escribe código** con tests
4. **Ejecuta tests**: `pytest tests/ -v`
5. **Haz commit**: `git commit -m "feat: descripción clara"`
6. **Haz push**: `git push origin feature/tu-feature`
7. **Abre PR** con descripción detallada

## 🧪 Testing

Todos los cambios requieren tests:

```python
# tests/test_tu_feature.py
def test_nueva_funcionalidad():
    result = mi_funcion("input")
    assert result == "output_esperado"
```

Ejecutar: `pytest tests/ --cov=app`

## 📝 Estándares en Funciones

```python
# ✅ CORRECTO
def calculate_metrics(alerts: list[dict]) -> dict:
    """Calcula métricas de menciones."""
    total = len(alerts)
    critical = sum(1 for a in alerts if a.get("level") == "Crítica")
    return {"total": total, "critical": critical}

# ❌ INCORRECTO
def calc(alerts):
    # función muy genérica
    pass
```

## 🔐 Seguridad

- **Nunca** commitear `.env` o credenciales
- Usar `app.core.logger` en lugar de `print()`
- Validar entrada con Pydantic
- Hashear contraseñas siempre
- SQL Injection prevention con SQLAlchemy ORM

## 📦 Dependencias

Antes de agregar una librería nueva:
1. Verificar que no hay alternativa integrada
2. Revisar popularidad y mantenimiento
3. Actualizar `requirements.txt` con versiones específicas
4. Incluir en PR comentario sobre por qué es necesaria

Ejemplo:
```
# ANTES: requirements.txt
fastapi

# DESPUÉS: requirements.txt
fastapi==0.104.1  # Versión específica
requests==2.31.0  # Agregado para scrapers
```

## 🚀 Despliegue

Los cambios mergeados a `main` se despliegan automáticamente. Asegúrate de:

✅ Tests pasando
✅ Sin breaking changes en API
✅ Documentación actualizada
✅ Migraciones de BD incluidas (si es necesario)

## ❓ Preguntas

- **Bugs**: Abre issue con reproducción clara
- **Features**: Discute en issue antes de hacer PR
- **Docs**: Cualquier mejora es bienvenida

---

¡Gracias por mantener OnMedia excelente! 🙌
