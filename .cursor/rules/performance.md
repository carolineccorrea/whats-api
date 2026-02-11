---
description: Otimizações de performance, cache e operações assíncronas
globs:
  - "src/**/*.py"
alwaysApply: false
---

# Diretrizes de Performance

## Estratégias de Cache
- Use estratégias de cache quando apropriado (Redis, in-memory)
- Faça cache de computações caras
- Implemente estratégias de invalidação de cache
- Use TTL para dados sensíveis ao tempo
- Considere aquecimento de cache para dados críticos

## Otimização de Banco de Dados
- Otimize queries de banco de dados
- Use índices apropriadamente
- Evite problemas de N+1 queries
- Use paginação para grandes conjuntos de dados
- Implemente connection pooling

## Operações Assíncronas
- Considere operações async para tarefas I/O-bound
- Use async/await consistentemente
- Não misture código sync e async desnecessariamente
- Use asyncio adequadamente para operações concorrentes

## Serviços Externos
- Use connection pooling para serviços externos
- Implemente timeouts para todas as chamadas externas
- Use circuit breakers para serviços falhando
- Faça cache de respostas quando apropriado

## Rate Limiting
- Implemente rate limiting quando necessário
- Proteja contra abuso
- Use algoritmos de janela deslizante
- Forneça feedback claro sobre limites de taxa

## Gerenciamento de Recursos
- Feche conexões adequadamente
- Use context managers para recursos
- Implemente limpeza adequada
- Monitore uso de memória
