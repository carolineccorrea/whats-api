================================================================================
        CONFIGURAÇÃO UPSTASH - CHECKLIST DE IMPLEMENTAÇÃO
================================================================================
Data: 7 de fevereiro de 2026
Status: Em Processo

================================================================================
                    ✅ ALTERAÇÕES JÁ REALIZADAS
================================================================================

1️⃣  TERRAFORM - DEV
    ✅ terraform/environments/dev/variables.tf
       - Adicionadas: upstash_redis_rest_url, upstash_redis_rest_token
    
    ✅ terraform/environments/dev/api.tf
       - Adicionadas variáveis ao bloco env_vars
    
    ✅ terraform/environments/dev/terraform.tfvars.example
       - Criado com valores de exemplo

2️⃣  TERRAFORM - PROD
    ✅ terraform/environments/prod/variables.tf
       - Adicionadas: upstash_redis_rest_url, upstash_redis_rest_token
    
    ✅ terraform/environments/prod/api.tf
       - Adicionadas variáveis ao bloco env_vars
    
    ✅ terraform/environments/prod/terraform.tfvars.example
       - Criado com valores de exemplo

3️⃣  GITHUB ACTIONS WORKFLOWS
    ✅ .github/workflows/deploy-dev-pipeline.yml
       - Deploy API to Cloud Run: adicionados UPSTASH vars
    
    ✅ .github/workflows/deploy-prod-pipeline.yml
       - Deploy API to Cloud Run: adicionados UPSTASH vars

================================================================================
                    ⏳ PRÓXIMAS AÇÕES - IMEDIATAS
================================================================================

1️⃣  ADICIONAR SECRETS NO GITHUB

    Acesse: https://github.com/carolineccorrea/wpp-api/settings/secrets/actions
    
    Adicione 2 novos secrets:
    
    Nome: UPSTASH_REDIS_REST_URL
    Valor: https://large-manatee-49126.upstash.io
    
    Nome: UPSTASH_REDIS_REST_TOKEN
    Valor: Ab_mAAIncDJlNGQxZmI5OGZlYzA0YjdkOWE3NDkxYTk2MTA4NWVjNnAyNDkxMjY

2️⃣  FAZER COMMIT E PUSH

    cd /Users/caroline/Desktop/Projects/wpp-api
    
    git add terraform/.github/workflows
    git commit -m "🔧 Adicionar suporte ao Upstash Redis no CI/CD e Terraform"
    git push origin develop

3️⃣  VERIFICAR PIPELINE

    Acesse: https://github.com/carolineccorrea/wpp-api/actions
    
    Monitore o workflow: "Deploy DEV Pipeline"
    
    Certifique-se de que:
    ✅ Build WAHA passou
    ✅ Build API passou
    ✅ Deploy WAHA passou
    ✅ Deploy API passou com UPSTASH vars

4️⃣  VALIDAR CLOUD RUN

    Após o deploy ter sucesso, execute:
    
    gcloud run services describe wpp-api-dev \
      --region=us-central1 \
      --format="value(spec.template.spec.containers[0].env)" | grep UPSTASH

    Saída esperada:
    - UPSTASH_REDIS_REST_URL=https://large-manatee-49126.upstash.io
    - UPSTASH_REDIS_REST_TOKEN=Ab_mAAIncDJlNGQxZmI5OGZlYzA0YjdkOWE3NDkxYTk2MTA4NWVjNnAyNDkxMjY

5️⃣  TESTAR WEBHOOK

    Envie um teste para o webhook da DEV:
    
    curl -X POST https://wpp-api-dev-XXXX.us-central1.run.app/api/webhook \
      -H "Content-Type: application/json" \
      -d '{
        "event": "message",
        "session": "default",
        "payload": {
          "id": "test",
          "chatId": "5521999887766@c.us",
          "from": "5521999887766@c.us",
          "body": "Teste de Upstash",
          "fromMe": false,
          "timestamp": 1234567890
        }
      }'

6️⃣  VERIFICAR LOGS

    gcloud logging read \
      'resource.type="cloud_run_revision" AND resource.labels.service_name="wpp-api-dev"' \
      --limit 20 --format=json | jq '.[] | select(.jsonPayload.logger_name == "message_history_cache")'

    Procure por:
    ✅ "✅ MessageHistoryCache conectado ao Upstash"
    ✅ "✅ Mensagem salva em msg_history:..."
    
    NÃO deve haver:
    ❌ "Upstash não configurado"
    ❌ "Erro ao salvar mensagem no Upstash"

7️⃣  REPETIR PARA PRODUÇÃO

    Após validar DEV, faça push para main/master:
    
    git push origin main
    
    Monitore o "Deploy PROD Pipeline"
    
    Execute mesmos testes e validações para prod

================================================================================
                        ESTRUTURA PÓS-IMPLEMENTAÇÃO
================================================================================

Arquivo de Configuração do GitHub (Secrets):
  ✅ UPSTASH_REDIS_REST_URL (cifrado)
  ✅ UPSTASH_REDIS_REST_TOKEN (cifrado)
  
Arquivo de Workflow (DEV):
  ✅ deploy-dev-pipeline.yml com UPSTASH env vars
  
Arquivo de Workflow (PROD):
  ✅ deploy-prod-pipeline.yml com UPSTASH env vars
  
Terraform DEV:
  ✅ variables.tf com upstash_redis_rest_url, upstash_redis_rest_token
  ✅ api.tf com UPSTASH_REDIS_REST_URL, UPSTASH_REDIS_REST_TOKEN no env_vars
  ✅ terraform.tfvars.example com valores de exemplo
  
Terraform PROD:
  ✅ variables.tf com upstash_redis_rest_url, upstash_redis_rest_token
  ✅ api.tf com UPSTASH_REDIS_REST_URL, UPSTASH_REDIS_REST_TOKEN no env_vars
  ✅ terraform.tfvars.example com valores de exemplo
  
Cloud Run (após deploy):
  ✅ wpp-api-dev com env vars UPSTASH configuradas
  ✅ wpp-api-prod com env vars UPSTASH configuradas

================================================================================
                          FLUXO PÓS-CONFIG
================================================================================

1. GitHub Secret → 2. Workflow → 3. Docker Build → 4. Cloud Run Deploy
   (Upstash Creds)   (--set-env-vars)  (imagem pronta)   (vars definidas)
                                                              ↓
                                                      5. Webhook Recebe
                                                              ↓
                                                      6. Save to Upstash
                                                              ↓
                                                      7. GCP Logs
                                                       (✅ REDIS SAVE OK)

================================================================================
                          ROLLBACK / PROBLEMA?
================================================================================

Se algo der errado:

1. Verifique os secrets:
   gcloud secrets list --filter=name:UPSTASH

2. Verifique as env vars no Cloud Run:
   gcloud run services describe wpp-api-dev --region us-central1

3. Verifique os logs:
   gcloud logging read --follow 'resource.labels.service_name="wpp-api-dev"'

4. Se necessário, remova as variáveis manualmente:
   gcloud run services update wpp-api-dev \
     --region=us-central1 \
     --remove-env-vars=UPSTASH_REDIS_REST_URL,UPSTASH_REDIS_REST_TOKEN

================================================================================
Status: ⏳ Aguardando adicionar secrets no GitHub
Próximo Checkpoint: Após adicionar UPSTASH_REDIS_REST_URL e UPSTASH_REDIS_REST_TOKEN
================================================================================
