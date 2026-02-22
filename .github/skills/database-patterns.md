# Padrões de Banco de Dados & Cache

> **Domínio**: database
> **Owner de**: mongodb-usage, repository-implementation, redis-cache, hybrid-cache, data-migration
> **Tipo**: Skill (conhecimento contextual)
> **Manifesto**: .cursor/manifest.yml

## Uso do MongoDB
- Use Motor para operações assíncronas do MongoDB
- Implemente connection pooling adequado
- Use transações para operações multi-documento
- Indexe campos consultados frequentemente
- Use aggregation pipeline para queries complexas

## Padrão Repository
- Implemente padrão repository para acesso a dados
- Defina interfaces de repository na camada domain
- Implemente repositories na camada infrastructure
- Use repositories em use cases, não diretamente em controllers
- Mantenha métodos de repository focados e atômicos
- → Para definição de interfaces na camada domain, ver rule **architecture**

## Cache Redis (OWNER: redis-cache)
- Use Redis para cache distribuído
- Implemente padrão cache-aside
- Use convenções adequadas de nomenclatura de chaves
- Defina valores TTL apropriados
- Trate cache misses graciosamente
- → Para estratégias de alto nível de cache, ver rule **performance**

## Cache Híbrido (OWNER: hybrid-cache)
- Combine cache em memória com Redis
- Use cache em memória para dados acessados frequentemente
- Retorne ao Redis para cenários distribuídos
- Implemente estratégias de invalidação de cache
- Monitore taxas de acerto de cache

## Migração de Dados
- Use migrations versionadas
- Teste migrations em staging primeiro
- Implemente estratégias de rollback
- Documente passos de migration
- Mantenha migrations idempotentes
