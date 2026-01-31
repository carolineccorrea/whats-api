#!/bin/bash

# Script para configurar e iniciar os containers Docker

set -e

echo "🐳 WPP API - Docker Setup"
echo "=========================="
echo ""

# Cores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Verificar se Docker está instalado
if ! command -v docker &> /dev/null; then
    echo -e "${YELLOW}❌ Docker não está instalado!${NC}"
    echo "Faça download em: https://www.docker.com/products/docker-desktop"
    exit 1
fi

# Verificar se Docker Compose está instalado
if ! command -v docker-compose &> /dev/null; then
    echo -e "${YELLOW}❌ Docker Compose não está instalado!${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker e Docker Compose encontrados${NC}"
echo ""

# Criar arquivo .env se não existir
if [ ! -f ".env" ]; then
    echo -e "${BLUE}📝 Criando arquivo .env...${NC}"
    cp waha.env .env
    echo -e "${GREEN}✅ Arquivo .env criado${NC}"
else
    echo -e "${YELLOW}⚠️  Arquivo .env já existe${NC}"
fi

echo ""
echo -e "${BLUE}🏗️  Construindo images Docker...${NC}"
docker-compose build

echo ""
echo -e "${BLUE}🚀 Iniciando containers...${NC}"
docker-compose up -d

echo ""
echo -e "${GREEN}✅ Containers iniciados com sucesso!${NC}"
echo ""
echo "📊 Status dos containers:"
docker-compose ps

echo ""
echo "🔗 URLs disponíveis:"
echo "  - FastAPI API: ${BLUE}http://localhost:8000${NC}"
echo "  - FastAPI Docs: ${BLUE}http://localhost:8000/docs${NC}"
echo "  - FastAPI ReDoc: ${BLUE}http://localhost:8000/redoc${NC}"
echo "  - WAHA: ${BLUE}http://localhost:3000${NC}"
echo "  - WAHA Dashboard: ${BLUE}http://localhost:3000/dashboard${NC}"
echo "  - WAHA Screenshot (QR Code): ${BLUE}http://localhost:3000/api/screenshot${NC}"
echo "  - Redis: ${BLUE}redis://localhost:6379${NC}"
echo ""
echo "🔑 Credenciais WAHA:"
echo "  - Username: admin"
echo "  - Password: ffd8da2fe9dc4a51b27679495a78055b"
echo ""
echo -e "${YELLOW}⏳ Aguardando inicialização dos serviços... (30 segundos)${NC}"
sleep 30

echo ""
echo -e "${BLUE}🏥 Verificando saúde dos serviços...${NC}"
echo ""

# Verificar FastAPI
if curl -s http://localhost:8000/health > /dev/null; then
    echo -e "${GREEN}✅ FastAPI está saudável${NC}"
else
    echo -e "${YELLOW}⚠️  FastAPI ainda está inicializando...${NC}"
fi

# Verificar WAHA
if curl -s http://localhost:3000/api/server/status > /dev/null; then
    echo -e "${GREEN}✅ WAHA está saudável${NC}"
else
    echo -e "${YELLOW}⚠️  WAHA ainda está inicializando...${NC}"
fi

# Verificar Redis
if docker exec wpp-api-redis redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Redis está saudável${NC}"
else
    echo -e "${YELLOW}⚠️  Redis ainda está inicializando...${NC}"
fi

echo ""
echo -e "${GREEN}🎉 Setup completo!${NC}"
echo ""
echo "📚 Próximos passos:"
echo "  1. Acesse http://localhost:3000/api/screenshot para obter o QR Code"
echo "  2. Escaneie o QR Code com seu WhatsApp mobile"
echo "  3. Acesse http://localhost:8000/docs para explorar a API"
echo ""
echo "🛑 Para parar os containers:"
echo "   docker-compose down"
echo ""
