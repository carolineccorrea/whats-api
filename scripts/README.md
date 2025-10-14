# Scripts

Esta pasta contém scripts auxiliares para gerenciamento e configuração da API WhatsApp.

## Arquivos

- **`auto_start_waha.py`** - Script para inicialização automática do WAHA
- **`check_waha_status.py`** - Verifica o status do serviço WAHA
- **`configure_waha_webhook.py`** - Configura webhooks do WAHA
- **`start_waha_session.py`** - Inicia uma sessão específica do WAHA

## Como usar

Execute os scripts a partir da raiz do projeto:

```bash
# Verificar status do WAHA
python scripts/check_waha_status.py

# Iniciar sessão
python scripts/start_waha_session.py

# Auto inicialização
python scripts/auto_start_waha.py
```

## Dependências

Todos os scripts dependem das configurações definidas em `src/config.py` e utilizam as mesmas dependências do projeto principal.