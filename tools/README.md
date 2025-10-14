# Tools

Esta pasta contém ferramentas de desenvolvimento, debug e testes específicos.

## Arquivos

- **`debug_waha_picture.py`** - Ferramenta para debug de imagens do WAHA
- **`test_all_sorting_comprehensive.py`** - Testes abrangentes de ordenação
- **`test_sorting_direct.py`** - Testes diretos de ordenação
- **`websocket_listener.py`** - Listener para conexões WebSocket

## Como usar

Execute as ferramentas a partir da raiz do projeto:

```bash
# Debug de imagens
python tools/debug_waha_picture.py

# Testes de ordenação
python tools/test_sorting_direct.py
python tools/test_all_sorting_comprehensive.py

# Listener WebSocket
python tools/websocket_listener.py
```

## Propósito

Estas ferramentas são utilizadas para:
- Debug e troubleshooting
- Testes específicos de funcionalidades
- Monitoramento de conexões
- Validação de comportamentos específicos