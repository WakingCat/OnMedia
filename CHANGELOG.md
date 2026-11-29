# Changelog - OnMedia

Todos los cambios notables en este proyecto serán documentados en este archivo.

## [1.0.0] - 2026-11-28

### Agregado
- ✅ Plataforma SaaS completa de monitoreo de menciones de marca
- ✅ Dashboard profesional con gráficos interactivos
- ✅ Autenticación JWT con roles (admin/cliente)
- ✅ Scraper integrado con Serper API (web + social + news)
- ✅ RSS feeds para noticias locales
- ✅ YouTube Data API para videos
- ✅ Base de datos PostgreSQL con ORM SQLAlchemy
- ✅ API REST documentada con OpenAPI
- ✅ Logging centralizado con rotación de archivos
- ✅ Suite de tests unitarios
- ✅ Documentación completa (README, Contributing, API Docs)
- ✅ Docker Compose para fácil deployment
- ✅ CORS restringido para seguridad
- ✅ Health check endpoint

### Mejorado
- 🔒 Seguridad: Variables de entorno sensibles en `.env`
- 📊 Frontend: Dashboard limpio y profesional
- 🧹 Código: Type hints en todas las funciones
- 📝 Documentación: Guías detalladas para desarrollo

### Corregido
- 🐛 Manejo de errores en scrapers
- 🐛 Validación de JWT en todos los endpoints
- 🐛 Prevención de SQL injection

### Removido
- ❌ Apify API (redundante con Serper)
- ❌ Google Custom Search (redundante con Serper)
- ❌ CORS abierto a "*" (ahora restringido)
- ❌ Print statements (ahora usa logger)

## Plan Futuro (v1.1 y adelante)

- [ ] Exportación de reportes PDF
- [ ] Webhooks para integraciones
- [ ] Análisis de sentimiento con IA
- [ ] Alertas vía email/SMS
- [ ] Dashboard de comparación competitiva
- [ ] API GraphQL
- [ ] Autenticación SAML/OAuth2
- [ ] Multi-idioma (EN, PT, FR)
- [ ] Rate limiting avanzado
- [ ] Auditoría completa de acciones

---

**OnMedia © 2026**
