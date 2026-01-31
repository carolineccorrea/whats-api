.PHONY: help build up down logs restart clean test

help:
	@echo "🐳 WPP API - Docker Commands"
	@echo ""
	@echo "Desenvolvimento:"
	@echo "  make build      - Construir imagens Docker"
	@echo "  make up         - Iniciar containers"
	@echo "  make down       - Parar containers"
	@echo "  make restart    - Reiniciar containers"
	@echo "  make logs       - Ver logs em tempo real"
	@echo ""
	@echo "Debugging:"
	@echo "  make logs-api   - Ver logs do FastAPI"
	@echo "  make logs-waha  - Ver logs do WAHA"
	@echo "  make logs-redis - Ver logs do Redis"
	@echo ""
	@echo "Limpeza:"
	@echo "  make clean      - Remover containers e volumes"
	@echo "  make prune      - Limpar recursos não utilizados"
	@echo ""
	@echo "Testes:"
	@echo "  make test       - Executar testes"
	@echo "  make test-api   - Testar API"
	@echo ""
	@echo "Status:"
	@echo "  make ps         - Ver status dos containers"
	@echo "  make health     - Verificar saúde dos serviços"

build:
	@echo "🏗️  Construindo imagens Docker..."
	docker-compose build

up: build
	@echo "🚀 Iniciando containers..."
	docker-compose up -d
	@sleep 5
	@echo "✅ Containers iniciados!"
	@echo ""
	@make health

down:
	@echo "🛑 Parando containers..."
	docker-compose down

restart: down up

logs:
	docker-compose logs -f

logs-api:
	@echo "📋 Logs do FastAPI:"
	docker-compose logs wpp-api -f

logs-waha:
	@echo "📋 Logs do WAHA:"
	docker-compose logs waha -f

logs-redis:
	@echo "📋 Logs do Redis:"
	docker-compose logs redis -f

ps:
	@echo "📊 Status dos containers:"
	docker-compose ps

health:
	@echo "🏥 Verificando saúde dos serviços..."
	@echo ""
	@echo "FastAPI:"
	@curl -s http://localhost:8000/health && echo "" || echo "❌ Não respondendo"
	@echo ""
	@echo "WAHA:"
	@curl -s http://localhost:3000/api/server/status | head -c 100 && echo "... ✅" || echo "❌ Não respondendo"
	@echo ""
	@echo "Redis:"
	@docker exec wpp-api-redis redis-cli ping 2>/dev/null && echo "✅ Respondendo" || echo "❌ Não respondendo"

clean:
	@echo "🧹 Limpando containers e volumes..."
	docker-compose down -v
	@echo "✅ Limpeza concluída!"

prune:
	@echo "🧹 Limpando recursos do Docker..."
	docker system prune -f
	@echo "✅ Recursos limpos!"

test:
	@echo "🧪 Executando testes..."
	docker-compose exec wpp-api pytest -v tests/

test-api:
	@echo "🧪 Testando endpoints da API..."
	@echo ""
	@echo "1. Health Check:"
	@curl -s http://localhost:8000/health | jq . || echo "❌ Falhou"
	@echo ""
	@echo "2. Documentação Swagger:"
	@curl -s http://localhost:8000/docs > /dev/null && echo "✅ Disponível" || echo "❌ Não disponível"
	@echo ""
	@echo "3. WAHA Status:"
	@curl -s http://localhost:3000/api/server/status | jq . || echo "❌ Falhou"
	@echo ""
	@echo "4. Cache Health:"
	@curl -s http://localhost:8000/cache/health | jq . || echo "❌ Falhou"

shell-api:
	@echo "🔧 Abrindo shell no container FastAPI..."
	docker-compose exec wpp-api /bin/bash

shell-waha:
	@echo "🔧 Abrindo shell no container WAHA..."
	docker-compose exec waha /bin/sh

shell-redis:
	@echo "🔧 Abrindo CLI Redis..."
	docker-compose exec redis redis-cli

setup:
	@echo "🔧 Executando setup inicial..."
	@chmod +x setup.sh
	@./setup.sh

.DEFAULT_GOAL := help
