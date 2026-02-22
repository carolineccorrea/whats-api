# Melhores Práticas FastAPI

> **Domínio**: fastapi
> **Owner de**: http-status-codes, pydantic-request-response, depends-injection, api-documentation, endpoint-validation
> **Manifesto**: .cursor/manifest.yml

## Padrões HTTP
- Use códigos de status HTTP apropriados
- 200 para requisições GET bem-sucedidas
- 201 para POST bem-sucedido (criação)
- 204 para DELETE bem-sucedido
- 400 para erros de validação
- 401 para erros de autenticação
- 403 para erros de autorização
- 404 para não encontrado
- 500 para erros de servidor

## Modelos de Request/Response
- Implemente modelos de request/response com Pydantic
- Use Field() para validação e documentação
- Defina modelos separados para requests e responses
- Use exemplos nas definições dos modelos

## Tratamento de Erros na API
- Use HTTPException para mapear erros de domínio para HTTP
- Mapeie status codes conforme seção "Padrões HTTP" acima
- → Para estratégias completas de tratamento de erros (exceções customizadas, contexto, recuperação), ver skill **error-handling**

## Injeção de Dependência
- Use injeção de dependência para serviços
- Defina dependências com Depends()
- Reutilize dependências comuns
- Implemente gerenciamento adequado do ciclo de vida

## Documentação da API
- Documente endpoints com descrições claras e exemplos
- Use tags para agrupar endpoints relacionados
- Adicione modelos de response para todos os endpoints
- Inclua respostas de erro na documentação

## Validação de Entrada (OWNER)
- Implemente validação adequada para todas as entradas
- Use validadores Pydantic para regras complexas
- Valide na fronteira da API
- Retorne mensagens de erro de validação claras
- Sanitize inputs para prevenir injection (contexto de segurança → ver **security**)
