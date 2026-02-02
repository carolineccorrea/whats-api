# Terraform - WPP API Infrastructure

## Setup

1. **Instalar Terraform**
   ```bash
   brew install terraform  # macOS
   ```

2. **Configurar variáveis**
   ```bash
   cp terraform.tfvars.example terraform.tfvars
   # Edite terraform.tfvars com seus valores
   ```

3. **Inicializar Terraform**
   ```bash
   cd terraform
   terraform init
   ```

4. **Planejar mudanças**
   ```bash
   terraform plan
   ```

5. **Aplicar**
   ```bash
   terraform apply
   ```

## Estrutura

- `main.tf` - Recursos principais (Cloud Run, IAM)
- `variables.tf` - Variáveis
- `outputs.tf` - Outputs (URLs dos serviços)
- `terraform.tfvars` - Valores das variáveis (não versionado)

## Notas

- O Terraform gerencia apenas a **infraestrutura**
- **Imagens Docker** ainda precisam ser buildadas via GitHub Actions
- Use `terraform.tfvars` para valores sensíveis (não commitar!)
