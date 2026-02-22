# Diretrizes de Segurança

> **Domínio**: security
> **Owner de**: secrets-management, authentication, authorization, secure-communication, security-error-handling
> **Manifesto**: .cursor/manifest.yml

## Proteção de Dados Sensíveis (OWNER)
- Nunca faça commit de dados sensíveis (chaves, senhas, tokens)
- Use variáveis de ambiente para configuração
- Use arquivos .env para desenvolvimento local (nunca faça commit)
- Faça rotação de secrets regularmente
- Adicione padrões sensíveis ao .gitignore

## Validação de Entrada (perspectiva de segurança)
- Proteja contra SQL injection (use queries parametrizadas)
- Proteja contra ataques XSS
- Sanitize dados antes de persistir
- → Para implementação detalhada de validação (Pydantic, validators), ver **fastapi-best-practices** (owner: endpoint-validation)
- → Para rate limiting em endpoints sensíveis, ver **performance** (owner: rate-limiting)

## Autenticação & Autorização (OWNER)
- Implemente autenticação e autorização adequadas
- Use tokens JWT para autenticação da API
- Valide tokens em todos os endpoints protegidos
- Implemente gerenciamento adequado de sessão
- Use bcrypt para hash de senhas

## Segurança da Comunicação (OWNER)
- Use protocolos de comunicação seguros (HTTPS, WSS)
- Force TLS/SSL em produção
- Valide certificados SSL
- Use conexões WebSocket seguras

## Erros & Segurança (OWNER: security-error-handling)
- Não exponha informações sensíveis em mensagens de erro
- Registre eventos de segurança para auditoria
- Use mensagens de erro genéricas para falhas de autenticação
- → Para estratégias completas de tratamento de erros, ver skill **error-handling**
