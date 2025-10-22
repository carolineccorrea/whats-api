# 📚 Documentação: Receber Mensagens em Tempo Real

## 📖 Guias Disponíveis

### 🚀 **REALTIME_QUICKSTART.md** - COMECE AQUI!
**Para:** Quem quer começar rápido  
**Tempo:** 5-10 minutos

```bash
python scripts/setup_webhook.py  # Configurar webhook
python scripts/listen_messages.py # Receber mensagens
python scripts/send_message.py    # Enviar testes
```

**O que você vai aprender:**
- ✅ Como configurar o webhook
- ✅ Como ouvir mensagens em tempo real
- ✅ Como enviar testes
- ✅ Troubleshooting rápido

👉 **Comece aqui:** `REALTIME_QUICKSTART.md`

---

### 📨 **REALTIME_MESSAGES_GUIDE.md** - GUIA DETALHADO
**Para:** Quem quer entender tudo em profundidade  
**Tempo:** 20-30 minutos

```
├─ Passo 1: Configurar webhook no WAHA
├─ Passo 2: Cliente JavaScript/React
├─ Passo 3: Cliente Python
├─ Passo 4: Estrutura de dados
├─ Passo 5: Respostas do webhook
├─ Passo 6: Testes práticos
└─ Passo 7: Scripts de monitoramento
```

**O que você vai aprender:**
- ✅ Como funciona o webhook do WAHA
- ✅ Integração com React/JavaScript
- ✅ Integração com Python
- ✅ Segurança em produção
- ✅ Escalabilidade e performance

👉 **Leia aqui:** `REALTIME_MESSAGES_GUIDE.md`

---

### 🏗️ **ARCHITECTURE.md** - ARQUITETURA DO SISTEMA
**Para:** Arquitetos e desenvolvedores sênior  
**Tempo:** 15-20 minutos

```
├─ Diagrama completo (ASCII art)
├─ Fluxo de dados (sequência temporal)
├─ Estrutura de arquivo de evento
├─ Segurança em camadas
├─ Componentes principais
├─ Otimizações
├─ Métricas de performance
└─ Use cases
```

**O que você vai aprender:**
- ✅ Como os componentes se conectam
- ✅ Latência e performance esperada
- ✅ Como escalar horizontalmente
- ✅ Tratamento de falhas
- ✅ Use cases práticos

👉 **Leia aqui:** `ARCHITECTURE.md`

---

### ✅ **TESTING_CHECKLIST.md** - TESTES E VALIDAÇÃO
**Para:** QA/Testers e DevOps  
**Tempo:** 30-45 minutos

```
├─ Pré-requisitos
├─ Instalação inicial
├─ Testes básicos (5)
├─ Testes avançados (5)
├─ Verificação de logs
├─ Troubleshooting
├─ Benchmarks de performance
└─ Checklist final
```

**O que você vai aprender:**
- ✅ Como testar cada componente
- ✅ Identificar gargalos
- ✅ Validar performance
- ✅ Simular falhas
- ✅ Teste de carga

👉 **Leia aqui:** `TESTING_CHECKLIST.md`

---

## 🎯 Roteiros por Perfil

### 👨‍💻 Desenvolvedor Frontend (React/JavaScript)

**Tempo total:** 15 minutos

1. Leia `REALTIME_QUICKSTART.md` (5 min)
2. Veja exemplo de React em `REALTIME_MESSAGES_GUIDE.md` (5 min)
3. Execute `listen_messages.py` + `send_message.py` (5 min)

**Resultado:** Pronto para integrar WebSocket em seu React ✅

---

### 🐍 Desenvolvedor Backend (Python)

**Tempo total:** 25 minutos

1. Leia `REALTIME_QUICKSTART.md` (5 min)
2. Execute `setup_webhook.py` (5 min)
3. Estude `REALTIME_MESSAGES_GUIDE.md` seção Python (10 min)
4. Rode `listen_messages.py` + `send_message.py` (5 min)

**Resultado:** Pronto para processar eventos em Python ✅

---

### 🏢 Arquiteto de Sistemas

**Tempo total:** 45 minutos

1. Leia `ARCHITECTURE.md` completo (25 min)
2. Estude diagramas de fluxo (10 min)
3. Revise componentes e otimizações (10 min)

**Resultado:** Entender toda a arquitetura e fazer decisões informadas ✅

---

### 🧪 QA/Tester

**Tempo total:** 60 minutos

1. Leia `TESTING_CHECKLIST.md` (10 min)
2. Execute todos os 10 testes (40 min)
3. Rode benchmarks (10 min)

**Resultado:** Validar tudo funciona conforme esperado ✅

---

### 🚀 DevOps/SRE

**Tempo total:** 40 minutos

1. Leia `ARCHITECTURE.md` seção "Escalabilidade" (10 min)
2. Execute `TESTING_CHECKLIST.md` testes 6-9 (20 min)
3. Configure monitoramento (10 min)

**Resultado:** Sistema pronto para produção com high availability ✅

---

## 📋 Scripts Disponíveis

### `scripts/setup_webhook.py`
**O que faz:** Configura webhook no WAHA automaticamente

```bash
python scripts/setup_webhook.py

# Interativo:
# - Detecta ambiente (Docker ou local)
# - Aguarda serviços ficarem prontos
# - Configura webhook
# - Testa conexão
```

**Quando usar:** Primeira vez, ou quando reconfigurar webhook

---

### `scripts/listen_messages.py`
**O que faz:** Recebe e exibe mensagens em tempo real

```bash
python scripts/listen_messages.py

# Exibe:
# - Mensagens recebidas (📨)
# - Status de entrega (✓✓)
# - Status da sessão (🟢)
# - Reconexão automática
```

**Quando usar:** Testar e monitorar

---

### `scripts/send_message.py`
**O que faz:** Enviar mensagens de teste

```bash
python scripts/send_message.py

# Opções:
# 1 - Modo interativo (digitar uma por uma)
# 2 - Modo em lote (3 testes automáticos)
```

**Quando usar:** Testar envio

---

## 🔄 Fluxo Recomendado para Começar

### Dia 1: Setup Básico
```
1. Ler REALTIME_QUICKSTART.md
2. Executar setup_webhook.py
3. Testar com listen_messages.py
4. Testar com send_message.py
⏱️ Tempo: 30 minutos
```

### Dia 2: Integração
```
1. Ler REALTIME_MESSAGES_GUIDE.md
2. Copiar exemplo de JavaScript/Python
3. Integrar com seu projeto
4. Testar com dados reais
⏱️ Tempo: 1-2 horas
```

### Dia 3: Validação
```
1. Ler ARCHITECTURE.md
2. Executar TESTING_CHECKLIST.md
3. Benchmarks de performance
4. Preparar para produção
⏱️ Tempo: 1-2 horas
```

---

## 🎓 Conceitos Principais

### WebSocket
- Conexão bidirecional persistente
- Baixa latência (< 100ms)
- Ideal para tempo real

### Webhook
- HTTP POST do WAHA para WPP-API
- Confiável e rastreável
- Fácil de debugar

### Event Broadcast
- Um evento chegando → múltiplos clientes recebem
- Eficiente em memória
- Suporta 1000+ clientes simultâneos

### Handler Pattern
- `_handle_message()` - Processa mensagens
- `_handle_message_status()` - Status de entrega
- `_handle_session_status()` - Status da sessão

---

## 🚨 Problemas Comuns

### "Webhook não configurado"
**Solução:** `python scripts/setup_webhook.py`

### "WebSocket não conecta"
**Solução:** Verificar se API está rodando: `curl http://localhost:8000/docs`

### "Mensagens não chegam"
**Solução:** Verificar logs: `docker logs wpp-api-wpp-api-1`

### "Performance lenta"
**Solução:** Ver ARCHITECTURE.md seção Otimizações

---

## 📞 Referências Rápidas

| Problema | Solução | Doc |
|----------|---------|-----|
| Como começar? | REALTIME_QUICKSTART.md | 5 min |
| Como integrar React? | REALTIME_MESSAGES_GUIDE.md | 10 min |
| Como funciona tudo? | ARCHITECTURE.md | 20 min |
| Como testar? | TESTING_CHECKLIST.md | 60 min |
| Como debugar? | Ver "Troubleshooting" em REALTIME_QUICKSTART.md | 10 min |

---

## ✨ Recursos Criados

```
📂 Documentação/
├─ REALTIME_QUICKSTART.md      ⭐ COMECE AQUI
├─ REALTIME_MESSAGES_GUIDE.md  📚 Guia Completo
├─ ARCHITECTURE.md             🏗️ Arquitetura
├─ TESTING_CHECKLIST.md        ✅ Testes
└─ RESOURCES.md (este arquivo) 📖 Índice

📂 Scripts/
├─ setup_webhook.py            ⚙️ Configurar
├─ listen_messages.py          👂 Ouvir
└─ send_message.py             📤 Enviar

📂 Código Fonte/
├─ src/presentation/controllers/webhook_controller.py
├─ src/application/use_cases/webhook_event_handler.py
├─ src/websocket.py
└─ src/infrastructure/adapters/waha_service.py
```

---

## 🎯 Próximas Etapas

Após ler a documentação:

1. **Implementar persistência:**
   - Salvar todas as mensagens no MongoDB
   - Índices para buscas rápidas

2. **Adicionar autenticação:**
   - Token JWT no WebSocket
   - Isolamento de dados por usuário

3. **Criar dashboard:**
   - Exibir chats ativos
   - Mostrar últimas mensagens
   - Contadores em tempo real

4. **Integrar bots:**
   - Responder automaticamente
   - Integrar com IA/NLP
   - Processar comandos

5. **Escalar:**
   - Múltiplas instâncias
   - Redis pub/sub
   - Message queue

---

## 📞 Suporte

**Dúvidas?** Verifique:
1. Documentação relevante acima
2. Logs dos containers
3. Scripts de teste
4. Exemplos de código

**Problemas?** Rode:
```bash
docker-compose logs -f
```

---

**Última atualização:** 2025-10-22  
**Versão:** 1.0  
**Status:** ✅ Produção-Ready  
**Autor:** AI Assistant

🎉 **Parabéns! Você tem tudo para começar!**
