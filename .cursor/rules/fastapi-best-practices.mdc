---
description: Melhores práticas para desenvolvimento com FastAPI
globs:
  - "src/presentation/**/*.py"
  - "src/main.py"
alwaysApply: true
---

# Melhores Práticas FastAPI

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

## Tratamento de Erros
- Adicione tratamento de erros adequado com HTTPException
- Forneça mensagens de erro significativas
- Inclua códigos de erro para tratamento do cliente
- Registre erros com contexto apropriado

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

## Validação de Entrada
- Implemente validação adequada para todas as entradas
- Use validadores Pydantic para regras complexas
- Valide na fronteira da API
- Retorne mensagens de erro de validação claras
