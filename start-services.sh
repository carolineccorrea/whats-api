#!/bin/bash

# ==========================================
# Script de inicialização dos serviços
# Inicia WAHA e WPP-API no mesmo container
# ==========================================

set -e

echo "🚀 Iniciando serviços..."

# Função para logging
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Função para verificar se serviço está rodando
check_service() {
    local port=$1
    local service_name=$2
    local max_attempts=30
    local attempt=1

    while [ $attempt -le $max_attempts ]; do
        if curl -f http://localhost:$port/health > /dev/null 2>&1 || \
           curl -f http://localhost:$port/api/server/status > /dev/null 2>&1; then
            log "✅ $service_name está rodando na porta $port"
            return 0
        fi
        log "⏳ Aguardando $service_name iniciar... (tentativa $attempt/$max_attempts)"
        sleep 2
        attempt=$((attempt + 1))
    done
    
    log "❌ $service_name não iniciou após $max_attempts tentativas"
    return 1
}

# Iniciar WAHA em background
log "🔧 Iniciando WAHA..."
waha > /var/log/waha.log 2>&1 &
WAHA_PID=$!
log "📝 WAHA PID: $WAHA_PID"

# Aguardar WAHA ficar pronto
sleep 5
check_service 3000 "WAHA"

# Configurar variáveis de ambiente para o proxy
export WAHA_BASE_URL="http://localhost:3000"
export BROKER_PORT=8080
export BROKER_HOST="0.0.0.0"

# Iniciar WPP-API
log "🔧 Iniciando WPP-API (Proxy)..."
cd /app
exec uvicorn src.main:app --host 0.0.0.0 --port 8080
