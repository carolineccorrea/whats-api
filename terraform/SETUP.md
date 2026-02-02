# 🚀 Terraform Setup Checklist

## ✅ O que JÁ está configurado

- ✅ `main.tf` - Recursos Cloud Run + IAM
- ✅ `variables.tf` - Todas as variáveis
- ✅ `outputs.tf` - URLs dos serviços
- ✅ `terraform.tfvars.example` - Exemplo de valores
- ✅ `.gitignore` - Ignora state files

## ⚠️ O que você PRECISA configurar

### 1. **APIs do GCP Habilitadas**

Certifique-se que estas APIs estão habilitadas:

```bash
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com
```

### 2. **Service Account com Permissões**

A Service Account (`GCP_SA_KEY`) precisa ter estas roles:

- `roles/run.admin` - Gerenciar Cloud Run
- `roles/artifactregistry.admin` - Gerenciar Artifact Registry
- `roles/iam.serviceAccountUser` - Usar Service Accounts
- `roles/storage.admin` - Se usar backend GCS

### 3. **Backend (Opcional mas Recomendado)**

Para state remoto, crie um bucket GCS:

```bash
gsutil mb -p ia-project-462816 -l us-central1 gs://wpp-api-terraform-state
```

Depois crie `backend.tf`:

```hcl
terraform {
  backend "gcs" {
    bucket = "wpp-api-terraform-state"
    prefix = "terraform/state"
  }
}
```

### 4. **terraform.tfvars (Opcional)**

Se quiser usar arquivo local (não versionado):

```bash
cp terraform.tfvars.example terraform.tfvars
# Edite com seus valores
```

**⚠️ NÃO commite `terraform.tfvars`!**

## 🎯 Como usar

### Opção 1: Via GitHub Actions (Recomendado)

Os workflows já estão configurados! Apenas:

1. Certifique-se que os **Secrets** estão configurados no GitHub
2. Faça push ou dispare manualmente via `workflow_dispatch`

### Opção 2: Localmente

```bash
cd terraform

# Inicializar
terraform init

# Validar
terraform validate

# Planejar
terraform plan

# Aplicar
terraform apply
```

## 📋 Secrets Necessários no GitHub

- `GCP_SA_KEY` ✅
- `JWT_SECRET_KEY` ✅
- `MONGODB_URI_DEV` ✅
- `MONGODB_URI_PROD` ✅

## ✅ Tudo Pronto!

Se os secrets estão configurados, você pode usar os workflows do Terraform!
