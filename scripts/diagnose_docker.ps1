#!/usr/bin/env powershell
# Script de Diagnóstico do Docker Desktop

Write-Host "=" * 80
Write-Host "Docker Desktop - Diagnóstico Completo" -ForegroundColor Cyan
Write-Host "=" * 80
Write-Host ""

# Teste 1: Docker instalado?
Write-Host "[1/5] Verificando instalação do Docker..." -ForegroundColor Yellow
$dockerVersion = & { docker --version 2>&1 }
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Docker instalado: $dockerVersion" -ForegroundColor Green
} else {
    Write-Host "[ERRO] Docker nao encontrado" -ForegroundColor Red
    Write-Host "       Baixe em: https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
    exit 1
}
Write-Host ""

# Teste 2: Docker daemon rodando?
Write-Host "[2/5] Verificando se Docker daemon esta rodando..." -ForegroundColor Yellow
$psOutput = & { docker ps 2>&1 }
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Docker daemon esta rodando" -ForegroundColor Green
} else {
    Write-Host "[ERRO] Docker daemon nao esta acessível" -ForegroundColor Red
    Write-Host "       Mensagem de erro: $psOutput" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "SOLUCOES:" -ForegroundColor Cyan
    Write-Host "1. Abra 'Docker Desktop' pelo menu Iniciar do Windows" -ForegroundColor White
    Write-Host "2. Aguarde 30-60 segundos" -ForegroundColor White
    Write-Host "3. Tente novamente: docker ps" -ForegroundColor White
    Write-Host ""
    Write-Host "Se isso nao funcionar, reinicie o servico:" -ForegroundColor Cyan
    Write-Host "   Get-Service com.docker.service | Restart-Service -Force" -ForegroundColor White
    exit 1
}
Write-Host ""

# Teste 3: Docker Compose instalado?
Write-Host "[3/5] Verificando instalacao do Docker Compose..." -ForegroundColor Yellow
$composeVersion = & { docker compose version 2>&1 }
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Docker Compose instalado" -ForegroundColor Green
} else {
    Write-Host "[ERRO] Docker Compose nao encontrado" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Teste 4: docker-compose.yml existe?
Write-Host "[4/5] Verificando arquivo docker-compose.yml..." -ForegroundColor Yellow
if (Test-Path "docker-compose.yml") {
    Write-Host "[OK] docker-compose.yml encontrado" -ForegroundColor Green
} else {
    Write-Host "[ERRO] docker-compose.yml nao encontrado no diretorio atual" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Teste 5: Containers do projeto existem?
Write-Host "[5/5] Verificando containers do projeto..." -ForegroundColor Yellow
$containers = & { docker compose ps 2>&1 }
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Composicao pode ser gerenciada" -ForegroundColor Green
    Write-Host ""
    Write-Host "Status dos containers:" -ForegroundColor Cyan
    Write-Host $containers
} else {
    Write-Host "[AVISO] Containers do projeto nao encontrados (normal se primeira vez)" -ForegroundColor Yellow
}
Write-Host ""

Write-Host "=" * 80
Write-Host "Diagnóstico Concluído" -ForegroundColor Green
Write-Host "=" * 80
Write-Host ""
Write-Host "Comandos úteis:" -ForegroundColor Cyan
Write-Host "  docker compose up -d     # Iniciar containers"
Write-Host "  docker compose down      # Parar containers"
Write-Host "  docker compose logs -f   # Ver logs em tempo real"
Write-Host "  docker compose ps        # Listar containers"
Write-Host ""
