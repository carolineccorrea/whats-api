# Diretrizes de Performance

> **Domínio**: performance
> **Owner de**: cache-strategies, db-optimization, async-patterns, connection-pooling, rate-limiting, resource-cleanup
> **Manifesto**: .cursor/manifest.yml

## Estratégias de Cache (diretrizes de alto nível)
- Faça cache de computações caras
- Implemente estratégias de invalidação de cache
- Use TTL para dados sensíveis ao tempo
- Considere aquecimento de cache para dados críticos
- → Para implementação detalhada (Redis, in-memory, híbrido), ver skill **database-patterns**

## Otimização de Banco de Dados
- Otimize queries de banco de dados
- Use índices apropriadamente
- Evite problemas de N+1 queries
- Use paginação para grandes conjuntos de dados
- Implemente connection pooling

## Operações Assíncronas (OWNER)
- Considere operações async para tarefas I/O-bound
- Use async/await consistentemente
- Não misture código sync e async desnecessariamente
- Use asyncio adequadamente para operações concorrentes
- Use `asyncio.gather()` para operações independentes paralelas
- Prefira `async for` sobre loops síncronos com await interno

## Serviços Externos
- Use connection pooling para serviços externos
- Implemente timeouts para todas as chamadas externas
- Use circuit breakers para serviços falhando
- → Para tratamento de erros em serviços externos, ver skill **error-handling** (error-recovery)

## Rate Limiting (OWNER)
- Implemente rate limiting quando necessário
- Proteja contra abuso
- Use algoritmos de janela deslizante
- Forneça feedback claro sobre limites de taxa (HTTP 429)
- → Contexto de segurança do rate limiting, ver **security**

## Gerenciamento de Recursos
- Feche conexões adequadamente
- Use context managers para recursos
- Implemente limpeza adequada
- Monitore uso de memória
