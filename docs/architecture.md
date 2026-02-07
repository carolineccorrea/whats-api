# Arquitetura do Sistema

## Visão Geral

Este projeto segue os princípios de **Clean Architecture** com separação clara de responsabilidades entre as camadas.

## Estrutura de Camadas

### Domain (Domínio)
- **Localização**: `src/domain/`
- **Responsabilidade**: Lógica de negócio pura, entidades e interfaces
- **Dependências**: Nenhuma (camada mais interna)

**Componentes**:
- `entities/`: Entidades de negócio (Chat, User)
- `interfaces/`: Contratos/Protocolos para serviços
- `models.py`: Modelos de dados do domínio
- `errors.py`: Exceções de domínio customizadas

### Application (Aplicação)
- **Localização**: `src/application/`
- **Responsabilidade**: Casos de uso e orquestração
- **Dependências**: Domain

**Componentes**:
- `use_cases/`: Implementação dos casos de uso
- `dtos/`: Data Transfer Objects

### Infrastructure (Infraestrutura)
- **Localização**: `src/infrastructure/`
- **Responsabilidade**: Implementações concretas e integrações
- **Dependências**: Domain, Application

**Componentes**:
- `adapters/`: Clientes HTTP, WAHA, Session API
- `cache/`: Implementação de cache (Redis)
- `database/`: Repositórios e conexão com MongoDB
- `services/`: Serviços auxiliares
- `websocket/`: Gerenciamento de WebSocket

### Presentation (Apresentação)
- **Localização**: `src/presentation/`
- **Responsabilidade**: API REST, controllers e middlewares
- **Dependências**: Application

**Componentes**:
- `controllers/`: Endpoints da API FastAPI
- `middleware/`: Autenticação, logs, tratamento de erros

## Fluxo de Dependências

```
Presentation → Application → Domain ← Infrastructure
                                ↑
                                └── implementa interfaces
```

## Tecnologias Principais

- **FastAPI**: Framework web assíncrono
- **WAHA**: Backend WhatsApp HTTP API
- **MongoDB**: Banco de dados NoSQL (via Motor)
- **Redis**: Cache distribuído (Upstash)
- **WebSocket**: Comunicação em tempo real
- **Docker**: Containerização

## Padrões de Design

- **Repository Pattern**: Acesso a dados abstraído
- **Dependency Injection**: Gerenciamento de dependências
- **DTO Pattern**: Transferência de dados entre camadas
- **Adapter Pattern**: Integração com serviços externos
