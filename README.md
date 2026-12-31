# OnMedia SaaS - Plataforma de Monitoreo y Clipping de Medios

## 🎯 ¿Qué es OnMedia?

**OnMedia** es una plataforma SaaS empresarial para **monitoreo inteligente de menciones de marca** en tiempo real a través de múltiples canales:

- 📰 **Prensa Digital** - Noticias y medios locales e internacionales
- 📱 **Redes Sociales** - Instagram, TikTok, X/Twitter, Facebook
- 🌐 **Internet Global** - Búsqueda web y blogs
- 📺 **Multimedia** - YouTube, videos y contenido multimedia

## ✨ Características Principales

✅ **Monitoreo 24/7** - Escaneo automático cada 6 horas
✅ **Alertas en Tiempo Real** - Notificaciones inmediatas de menciones críticas
✅ **Dashboard Profesional** - Análisis visual con gráficos interactivos
✅ **Multi-usuario** - Gestión de roles (admin/cliente)
✅ **Exportación de Datos** - CSV, reportes PDF (próximamente)
✅ **API REST** - Integración con sistemas externos
✅ **Seguridad Empresarial** - Autenticación JWT, HTTPS, encriptación

---

## 🚀 Inicio Rápido

### Requisitos Previos

- **Python 3.9+**
- **PostgreSQL 12+**
- **pip** (gestor de paquetes Python)
- **Git**

### 1. Clonar el Repositorio

```bash
git clone https://github.com/tuusuario/onmedia.git
cd onmedia
```

### 2. Crear Entorno Virtual

```bash
python -m venv venv

# En Windows
venv\Scripts\activate

# En Linux/Mac
source venv/bin/activate
```

### 3. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar Variables de Entorno

Copia el archivo de ejemplo y configura tus credenciales:

```bash
cp .env.example .env
```

Edita `.env` con tus datos:

```env
DATABASE_URL=postgresql+psycopg://usuario:contraseña@localhost:5432/onmedia_db
SECRET_KEY=tu_clave_secreta_aqui
ADMIN_EMAIL=admin@tuempresa.com
ADMIN_PASSWORD=contraseña_segura
SERPER_API_KEY=tu_clave_serper_aqui
YOUTUBE_API_KEY=tu_clave_youtube_aqui
```

### 5. Crear Base de Datos

```bash
# Con PostgreSQL corriendo localmente
createdb onmedia_db -U postgres

# O usando Docker
docker-compose up -d
```

### 6. Ejecutar la Aplicación

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

🎉 ¡Accede a http://localhost:8000 en tu navegador!

---

## 📚 Documentación de API

### Autenticación

Todos los endpoints (excepto `/api/auth/login`) requieren token JWT:

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@onmedia.com.py", "password": "AdminOnMedia2026"}'
```

Respuesta:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "email": "admin@onmedia.com.py",
  "role": "admin"
}
```

### Endpoints Principales

#### 1. **Feed de Menciones** (Cliente)
```
GET /api/clipping/feed
Authorization: Bearer {token}
```

**Respuesta:**
```json
{
  "alerts": [
    {
      "id": 1,
      "headline": "Empresa lanza nuevo producto",
      "source": "ABC Color",
      "channel_type": "PRENSA",
      "link": "https://abc.com.py/...",
      "time": "10/11/2026 14:30",
      "level": "Alta",
      "keyword": "EMPRESA",
      "is_read": false
    }
  ],
  "keywords": [...]
}
```

#### 2. **Listar Clientes** (Solo Admin)
```
GET /api/admin/users
Authorization: Bearer {token}
```

#### 3. **Crear Cliente** (Solo Admin)
```
POST /api/admin/users
Authorization: Bearer {token}
Content-Type: application/json

{
  "email": "cliente@empresa.com.py",
  "password": "ContraseñaSegura123",
  "company_name": "Mi Empresa S.A."
}
```

#### 4. **Crear Palabra Clave** (Solo Admin)
```
POST /api/admin/keywords
Authorization: Bearer {token}
Content-Type: application/json

{
  "user_id": 2,
  "term": "EMPRESA",
  "level": "Alta",
  "category": "Marca"
}
```

#### 5. **Marcar Mención como Leída**
```
PATCH /api/matches/{match_id}/read
Authorization: Bearer {token}
```

---

## 🔧 Configuración Avanzada

### Variables de Entorno Disponibles

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `DATABASE_URL` | Conexión PostgreSQL | `postgresql://user:pass@localhost/db` |
| `SECRET_KEY` | Clave para firmar JWT | `random_32_char_string` |
| `SERPER_API_KEY` | API de búsqueda web | `tu_clave_aqui` |
| `YOUTUBE_API_KEY` | API de YouTube | `tu_clave_aqui` |
| `LOG_LEVEL` | Nivel de logging | `INFO`, `DEBUG`, `WARNING` |
| `DEBUG` | Modo debug | `true` o `false` |

### Docker Compose

Para ejecutar con Docker:

```bash
docker-compose up -d
```

Esto inicia:
- **FastAPI** en puerto 8000
- **PostgreSQL** en puerto 5432

---

## 🧪 Testing

Ejecutar tests unitarios:

```bash
pytest tests/ -v
```

Con cobertura:

```bash
pytest tests/ --cov=app --cov-report=html
```

---

## 📊 Estructura del Proyecto

```
onmedia/
├── app/
│   ├── api/              # Endpoints FastAPI
│   │   ├── auth.py       # Autenticación
│   │   ├── admin.py      # Administración
│   │   ├── clipping.py   # Feed de menciones
│   │   └── deps.py       # Dependencias compartidas
│   ├── core/             # Configuración
│   │   ├── config.py     # Variables de entorno
│   │   └── security.py   # Hash y JWT
│   ├── db/               # Base de datos
│   │   └── database.py   # Conexión SQLAlchemy
│   ├── models/           # Modelos ORM
│   │   └── models.py     # User, Keyword, Mention, etc.
│   ├── schemas/          # Validación Pydantic
│   │   └── schemas.py    # Request/Response schemas
│   ├── scrapers/         # Motores de rasguño
│   │   ├── web_scraper.py        # Internet global (Serper)
│   │   ├── news_scraper.py       # Prensa (RSS)
│   │   ├── social_scraper.py     # Redes sociales (Serper)
│   │   ├── youtube_scraper.py    # YouTube
│   │   └── runner.py             # Orquestador
│   └── main.py           # Aplicación principal
├── frontend/             # Interfaz web
│   ├── index.html        # Página de inicio
│   ├── media.html        # Dashboard de menciones
│   ├── admin.html        # Panel de administración
│   └── static/           # CSS, JS, imágenes
├── tests/                # Suite de tests
├── requirements.txt      # Dependencias Python
├── .env.example          # Variables de entorno (plantilla)
├── docker-compose.yml    # Configuración Docker
└── README.md             # Este archivo
```

---

## 🔐 Seguridad

### Prácticas Implementadas

✅ **Contraseñas hasheadas** con bcrypt
✅ **JWT tokens** con expiración (24 horas)
✅ **CORS restringido** solo a dominios autorizados
✅ **SQL Injection prevention** con SQLAlchemy ORM
✅ **Rate limiting** (próximamente)
✅ **Auditoría de acciones** (próximamente)

### Crear Clave SECRET_KEY Segura

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## 🚨 Troubleshooting

### Error: `ModuleNotFoundError: No module named 'app'`

**Solución:** Ejecuta desde el directorio raíz del proyecto

```bash
cd /ruta/a/onmedia
python -m uvicorn app.main:app --reload
```

### Error: `psycopg2.OperationalError: could not connect to server`

**Solución:** Verifica que PostgreSQL esté corriendo:

```bash
# En Windows
net start postgresql-x64-15

# En Linux
sudo systemctl start postgresql

# Con Docker
docker-compose up -d
```

### Las menciones no se actualizan

**Solución:** Verifica las claves de API:

```bash
# Revisa logs
grep "SERPER_API_KEY" app/main.py

# Prueba la API manualmente
curl -X POST https://google.serper.dev/search \
  -H "X-API-KEY: tu_clave_aqui" \
  -d '{"q": "test"}'
```

---

## 📈 Roadmap (Próximas Versiones)

- [ ] Exportación de reportes PDF
- [ ] Webhooks para integraciones
- [ ] Análisis de sentimiento con IA
- [ ] Alertas vía email/SMS
- [ ] Dashboard de comparación competitiva
- [ ] API GraphQL
- [ ] Autenticación SAML/OAuth2
- [ ] Multi-idioma (EN, PT, FR)

---

## 💰 Precios de APIs Recomendadas

| Servicio | Uso | Costo |
|----------|-----|-------|
| **Serper** | 100 búsquedas | $5 USD |
| **YouTube Data API** | 100 queries/día | GRATIS |
| **Google Trends Embed** | Ilimitado | GRATIS |
| **PostgreSQL Cloud** | 20GB almacenamiento | $15 USD/mes |

---

## 🤝 Contribuir

¿Encontraste un bug o tienes una sugerencia?

1. Fork el repositorio
2. Crea una rama: `git checkout -b feature/tu-feature`
3. Commit cambios: `git commit -m "Add feature"`
4. Push: `git push origin feature/tu-feature`
5. Abre un Pull Request

---

## 📄 Licencia

Este proyecto está bajo licencia **MIT**. Ver archivo `LICENSE` para más detalles.

---

## 📞 Soporte

- **Email:** support@onmedia.agency
- **GitHub Issues:** [Reportar bug](https://github.com/tuusuario/onmedia/issues)
- **Docs:** [Documentación completa](https://docs.onmedia.agency)

---

**OnMedia © 2026 - Transformando datos en decisiones.**
