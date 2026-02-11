---
description: Diretrizes de segurança e proteção de dados sensíveis
globs:
  - "**/*.py"
  - "**/*.env*"
alwaysApply: true
---

# Diretrizes de Segurança

## Proteção de Dados Sensíveis
- Nunca faça commit de dados sensíveis (chaves, senhas, tokens)
- Use variáveis de ambiente para configuração
- Use arquivos .env para desenvolvimento local (nunca faça commit)
- Faça rotação de secrets regularmente

## Validação de Entrada
- Valide e sanitize todas as entradas de usuário
- Use modelos Pydantic para validação automática
- Implemente rate limiting em endpoints sensíveis
- Proteja contra SQL injection (use queries parametrizadas)
- Proteja contra ataques XSS

## Autenticação & Autorização
- Implemente autenticação e autorização adequadas
- Use tokens JWT para autenticação da API
- Valide tokens em todos os endpoints protegidos
- Implemente gerenciamento adequado de sessão
- Use bcrypt para hash de senhas

## Segurança da Comunicação
- Use protocolos de comunicação seguros (HTTPS, WSS)
- Force TLS/SSL em produção
- Valide certificados SSL
- Use conexões WebSocket seguras

## Tratamento de Erros
- Não exponha informações sensíveis em mensagens de erro
- Registre eventos de segurança para auditoria
- Implemente tratamento de erros adequado sem vazar detalhes internos
- Use mensagens de erro genéricas para falhas de autenticação
