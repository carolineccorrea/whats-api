"""
🚨 ANÁLISE: DUPLICAÇÃO DE PASTAS - VIOLAÇÃO DE CLEAN ARCHITECTURE

================================================================================
PROBLEMA ENCONTRADO: Duas pastas /services com responsabilidades confusas
================================================================================

📁 ESTRUTURA ATUAL (PROBLEMÁTICA):

src/
├── services/                              ❌ PASTA DE CIMA (confusa)
│   ├── session_initializer.py
│   ├── waha_auto_starter.py
│   └── waha_webhook_config.py
│
└── infrastructure/
    └── services/                          ❌ PASTA DE BAIXO (confusa)
        ├── auth_service.py
        └── dependency_container.py

⚠️ PROBLEMA: Qual é a diferença entre /src/services e /src/infrastructure/services?
   - Confunde desenvolvedores
   - Quebra o padrão de camadas (Clean Architecture)
   - Não segue convenção consistente
   - Difícil de saber aonde adicionar novos services

================================================================================
ANÁLISE: CONTEÚDO DE CADA PASTA
================================================================================

1️⃣ src/services/ (NÍVEL RAIZ - MÁ PRÁTICA)
   ├── session_initializer.py
   │   └─ DUPLICADO! Já existe em: src/infrastructure/adapters/waha_session_initializer.py
   │      ⚠️ DEVE SER REMOVIDO (é artifact antigo)
   │
   ├── waha_auto_starter.py
   │   └─ RESPONSABILIDADE: Auto-iniciar sessão WAHA no startup
   │      MELHOR LUGAR: src/infrastructure/services/ (é um serviço técnico)
   │      OU: src/application/services/ (se for orquestração de negócio)
   │
   └── waha_webhook_config.py
       └─ RESPONSABILIDADE: Configurar webhooks
          MELHOR LUGAR: src/infrastructure/adapters/ (é um adapter/configurador)

2️⃣ src/infrastructure/services/ (CORRETO - seguir AQUI)
   ├── auth_service.py
   │   └─ ✅ CORRETO: Serviço técnico de autenticação
   │
   └── dependency_container.py
       └─ ✅ CORRETO: Container de DI (serviço técnico de infraestrutura)

================================================================================
MAPEAMENTO DE RESPONSABILIDADES (Clean Architecture)
================================================================================

🎯 Padrão correto para nomear/organizar services:

USE CASES (src/application/use_cases/)
├── initialize_session.py      ✅ Lógica de negócio - já está aqui
├── get_chats.py              ✅ Lógica de negócio
└── send_message.py           ✅ Lógica de negócio

ADAPTERS (src/infrastructure/adapters/)
├── waha_session_initializer.py   ✅ Adapter WAHA
├── httpx_client.py               ✅ Adapter HTTP
├── session_api_client.py         ✅ Adapter API
├── waha_webhook_config.py        ⬅️ DEVE IR AQUI (é adapter de webhook)
└── waha_auto_starter.py          ⬅️ PODE IR AQUI (é orquestrador técnico)

INFRASTRUCTURE SERVICES (src/infrastructure/services/)
├── dependency_container.py       ✅ Container de DI
├── auth_service.py              ✅ Serviço de autenticação
└── retry_service.py             ✅ Serviço de retry
└── logger_service.py            ✅ Serviço de logging

================================================================================
AÇÕES NECESSÁRIAS
================================================================================

❌ REMOVER:
   1. src/services/session_initializer.py
      └─ Razão: Duplicado com src/infrastructure/adapters/waha_session_initializer.py

✏️ MOVER:
   1. src/services/waha_webhook_config.py
      └─ Para: src/infrastructure/adapters/waha_webhook_config.py
      
   2. src/services/waha_auto_starter.py
      └─ Para: src/infrastructure/services/waha_auto_starter.py
      └─ Ou: src/infrastructure/adapters/waha_auto_starter.py (depende do conteúdo)

🗑️ DELETAR PASTA VAZIA:
   1. src/services/ (quando vazio)

================================================================================
RESULTADO FINAL (ESPERADO)
================================================================================

src/
├── application/
│   ├── dtos/
│   ├── use_cases/
│   │   ├── initialize_session.py
│   │   ├── get_chats.py
│   │   └── ...
│   └── services/  (se houver orquestração de negócio)
│
├── domain/
│   ├── interfaces/
│   └── entities/
│
├── infrastructure/
│   ├── adapters/
│   │   ├── waha_session_initializer.py
│   │   ├── httpx_client.py
│   │   ├── session_api_client.py
│   │   ├── waha_webhook_config.py
│   │   └── waha_auto_starter.py
│   │
│   └── services/
│       ├── dependency_container.py
│       ├── auth_service.py
│       └── (outros services técnicos)
│
└── presentation/
    ├── controllers/
    └── middleware/

✅ VANTAGENS:
   1. Uma única pasta /services em um nível consistente
   2. Responsabilidades claras por camada
   3. Fácil encontrar o que você quer
   4. Segue Clean Architecture
   5. Não há duplicação ou confusão

================================================================================
VERIFICAÇÃO: Importações que podem quebrar
================================================================================

Procurar por imports de:
  - from src.services.session_initializer import ...
  - from src.services.waha_auto_starter import ...
  - from src.services.waha_webhook_config import ...

Estes precisam ser atualizados para:
  - from src.infrastructure.adapters.waha_session_initializer import ...
  - from src.infrastructure.services.waha_auto_starter import ...
  - from src.infrastructure.adapters.waha_webhook_config import ...

================================================================================
"""
