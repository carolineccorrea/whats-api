# Diretrizes de Arquitetura

> **Domínio**: architecture
> **Owner de**: clean-architecture-layers, dependency-flow, repository-pattern, layer-responsibilities, dto-pattern
> **Manifesto**: .cursor/manifest.yml

## Princípios de Clean Architecture
- Siga os princípios de Clean Architecture (domain, application, infrastructure, presentation)
- Mantenha a lógica de negócio nas camadas domain e application
- Use interfaces (protocols) para abstração de dependências
- Implemente o padrão repository para acesso a dados
- Use DTOs para transferência de dados entre camadas

## Gerenciamento de Dependências
- Siga padrões de injeção de dependência
- Dependências fluem para dentro (presentation → application → domain)
- Camada domain não tem dependências externas
- Infrastructure implementa interfaces do domain

## Responsabilidades das Camadas

### Camada Domain
- Entidades de negócio e value objects
- Regras de negócio e lógica de domínio
- Definições de interface (protocols)
- Exceções de domínio

### Camada Application
- Casos de uso e serviços de aplicação
- DTOs para transferência de dados
- Regras de negócio específicas da aplicação
- Orquestração de objetos de domínio

### Camada Infrastructure
- Adaptadores de serviços externos
- Repositórios de banco de dados
- Implementações de cache
- Integrações com terceiros

### Camada Presentation
- Controllers e rotas da API
- → Para modelos de request/response e validação, ver **fastapi-best-practices**
- → Para documentação da API, ver **fastapi-best-practices**
