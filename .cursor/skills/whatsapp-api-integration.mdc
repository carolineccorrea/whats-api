# Habilidades de Integração WhatsApp API

## Contexto do Projeto
Este é um broker de API WhatsApp construído com:
- FastAPI para REST API
- WAHA (WhatsApp HTTP API) como serviço backend
- MongoDB para persistência de dados
- Redis para cache
- WebSocket para eventos em tempo real
- Docker para containerização

## Integração WAHA
- Mantenha separação entre camada API e cliente WAHA
- Use as interfaces de serviço existentes em domain/interfaces
- Siga os padrões estabelecidos em use_cases
- Implemente tratamento de erros adequado para respostas WAHA
- Trate indisponibilidade do serviço WAHA graciosamente

## Gerenciamento de Sessão
- Mantenha gerenciamento de sessão stateless quando possível
- Armazene estado de sessão no Redis para escalabilidade
- Implemente gerenciamento do ciclo de vida da sessão
- Trate lógica de reconexão de sessão
- Limpe sessões inativas

## Tratamento de Webhooks
- Garanta que handlers de webhook estejam registrados adequadamente
- Implemente processamento idempotente de webhooks
- Valide assinaturas de webhook
- Trate retentativas de webhook apropriadamente
- Registre eventos de webhook para debugging

## Processamento de Mensagens
- Use filas de mensagens para processamento async
- Implemente deduplicação de mensagens
- Trate status de entrega de mensagens
- Armazene histórico de mensagens no MongoDB
- Faça cache de mensagens recentes no Redis

## Recursos em Tempo Real
- Use WebSocket para atualizações em tempo real
- Implemente gerenciamento adequado de conexões
- Trate lógica de reconexão
- Transmita eventos para clientes conectados
- Implemente mensagens baseadas em salas quando necessário
