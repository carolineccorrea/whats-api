# Config

Esta pasta contém arquivos de configuração para deployment e containerização.

## Arquivos

- **`Dockerfile`** - Configuração para build da imagem Docker
- **`docker-compose.yml`** - Orquestração principal com Docker Compose
- **`docker-compose.memory.yml`** - Configuração otimizada para uso de memória

## Como usar

### Docker Build

```bash
# Build da imagem
docker build -f config/Dockerfile -t wpp-api .

# Run do container
docker run -p 8000:8000 wpp-api
```

### Docker Compose

```bash
# Iniciar serviços
docker-compose -f config/docker-compose.yml up -d

# Versão otimizada para memória
docker-compose -f config/docker-compose.memory.yml up -d

# Parar serviços
docker-compose -f config/docker-compose.yml down
```

## Configurações

### Dockerfile
- Base image Python 3.11+
- Instalação de dependências via pip
- Exposição da porta 8000
- Configuração de variáveis de ambiente

### Docker Compose
- API WhatsApp
- MongoDB (se configurado)
- WAHA service
- Volumes para persistência
- Networks para comunicação entre containers

### Variáveis de Ambiente

Certifique-se de configurar:
- `WAHA_URL`
- `WAHA_API_KEY` 
- `MONGODB_URL`
- `JWT_SECRET_KEY`