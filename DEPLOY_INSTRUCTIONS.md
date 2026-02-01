# 🚀 Guia de Deploy - WAHA + WPP-API Unificado

Este guia explica como fazer o deploy do WAHA e WPP-API em **um único container** no Google Cloud Run.

## 📋 Pré-requisitos

- Google Cloud SDK (`gcloud`) instalado
- Projeto no Google Cloud com billing ativo
- Permissões para Cloud Run e Cloud Build

## 🎯 Arquitetura

```
┌─────────────────────────────────────┐
│   Cloud Run Container               │
│                                     │
│  ┌──────────────┐  ┌─────────────┐ │
│  │   WAHA       │  │  WPP-API    │ │
│  │  (Port 3000) │←─│  (Port 8080)│ │
│  └──────────────┘  └─────────────┘ │
│                                     │
│  Gerenciado por Supervisord         │
└─────────────────────────────────────┘
           ↓ (expõe porta 8080)
    Internet / Usuários
```

## 🔧 Opção 1: Deploy via Cloud Build (Recomendado)

### Passo 1: Configurar variáveis

Edite o arquivo `cloudbuild-unified.yaml` e ajuste as substituições:

```yaml
substitutions:
  _WAHA_API_KEY: 'sua-chave-api'
  _MONGODB_URI: 'mongodb+srv://...'
  _MONGODB_DATABASE: 'wpp_database'
  _JWT_SECRET_KEY: 'sua-chave-secreta-jwt-minimo-32-caracteres'
```

### Passo 2: Executar build e deploy

```bash
# Fazer login no Google Cloud
gcloud auth login

# Configurar projeto
gcloud config set project SEU-PROJECT-ID

# Submeter build
gcloud builds submit --config=cloudbuild-unified.yaml .
```

### Passo 3: Verificar deploy

```bash
# Obter URL do serviço
gcloud run services describe wpp-api-dev --region=us-central1 --format='value(status.url)'

# Testar health check
curl $(gcloud run services describe wpp-api-dev --region=us-central1 --format='value(status.url)')/health
```

---

## 🔧 Opção 2: Deploy Manual

### Passo 1: Build local da imagem

```bash
# Build da imagem
docker build -f Dockerfile.unified -t wpp-api-unified .

# Testar localmente
docker run -p 8080:8080 -e WAHA_BASE_URL=http://localhost:3000 wpp-api-unified

# Verificar em outro terminal
curl http://localhost:8080/health
```

### Passo 2: Tag e push para Google Container Registry

```bash
# Tag da imagem
docker tag wpp-api-unified gcr.io/SEU-PROJECT-ID/wpp-api-unified:latest

# Configurar Docker auth
gcloud auth configure-docker

# Push da imagem
docker push gcr.io/SEU-PROJECT-ID/wpp-api-unified:latest
```

### Passo 3: Deploy no Cloud Run

```bash
gcloud run deploy wpp-api-dev \
  --image=gcr.io/SEU-PROJECT-ID/wpp-api-unified:latest \
  --region=us-central1 \
  --platform=managed \
  --allow-unauthenticated \
  --port=8080 \
  --memory=2Gi \
  --cpu=2 \
  --timeout=300 \
  --set-env-vars="WAHA_BASE_URL=http://localhost:3000,MONGODB_URI=sua-uri,JWT_SECRET_KEY=sua-chave"
```

---

## ✅ Verificação

### 1. Health Check

```bash
curl https://wpp-api-dev-904720679240.us-central1.run.app/health
# Esperado: {"status":"healthy"}
```

### 2. Login

```bash
curl -X POST https://wpp-api-dev-904720679240.us-central1.run.app/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"seu@email.com","password":"sua-senha"}'
```

### 3. Verificar WAHA (interno)

```bash
# Acessar logs do container
gcloud run services logs read wpp-api-dev --region=us-central1 --limit=50

# Procurar por:
# - "✅ WAHA está rodando"
# - "✅ WPP-API está rodando"
```

### 4. QR Code WhatsApp

```bash
# Obter screenshot do QR code
curl https://wpp-api-dev-904720679240.us-central1.run.app/api/default/screenshot
```

---

## 🐛 Troubleshooting

### Problema: Container não inicia

**Solução:**
```bash
# Ver logs detalhados
gcloud run services logs read wpp-api-dev --region=us-central1 --limit=100

# Verificar se supervisord está rodando
# Deve aparecer nos logs: "supervisord started"
```

### Problema: WAHA não conecta

**Solução:**
```bash
# Verificar variável WAHA_BASE_URL
gcloud run services describe wpp-api-dev --region=us-central1 \
  --format='value(spec.template.spec.containers[0].env)'

# Deve conter: WAHA_BASE_URL=http://localhost:3000
```

### Problema: Timeout ao iniciar

**Solução:**
```bash
# Aumentar timeout de inicialização
gcloud run services update wpp-api-dev \
  --region=us-central1 \
  --timeout=600
```

---

## 📊 Recursos Recomendados

- **Memória**: 2Gi (mínimo para WAHA + Proxy)
- **CPU**: 2 cores
- **Timeout**: 300s (5 minutos)
- **Min Instances**: 0 (economiza custos)
- **Max Instances**: 10

---

## 💰 Estimativa de Custos

Com as configurações recomendadas:

- **Cold start**: Gratuito (primeiros 180k vCPU-segundos/mês)
- **Tráfego baixo**: ~$5-10/mês
- **Tráfego médio**: ~$20-30/mês

---

## 📚 Recursos Adicionais

- [Documentação WAHA](https://waha.devlike.pro/)
- [Cloud Run Docs](https://cloud.google.com/run/docs)
- [Supervisord Docs](http://supervisord.org/)

---

**Última atualização**: 2026-02-01
**Status**: ✅ Pronto para produção
