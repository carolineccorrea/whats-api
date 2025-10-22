install:
	venv\Scripts\python.exe -m pip install -e .

run:
	venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

format:
	venv\Scripts\python.exe -m pip install black isort
	venv\Scripts\python.exe -m black src
	venv\Scripts\python.exe -m isort src

# Docker commands
docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-build:
	docker build -f config/Dockerfile -t wpp-api .

docker-rebuild:
	docker compose down
	docker build -f config/Dockerfile -t wpp-api . --no-cache
	docker compose up -d

docker-logs:
	docker compose logs wpp-api --tail=50

# Script commands
check-waha:
	venv\Scripts\python.exe scripts/check_waha_status.py

start-waha:
	venv\Scripts\python.exe scripts/auto_start_waha.py

configure-webhook:
	venv\Scripts\python.exe scripts/configure_waha_webhook.py

# Development tools  
# Code review and quality analysis
review-code:
	venv\Scripts\python.exe tools/code_reviewer.py

analyze-quality:
	venv\Scripts\python.exe tools/quality_analyzer.py

# Test commands
test-auth:
	venv\Scripts\python.exe -m pytest tests/test_user_auth_system.py -v

test-websocket:
	venv\Scripts\python.exe -m pytest tests/test_websocket_connection.py -v

test-websocket-realtime:
	venv\Scripts\python.exe tests/test_websocket_realtime.py

test-webhook-integration:
	venv\Scripts\python.exe tests/test_webhook_websocket_integration.py

test-all:
	venv\Scripts\python.exe -m pytest tests/ -v

full-check: review-code analyze-quality test-auth test-websocket
	@echo "🎉 Verificação completa finalizada!"
