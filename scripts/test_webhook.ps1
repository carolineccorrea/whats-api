#!/usr/bin/env powershell
# Script para testar o endpoint /webhook usando curl

$BASE_URL = "http://127.0.0.1:8000"
$WEBHOOK_ENDPOINT = "$BASE_URL/webhook"

Write-Host "=" * 80
Write-Host "🧪 TESTE DO ENDPOINT /webhook" -ForegroundColor Cyan
Write-Host "=" * 80
Write-Host ""

# ✅ Teste 1: Simular um evento de mensagem do WAHA
Write-Host "📨 TESTE 1: Enviando evento de mensagem..." -ForegroundColor Yellow
Write-Host "-" * 80

$message_event = @{
    event = "message"
    session = "default"
    data = @{
        id = "false_554799123456789_5521987654321@c.us"
        timestamp = [int](Get-Date -UFormat %s)
        fromMe = $false
        from = "554799123456789@s.whatsapp.net"
        fromName = "João Silva"
        body = "Olá, tudo bem?"
        type = "chat"
        hasMedia = $false
        mediaUrl = $null
        author = $null
        participants = $null
        quotedMsgId = $null
        reaction = $null
    }
} | ConvertTo-Json

Write-Host "Payload enviado:"
Write-Host $message_event
Write-Host ""

try {
    $response = Invoke-WebRequest -Uri $WEBHOOK_ENDPOINT `
        -Method POST `
        -ContentType "application/json" `
        -Body $message_event `
        -TimeoutSec 10
    Write-Host "✅ Status Code: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "✅ Resposta: $($response.Content)" -ForegroundColor Green
} catch {
    Write-Host "❌ Erro: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host ""

# ✅ Teste 2: Simular um evento de status de mensagem
Write-Host "📍 TESTE 2: Enviando evento de status de mensagem..." -ForegroundColor Yellow
Write-Host "-" * 80

$status_event = @{
    event = "message.status"
    session = "default"
    data = @{
        id = "false_554799123456789_5521987654321@c.us"
        status = "delivered"
        timestamp = [int](Get-Date -UFormat %s)
    }
} | ConvertTo-Json

Write-Host "Payload enviado:"
Write-Host $status_event
Write-Host ""

try {
    $response = Invoke-WebRequest -Uri $WEBHOOK_ENDPOINT `
        -Method POST `
        -ContentType "application/json" `
        -Body $status_event `
        -TimeoutSec 10
    Write-Host "✅ Status Code: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "✅ Resposta: $($response.Content)" -ForegroundColor Green
} catch {
    Write-Host "❌ Erro: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host ""

# ✅ Teste 3: Simular um evento de status de sessão
Write-Host "🔄 TESTE 3: Enviando evento de status de sessão..." -ForegroundColor Yellow
Write-Host "-" * 80

$session_event = @{
    event = "session.status"
    session = "default"
    data = @{
        status = "CONNECTED"
        timestamp = [int](Get-Date -UFormat %s)
    }
} | ConvertTo-Json

Write-Host "Payload enviado:"
Write-Host $session_event
Write-Host ""

try {
    $response = Invoke-WebRequest -Uri $WEBHOOK_ENDPOINT `
        -Method POST `
        -ContentType "application/json" `
        -Body $session_event `
        -TimeoutSec 10
    Write-Host "✅ Status Code: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "✅ Resposta: $($response.Content)" -ForegroundColor Green
} catch {
    Write-Host "❌ Erro: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host ""

# ✅ Teste 4: JSON inválido (erro esperado)
Write-Host "⚠️ TESTE 4: Enviando JSON inválido (erro esperado)..." -ForegroundColor Yellow
Write-Host "-" * 80

try {
    $response = Invoke-WebRequest -Uri $WEBHOOK_ENDPOINT `
        -Method POST `
        -ContentType "application/json" `
        -Body "JSON INVÁLIDO" `
        -TimeoutSec 10
    Write-Host "✅ Status Code: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "✅ Resposta: $($response.Content)" -ForegroundColor Green
} catch {
    Write-Host "⚠️ Erro esperado: $($_.Exception.Response.StatusCode.Value)" -ForegroundColor Yellow
    Write-Host "Resposta de erro: $($_.ErrorDetails.Message)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host ""

# ✅ Teste 5: Verificar health check
Write-Host "🏥 TESTE 5: Health check do servidor..." -ForegroundColor Yellow
Write-Host "-" * 80

try {
    $response = Invoke-WebRequest -Uri "$BASE_URL/docs" -TimeoutSec 10
    Write-Host "✅ Status Code: $($response.StatusCode)" -ForegroundColor Green
    Write-Host "✅ Swagger docs disponível em: $BASE_URL/docs" -ForegroundColor Green
} catch {
    Write-Host "❌ Erro: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "=" * 80
Write-Host "✅ TESTES COMPLETADOS" -ForegroundColor Cyan
Write-Host "=" * 80
