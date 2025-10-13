# 🤖 Auto-Start Sessão WAHA - Documentação

## 🎯 **Funcionalidade Implementada**

A partir de agora, **toda vez que a API for reiniciada ou o container Docker for derrubado e subir novamente**, a sessão WAHA será automaticamente iniciada!

## 🔧 **Como Funciona**

### **1. Startup Automático da API**
- Quando a API inicia (`python -m uvicorn src.main:app --reload`)
- Automaticamente tenta iniciar a sessão WAHA
- Executa em background (não bloqueia a inicialização da API)

### **2. Restart do Container Docker**
- Quando você faz `docker compose down` e depois `docker compose up`
- O container da API inicia e automaticamente conecta com WAHA
- Inicia a sessão padrão configurada

### **3. Processo Inteligente**
O sistema implementa uma lógica inteligente que:

1. **Aguarda WAHA ficar disponível** (até 10 tentativas de 3s cada)
2. **Verifica status atual** da sessão
3. **Toma ação apropriada**:
   - Se sessão não existe → Cria nova
   - Se sessão está `STOPPED/FAILED` → Reinicia
   - Se sessão já está `WORKING/STARTING` → Não faz nada

## ⚙️ **Configuração**

### **Variáveis de Ambiente**

```env
# Habilita/desabilita o auto-start (padrão: true)
WAHA_AUTO_START=true

# Nome da sessão para auto-start (padrão: default)  
WAHA_AUTO_START_SESSION=default

# URL do WAHA (já existia)
WAHA_BASE_URL=http://localhost:3000

# API Key do WAHA (já existia)
WAHA_API_KEY=sua-chave-aqui
```

### **Docker Compose**
As configurações já foram adicionadas automaticamente no `docker-compose.yml`:

```yaml
environment:
  - WAHA_AUTO_START=true
  - WAHA_AUTO_START_SESSION=default
```

## 🚀 **Como Usar**

### **1. Uso Normal com Docker**
```bash
# Derruba tudo
docker compose down

# Sobe novamente - auto-start será executado
docker compose up -d

# Logs para acompanhar o processo
docker compose logs -f wpp-api
```

### **2. Desenvolvimento Local**
```bash
# Inicia a API - auto-start será executado
python -m uvicorn src.main:app --reload

# OU apenas rode o script standalone
python auto_start_waha.py
```

### **3. Desabilitar Auto-Start (se necessário)**
```bash
# No .env ou docker-compose.yml
WAHA_AUTO_START=false
```

## 📋 **Logs de Exemplo**

Quando funciona corretamente, você verá logs assim:

```
🚀 WPP API iniciando...
🤖 Auto-start habilitado para sessão 'default'
✅ Auto-start da sessão WAHA iniciado em background
🤖 Iniciando processo de auto-start da sessão WAHA...
⏳ Aguardando WAHA ficar disponível...
🔄 Tentativa 1/10 - Verificando WAHA...
🏥 WAHA Health Check: ✅ Healthy (Status: 200)
✅ WAHA está disponível!
📱 Status da sessão 'default': STOPPED
🔄 Sessão está STOPPED - reiniciando...
🚀 Sessão 'default' iniciada com sucesso!
```

## 🛠️ **Scripts Disponíveis**

### **1. Auto-start durante inicialização da API**
- **Arquivo**: Integrado no `src/main.py`
- **Execução**: Automática no startup
- **Configuração**: Via variáveis de ambiente

### **2. Script standalone**
- **Arquivo**: `auto_start_waha.py`
- **Execução**: Manual
- **Uso**: `python auto_start_waha.py`

### **3. Serviço auto-starter**  
- **Arquivo**: `src/services/waha_auto_starter.py`
- **Função**: Lógica principal do sistema
- **Recursos**: Healthcheck, retry, status detection

## 🎯 **Cenários de Uso**

### **✅ Cenários Suportados**
- Restart da API
- Restart do container Docker
- WAHA offline temporariamente
- Sessão parada ou com erro
- Primeira execução (sessão não existe)

### **⏸️ Como Desabilitar**
Se por algum motivo você não quiser o auto-start:

```env
WAHA_AUTO_START=false
```

### **🔧 Sessão Customizada**
Para usar uma sessão diferente de "default":

```env
WAHA_AUTO_START_SESSION=vendas
# ou
WAHA_AUTO_START_SESSION=suporte
```

## 🔍 **Troubleshooting**

### **Problema: WAHA não responde**
- Verifique se o container WAHA está rodando
- Verifique a `WAHA_BASE_URL` 
- Confirme a `WAHA_API_KEY`

### **Problema: Sessão não inicia**
- Verifique logs do WAHA: `docker compose logs waha`
- Teste manualmente: `python auto_start_waha.py`
- Confirme o `WAHA_AUTO_START_SESSION`

### **Logs Importantes**
```bash
# Ver logs da API
docker compose logs -f wpp-api

# Ver logs do WAHA  
docker compose logs -f waha

# Ver logs de ambos
docker compose logs -f
```

## 🎉 **Benefícios**

- ✅ **Zero configuração manual** após restart
- ✅ **Funciona com Docker e desenvolvimento local**
- ✅ **Retry automático** se WAHA estiver temporariamente offline
- ✅ **Não bloqueia** a inicialização da API
- ✅ **Logs detalhados** para debugging
- ✅ **Configurável** via variáveis de ambiente

## 🚀 **Pronto para Uso!**

A funcionalidade está **implementada e testada**. A partir de agora:

1. **Toda vez que reiniciar a API** → Sessão WAHA inicia automaticamente
2. **Toda vez que reiniciar o Docker** → Sessão WAHA inicia automaticamente
3. **Zero intervenção manual necessária** → Sistema funciona sozinho

**Aproveite a automação! 🎯**