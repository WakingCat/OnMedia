#!/bin/bash
# Deploy.sh - Script de deployment a producción

set -e

VERSION=$1
if [ -z "$VERSION" ]; then
    echo "Uso: ./deploy.sh v1.0.0"
    exit 1
fi

echo "🚀 Desplegando OnMedia $VERSION..."

# 1. Crear tag en git
echo "📌 Creando tag git..."
git tag -a $VERSION -m "Release $VERSION"
git push origin $VERSION

# 2. Build imagen Docker
echo "🐳 Buildiendo Docker image..."
docker build -t onmedia:$VERSION .
docker tag onmedia:$VERSION onmedia:latest

# 3. Push a registry (opcional)
# docker push your-registry/onmedia:$VERSION

# 4. Ejecutar tests finales
echo "🧪 Ejecutando tests..."
python -m pytest tests/ --cov=app

# 5. Generar changelog
echo "📝 Generating CHANGELOG..."
# (Este script asumeGit + Conventional Commits)

echo "✅ Despliegue completado!"
echo "Para producción, ejecuta: docker-compose -f docker-compose.prod.yml up -d"
