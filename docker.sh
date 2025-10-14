#!/bin/bash
# Script de conveniência para comandos Docker
# Uso: ./docker.sh [up|down|build|logs]

case "$1" in
    up)
        echo "🚀 Iniciando containers..."
        if [ ! -f config/.env ]; then
            cp .env config/.env 2>/dev/null || echo "⚠️ Arquivo .env não encontrado"
        fi
        cd config && docker-compose up -d
        ;;
    down)
        echo "🛑 Parando containers..."
        cd config && docker-compose down
        ;;
    build)
        echo "🔨 Fazendo build da imagem..."
        docker build -f config/Dockerfile -t wpp-api .
        ;;
    logs)
        echo "📋 Mostrando logs..."
        cd config && docker-compose logs -f ${2:-wpp-api}
        ;;
    *)
        echo "Uso: $0 {up|down|build|logs}"
        echo "Exemplos:"
        echo "  $0 up          # Iniciar containers"
        echo "  $0 down        # Parar containers"  
        echo "  $0 build       # Build da imagem"
        echo "  $0 logs        # Logs de todos serviços"
        echo "  $0 logs waha   # Logs apenas do WAHA"
        exit 1
        ;;
esac