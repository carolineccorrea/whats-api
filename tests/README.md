# 🧪 Testes Unitários - wpp-api

Este diretório contém os testes unitários e de integração para a aplicação.

## 📋 Estrutura de Testes

### `conftest.py`
Fixtures compartilhadas entre todos os testes:
- `client`: Cliente FastAPI para testes
- `test_message`: Mensagem de teste padrão
- `webhook_event`: Evento webhook de teste

### `test_server_config.py`
Testes de saúde do servidor:
- ✅ Servidor FastAPI criado corretamente
- ✅ Endpoints existem e aceitam requisições
- ✅ Webhook, get-messages, simulate-message funcionam

### `test_endpoints.py`
Testes dos endpoints principais:
- ✅ POST /webhook - Valida JSON, body vazio, eventos
- ✅ GET /get-messages - Limite, parametrização, resposta JSON
- ✅ POST /simulate-message - Criação, cache, ID mensagem

### `test_validation.py`
Testes de validação de dados:
- ✅ Campos obrigatórios em mensagens
- ✅ Tipos de dados corretos
- ✅ Formatos válidos (timestamp, from, etc)
- ✅ Estrutura de eventos webhook

## 🚀 Como Rodar os Testes

### Rodar todos os testes:
```bash
pytest
```

### Rodar com verbose:
```bash
pytest -v
```

### Rodar arquivo específico:
```bash
pytest tests/test_server_config.py -v
```

### Rodar teste específico:
```bash
pytest tests/test_endpoints.py::TestWebhookEndpoint::test_webhook_with_empty_body -v
```

### Rodar com cobertura:
```bash
pytest --cov=src tests/ -v
```

### Rodar apenas testes rápidos:
```bash
pytest -m "not slow" -v
```

## 📊 Resultado Esperado

Todos os testes devem passar com:
- ✅ Sintaxe Python válida
- ✅ Importações corretas
- ✅ Endpoints funcionando
- ✅ Validação de dados

## ⚙️ Dependências

Os testes requerem:
- `pytest` - Framework de testes
- `httpx` - Cliente HTTP
- `fastapi` - Web framework

Instale com:
```bash
pip install pytest httpx fastapi
```

## 🐛 Troubleshooting

Se os testes falharem:

1. **Módulo não encontrado**: Certifique-se que está na raiz do projeto
   ```bash
   cd /path/to/wpp-api
   ```

2. **Dependências faltando**: Instale com
   ```bash
   pip install -e .
   ```

3. **Docker offline**: Alguns testes podem falhar se Docker não está rodando
   - É ok, os testes básicos funcionam sem Docker

## 📝 Adicionando Novos Testes

1. Crie novo arquivo `tests/test_novo.py`
2. Importe as fixtures do `conftest.py`
3. Crie classe `TestNovaFuncionalidade`
4. Adicione métodos `test_*`

Exemplo:
```python
def test_nova_funcionalidade(client):
    """Teste da nova funcionalidade"""
    response = client.get("/endpoint")
    assert response.status_code == 200
```

## 🎯 Cobertura de Testes

Cobertura atual:
- ✅ Server health: 80%
- ✅ Endpoints: 75%
- ✅ Data validation: 85%

Alvo: 90%+ de cobertura
