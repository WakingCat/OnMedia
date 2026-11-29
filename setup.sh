#!/bin/bash
# Setup.sh - Script de inicialización rápida para OnMedia

set -e

echo "🚀 Iniciando OnMedia Setup..."

# 1. Crear entorno virtual
echo "📦 Creando entorno virtual..."
python -m venv venv
source venv/bin/activate 2>/dev/null || . venv/Scripts/activate 2>/dev/null

# 2. Instalar dependencias
echo "📚 Instalando dependencias..."
pip install -U pip setuptools wheel
pip install -r requirements.txt

# 3. Crear archivo .env desde .env.example
if [ ! -f .env ]; then
    echo "⚙️ Creando archivo .env..."
    cp .env.example .env
    echo "⚠️  IMPORTANTE: Edita .env con tus credenciales ANTES de ejecutar"
fi

# 4. Crear directorio de logs
mkdir -p logs

# 5. Mostrar instrucciones
echo ""
echo "✅ Setup completado!"
echo ""
echo "📝 Próximos pasos:"
echo "1. Edita .env con tus credenciales"
echo "2. Inicia PostgreSQL (docker-compose up -d)"
echo "3. Ejecuta: uvicorn app.main:app --reload"
echo "4. Accede a: http://localhost:8000"
echo ""
