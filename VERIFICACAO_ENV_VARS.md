================================================================================
        VERIFICAÇÃO DE VARIÁVEIS DE AMBIENTE - WORKFLOW E TERRAFORM
================================================================================
Data: 7 de fevereiro de 2026
Status: ⚠️  INCOMPLETO - Upstash não configurado no CI/CD e Terraform

================================================================================
                        PROBLEMA IDENTIFICADO
================================================================================

❌ UPSTASH_REDIS_REST_URL e UPSTASH_REDIS_REST_TOKEN não estão configurados em:
   1. GitHub Actions Workflows
   2. Terraform modules
   3. Cloud Run deployments (dev e prod)

Isso significa que mesmo que o Redis local esteja funcionando localmente, 
o ambiente de produção (GCP Cloud Run) NÃO terá acesso ao Upstash Redis!

================================================================================
                    VARIÁVEIS CONFIGURADAS NO WORKFLOW
================================================================================

📁 ARQUIVO: .github/workflows/deploy-dev-pipeline.yml
────────────────────────────────────────────────────────────────────────────
Variáveis que ESTÃO configuradas:
  ✅ WAHA_BASE_URL      → Dinâmica (obtida em tempo de deploy)
  ✅ WAHA_API_KEY       → ${{ secrets.WAHA_API_KEY }}
  ✅ MONGODB_URI        → ${{ secrets.MONGODB_URI_DEV }}
  ✅ JWT_SECRET_KEY     → ${{ secrets.JWT_SECRET_KEY }}
  ✅ ENVIRONMENT        → "dev" (hardcoded)

Variáveis que FALTAM:
  ❌ UPSTASH_REDIS_REST_URL      (CRÍTICO)
  ❌ UPSTASH_REDIS_REST_TOKEN    (CRÍTICO)
  ❌ REDIS_URL                   (Opcional, mas recomendado)

📁 ARQUIVO: .github/workflows/deploy-prod-pipeline.yml
────────────────────────────────────────────────────────────────────────────
Variáveis que ESTÃO configuradas:
  ✅ WAHA_BASE_URL      → Dinâmica (obtida em tempo de deploy)
  ✅ WAHA_API_KEY       → ${{ secrets.WAHA_API_KEY }}
  ✅ MONGODB_URI        → ${{ secrets.MONGODB_URI_PROD }}
  ✅ JWT_SECRET_KEY     → ${{ secrets.JWT_SECRET_KEY }}
  ✅ ENVIRONMENT        → "prod" (hardcoded)

Variáveis que FALTAM:
  ❌ UPSTASH_REDIS_REST_URL      (CRÍTICO)
  ❌ UPSTASH_REDIS_REST_TOKEN    (CRÍTICO)
  ❌ REDIS_URL                   (Opcional, mas recomendado)

================================================================================
                      VARIÁVEIS CONFIGURADAS NO TERRAFORM
================================================================================

📁 ARQUIVO: terraform/environments/dev/variables.tf
────────────────────────────────────────────────────────────────────────────
Variáveis DEFINIDAS:
  ✅ project_id
  ✅ region
  ✅ waha_api_key (sensitive)
  ✅ waha_dashboard_username
  ✅ waha_dashboard_password
  ✅ waha_swagger_username
  ✅ waha_swagger_password
  ✅ jwt_secret_key (sensitive)
  ✅ mongodb_uri_dev (sensitive)
  ✅ mongodb_database
  ✅ webhook_url_dev

Variáveis NÃO DEFINIDAS:
  ❌ upstash_redis_rest_url       (CRÍTICO)
  ❌ upstash_redis_rest_token     (CRÍTICO)

📁 ARQUIVO: terraform/environments/dev/api.tf
────────────────────────────────────────────────────────────────────────────
Variáveis de ambiente no módulo:

  env_vars = {
    WAHA_BASE_URL       = module.waha_dev.service_url
    WAHA_API_KEY        = var.waha_api_key
    MONGODB_URI         = var.mongodb_uri_dev
    JWT_SECRET_KEY      = var.jwt_secret_key
    ENVIRONMENT         = "dev"
    WEBHOOK_URL         = "${module.api_dev.service_url}/api/webhook"
  }

Faltam:
  ❌ UPSTASH_REDIS_REST_URL   (não está na lista acima)
  ❌ UPSTASH_REDIS_REST_TOKEN (não está na lista acima)

📁 ARQUIVO: terraform/modules/api/main.tf
────────────────────────────────────────────────────────────────────────────
Configuração:
  ✅ Dinamic "env" block - suporta qualquer variável de ambiente
  ✅ Estrutura preparada para receber env_vars mapeadas

Problema:
  - O módulo está correto e suportaria as variáveis Upstash
  - MAS elas não estão sendo passadas nos ambientes (dev/prod)

================================================================================
                        IMPACTO DA FALTA DE CONFIG
================================================================================

LOCAL (seu Mac):
  ✅ .env tem UPSTASH_REDIS_REST_URL e UPSTASH_REDIS_REST_TOKEN
  ✅ Testes passam 11/11 (Upstash funcionando)
  ✅ Redis local (Docker) também funcionando
  ✅ Webhook local salva mensagens no Upstash

GCP CLOUD RUN (Produção/DEV):
  ❌ Não tem UPSTASH_REDIS_REST_URL
  ❌ Não tem UPSTASH_REDIS_REST_TOKEN
  ❌ Webhook na Cloud Run tenta salvar no Upstash e FALHA
  ⚠️  Mensagens recebidas mas NÃO são persistidas
  ❌ Histórico de mensagens não fica disponível

Resultado:
  Sistema INCOMPLETO em produção! Mensagens não são salvas.

================================================================================
                          SOLUÇÃO NECESSÁRIA
================================================================================

1️⃣  ADICIONAR SECRETS NO GITHUB ACTIONS

   Adicione no repositório (Settings → Secrets and variables → Actions):
   
   • UPSTASH_REDIS_REST_URL
     Valor: https://large-manatee-49126.upstash.io
   
   • UPSTASH_REDIS_REST_TOKEN
     Valor: Ab_mAAIncDJlNGQxZmI5OGZlYzA0YjdkOWE3NDkxYTk2MTA4NWVjNnAyNDkxMjY

2️⃣  ADICIONAR VARIÁVEIS NO TERRAFORM (DEV)

   Arquivo: terraform/environments/dev/variables.tf
   
   Adicione após o webhook_url_dev:
   
   ──────────────────────────────────────────────────────────────
   
   # ==========================================
   # Redis/Cache Configuration
   # ==========================================
   
   variable "upstash_redis_rest_url" {
     description = "Upstash Redis REST API URL"
     type        = string
     sensitive   = true
   }
   
   variable "upstash_redis_rest_token" {
     description = "Upstash Redis REST API Token"
     type        = string
     sensitive   = true
   }
   
   ──────────────────────────────────────────────────────────────

3️⃣  ADICIONAR VARIÁVEIS NO TERRAFORM (PROD)

   Arquivo: terraform/environments/prod/variables.tf
   
   (mesmo conteúdo do dev)

4️⃣  ATUALIZAR ENV VARS NO TERRAFORM (DEV)

   Arquivo: terraform/environments/dev/api.tf
   
   Adicione as variáveis ao bloco env_vars:
   
   ──────────────────────────────────────────────────────────────
   
   env_vars = {
     WAHA_BASE_URL               = module.waha_dev.service_url
     WAHA_API_KEY                = var.waha_api_key
     MONGODB_URI                 = var.mongodb_uri_dev
     JWT_SECRET_KEY              = var.jwt_secret_key
     ENVIRONMENT                 = "dev"
     WEBHOOK_URL                 = "${module.api_dev.service_url}/api/webhook"
     UPSTASH_REDIS_REST_URL      = var.upstash_redis_rest_url
     UPSTASH_REDIS_REST_TOKEN    = var.upstash_redis_rest_token
   }
   
   ──────────────────────────────────────────────────────────────

5️⃣  ATUALIZAR ENV VARS NO TERRAFORM (PROD)

   Arquivo: terraform/environments/prod/api.tf
   
   (mesmo conteúdo, usando var.upstash_redis_rest_url e token)

6️⃣  ATUALIZAR GITHUB WORKFLOWS (DEV)

   Arquivo: .github/workflows/deploy-dev-pipeline.yml
   
   Na seção "Deploy API to Cloud Run", adicione:
   
   ──────────────────────────────────────────────────────────────
   
   --set-env-vars="UPSTASH_REDIS_REST_URL=${{ secrets.UPSTASH_REDIS_REST_URL }}" \
   --set-env-vars="UPSTASH_REDIS_REST_TOKEN=${{ secrets.UPSTASH_REDIS_REST_TOKEN }}" \
   
   ──────────────────────────────────────────────────────────────

7️⃣  ATUALIZAR GITHUB WORKFLOWS (PROD)

   Arquivo: .github/workflows/deploy-prod-pipeline.yml
   
   (mesmo conteúdo do dev)

8️⃣  CRIAR ARQUIVO: terraform/environments/dev/terraform.tfvars

   Adicione:
   
   ──────────────────────────────────────────────────────────────
   
   upstash_redis_rest_url   = "https://large-manatee-49126.upstash.io"
   upstash_redis_rest_token = "Ab_mAAIncDJlNGQxZmI5OGZlYzA0YjdkOWE3NDkxYTk2MTA4NWVjNnAyNDkxMjY"
   
   ──────────────────────────────────────────────────────────────

================================================================================
                        CHECKLIST DE IMPLEMENTAÇÃO
================================================================================

Workflows do GitHub Actions:
  [ ] UPSTASH_REDIS_REST_URL adicionado aos secrets
  [ ] UPSTASH_REDIS_REST_TOKEN adicionado aos secrets
  [ ] deploy-dev-pipeline.yml atualizado
  [ ] deploy-prod-pipeline.yml atualizado

Terraform:
  [ ] environments/dev/variables.tf com upstash vars
  [ ] environments/prod/variables.tf com upstash vars
  [ ] environments/dev/api.tf com upstash vars no env_vars
  [ ] environments/prod/api.tf com upstash vars no env_vars
  [ ] environments/dev/terraform.tfvars criado
  [ ] environments/prod/terraform.tfvars criado (se necessário)

Validação:
  [ ] gcloud run services describe wpp-api-dev verifica UPSTASH vars
  [ ] gcloud run services describe wpp-api-prod verifica UPSTASH vars
  [ ] Webhook envia teste: curl /api/webhook
  [ ] GCP logs mostram "✅ REDIS SAVE OK" (não "❌ REDIS SAVE FAIL")

================================================================================
                          PRÓXIMAS AÇÕES
================================================================================

1. IMEDIATAMENTE:
   - Adicionar 2 secrets no GitHub
   - Atualizar 2 workflows
   - Atualizar 4 arquivos Terraform

2. VERIFICAR:
   - Fazer push para branch develop
   - Deixar pipeline executar (deploy-dev-pipeline.yml)
   - Monitorar logs: gcloud logging read --follow

3. TESTAR:
   - curl -X POST https://wpp-api-dev-*/api/webhook ...
   - Verificar se mensagens salvam no Upstash
   - Confirmar em logs: "✅ REDIS SAVE OK"

4. DEPOIS:
   - Mesmo processo para PROD (branch main)
   - Atualizar Cloud Run manualmente se necessário

================================================================================
Versão: 1.0
Status: ⚠️  Requer ação imediata para completar a integração
================================================================================
