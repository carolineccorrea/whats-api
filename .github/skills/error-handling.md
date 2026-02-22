# Habilidades de Tratamento de Erros

> **Domínio**: error-handling
> **Owner de**: custom-exceptions, error-context, http-error-responses, edge-cases, error-recovery
> **Tipo**: Skill (conhecimento contextual)
> **Manifesto**: .cursor/manifest.yml

## Exceções Customizadas (OWNER)
- Crie classes de exceção customizadas em domain/errors.py
- Herde de exceções base apropriadas
- Inclua códigos de erro para tratamento do cliente
- Forneça mensagens de erro significativas
- Inclua contexto nos dados da exceção

## Contexto de Erro (OWNER)
- Registre erros com contexto apropriado
- Inclua ID de requisição para rastreamento
- Registre stack traces para debugging
- Inclua contexto de negócio relevante
- Não registre informações sensíveis
- → Para restrições de segurança em mensagens de erro, ver rule **security** (security-error-handling)

## Respostas de Erro HTTP (OWNER)
- Retorne códigos de status HTTP apropriados nas respostas da API
- Use HTTPException para erros de API
- Inclua detalhes do erro no corpo da resposta
- Forneça mensagens de erro acionáveis
- Documente respostas de erro na documentação da API
- → Para definição de status codes por tipo de operação, ver rule **fastapi-best-practices** (http-status-codes)

## Tratamento de Casos Extremos
- Trate casos extremos explicitamente
- Valide entradas nas fronteiras
- Verifique valores null/None
- Trate coleções vazias apropriadamente
- Valide regras de negócio

## Recuperação de Erros (OWNER)
- Implemente lógica de retry para falhas transitórias
- Use circuit breakers para serviços externos
- Forneça mecanismos de fallback
- Trate falhas parciais graciosamente
- Registre tentativas de recuperação
- → Para timeout e connection pooling, ver rule **performance** (connection-pooling)
