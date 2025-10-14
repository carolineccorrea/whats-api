@echo off
REM Script de conveniência para comandos Docker no Windows
REM Uso: docker.bat [up|down|build|logs]

if "%1"=="up" (
    echo 🚀 Iniciando containers...
    if not exist config\.env copy .env config\.env >nul 2>&1
    cd config && docker-compose up -d
    goto :eof
)

if "%1"=="down" (
    echo 🛑 Parando containers...
    cd config && docker-compose down
    goto :eof
)

if "%1"=="build" (
    echo 🔨 Fazendo build da imagem...
    docker build -f config/Dockerfile -t wpp-api .
    goto :eof
)

if "%1"=="logs" (
    echo 📋 Mostrando logs...
    if "%2"=="" (
        cd config && docker-compose logs -f
    ) else (
        cd config && docker-compose logs -f %2
    )
    goto :eof
)

echo Uso: %0 {up^|down^|build^|logs}
echo Exemplos:
echo   %0 up          # Iniciar containers
echo   %0 down        # Parar containers
echo   %0 build       # Build da imagem
echo   %0 logs        # Logs de todos serviços
echo   %0 logs waha   # Logs apenas do WAHA