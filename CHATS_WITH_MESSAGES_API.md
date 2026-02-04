# 📱 API: Chats com Mensagens (Paginado)

## 🎯 Visão Geral

Nova rota otimizada que combina **chats + últimas mensagens** com **paginação inteligente**.

- ✅ Carregamento paralelo de mensagens (muito rápido)
- ✅ Paginação para menos overhead
- ✅ Query params customizáveis
- ✅ Cache inteligente

---

## 📍 Endpoint

```
GET /api/chats/with-messages
```

---

## 🔧 Query Parameters

| Parâmetro | Tipo | Padrão | Range | Descrição |
|-----------|------|--------|-------|-----------|
| `page` | int | 0 | ≥0 | Página (0-based) |
| `page_size` | int | 20 | 1-100 | Chats por página |
| `sort_by` | str | "smart" | - | smart, timestamp, unread, name, pinned |
| `order` | str | "desc" | asc/desc | Direção de ordenação |
| `message_count` | int | 5 | 1-50 | **Últimas mensagens por chat** |

---

## 💻 Exemplos de Uso

### 1️⃣ **Padrão (Recomendado)**
```bash
curl "https://seu-api.com/api/chats/with-messages"
```

**Retorna:** 20 chats (página 0) + 5 últimas msgs cada, ordenados por smart

---

### 2️⃣ **Com 10 Últimas Mensagens**
```bash
curl "https://seu-api.com/api/chats/with-messages?message_count=10"
```

---

### 3️⃣ **Página 2, 15 Chats por Página, 3 Mensagens**
```bash
curl "https://seu-api.com/api/chats/with-messages?page=1&page_size=15&message_count=3"
```

---

### 4️⃣ **Chats Mais Recentes com 7 Mensagens**
```bash
curl "https://seu-api.com/api/chats/with-messages?sort_by=timestamp&message_count=7"
```

---

### 5️⃣ **Chats com Mais Não Lidos**
```bash
curl "https://seu-api.com/api/chats/with-messages?sort_by=unread&order=desc&message_count=5"
```

---

### 6️⃣ **Todos os Chats Fixados com 10 Mensagens**
```bash
curl "https://seu-api.com/api/chats/with-messages?sort_by=pinned&message_count=10"
```

---

### 7️⃣ **Chats Alfabéticos (A→Z)**
```bash
curl "https://seu-api.com/api/chats/with-messages?sort_by=name&order=asc&message_count=5"
```

---

## 📤 Resposta (Exemplo)

```json
{
  "status": "success",
  "data": [
    {
      "chat": {
        "id": "5521990760676@s.whatsapp.net",
        "name": "João",
        "isGroup": false,
        "unreadCount": 2,
        "timestamp": 1734890123,
        "archived": false,
        "pinned": false,
        "isMuted": false,
        "lastMessage": {
          "body": "Tudo certo!",
          "timestamp": 1734890123,
          "fromMe": false,
          "hasMedia": false,
          "type": "chat"
        }
      },
      "lastMessages": [
        {
          "body": "Oi, tudo bem?",
          "timestamp": 1734890100,
          "fromMe": false,
          "hasMedia": false,
          "type": "chat"
        },
        {
          "body": "Sim! E aí?",
          "timestamp": 1734890105,
          "fromMe": true,
          "hasMedia": false,
          "type": "chat"
        },
        {
          "body": "Tudo certo!",
          "timestamp": 1734890123,
          "fromMe": false,
          "hasMedia": false,
          "type": "chat"
        }
      ]
    },
    {
      "chat": {
        "id": "120363420607238785@g.us",
        "name": "Clube Kotas #11",
        "isGroup": true,
        "unreadCount": 0,
        "timestamp": 1734889000,
        "archived": false,
        "pinned": false,
        "isMuted": false,
        "lastMessage": {
          "body": "Mensagem do grupo",
          "timestamp": 1734889000,
          "fromMe": false,
          "hasMedia": false,
          "type": "chat"
        }
      },
      "lastMessages": [
        {
          "body": "Alguém ai?",
          "timestamp": 1734888950,
          "fromMe": false,
          "hasMedia": false,
          "type": "chat"
        },
        {
          "body": "Presente",
          "timestamp": 1734888960,
          "fromMe": true,
          "hasMedia": false,
          "type": "chat"
        },
        {
          "body": "Mensagem do grupo",
          "timestamp": 1734889000,
          "fromMe": false,
          "hasMedia": false,
          "type": "chat"
        }
      ]
    }
  ],
  "pagination": {
    "page": 0,
    "page_size": 20,
    "total_chats": 227,
    "total_pages": 12,
    "has_next": true,
    "has_previous": false,
    "message_count_per_chat": 5
  },
  "sort_by": "smart",
  "order": "desc"
}
```

---

## 🔍 Campos Importantes

### Chat Object
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | string | ID único do chat |
| `name` | string | Nome do contato ou grupo |
| `isGroup` | bool | É um grupo? |
| `unreadCount` | int | Mensagens não lidas |
| `timestamp` | int | Última atividade (Unix timestamp) |
| `pinned` | bool | Chat fixado? |
| `archived` | bool | Chat arquivado? |
| `isMuted` | bool | Chat silenciado? |

### Message Object
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `body` | string | Conteúdo da mensagem |
| `timestamp` | int | Hora da mensagem (Unix) |
| `fromMe` | bool | Enviada por você? |
| `hasMedia` | bool | Tem anexos? |
| `type` | string | Tipo: chat, image, video, etc |

### Pagination
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `page` | int | Página atual |
| `page_size` | int | Itens por página |
| `total_chats` | int | Total de chats |
| `total_pages` | int | Total de páginas |
| `has_next` | bool | Tem próxima página? |
| `has_previous` | bool | Tem página anterior? |
| `message_count_per_chat` | int | Mensagens retornadas por chat |

---

## 🚀 Scroll Infinito (Frontend)

```typescript
// Pseudo-código para scroll infinito
let currentPage = 0;

async function loadMoreChats() {
  const response = await fetch(`/api/chats/with-messages?page=${currentPage}&page_size=20&message_count=5`);
  const data = await response.json();
  
  // Adicionar chats à lista
  chats.push(...data.data);
  
  // Se há próxima página
  if (data.pagination.has_next) {
    currentPage++;
  }
}

// Chamar quando scroll llega ao fundo
window.addEventListener('scroll', () => {
  if (window.innerHeight + window.scrollY >= document.body.offsetHeight) {
    loadMoreChats();
  }
});
```

---

## ⚡ Performance

| Métrica | Valor |
|---------|-------|
| Chats por página | 20 (customizável 1-100) |
| Mensagens por chat | 5 (customizável 1-50) |
| Carregamento paralelo | ✅ Sim (asyncio.gather) |
| Cache TTL | 60s |
| Timeout por requisição | 5s (mensagens), 10s (chats) |
| Retry automático | ✅ Sim (2-3 tentativas) |

---

## 📝 Casos de Uso

1. **Dashboard Principal**
   ```
   ?page=0&page_size=20&sort_by=smart&message_count=3
   ```
   - Mostra 20 chats prioritários com preview das últimas 3 msgs

2. **Busca de Urgentes**
   ```
   ?sort_by=unread&order=desc&message_count=10
   ```
   - Chats com mais mensagens não lidas, histórico detalhado

3. **Historiador de Chats**
   ```
   ?page=N&page_size=50&sort_by=timestamp&message_count=10
   ```
   - Navegação completa pelo histórico com contexto

4. **Mobile (Otimizado)**
   ```
   ?page=0&page_size=10&sort_by=smart&message_count=2
   ```
   - Poucas mensagens, tamanho reduzido

---

## ✅ Checklist de Integração

- [ ] Endpoint testado com curl
- [ ] Paginação funcionando
- [ ] Query params `message_count` ajustáveis
- [ ] Cache funcionando (observar logs)
- [ ] Frontend implementado para scroll infinito
- [ ] Tratamento de erro quando não há mais páginas
- [ ] Debounce de requisições no scroll

---

## 🔗 Rotas Relacionadas

- `GET /api/chats` - Lista simples de chats
- `GET /api/chats/{chatId}/messages` - Todas as mensagens de um chat
- `POST /api/chats/{chatId}/send` - Enviar mensagem
- `GET /api/contacts/all` - Listar contatos

---

## 🐛 Troubleshooting

**P: Por que algumas mensagens aparecem como `null`?**
R: Se `message_count=0` ou erro na sincronização. Tente aumentar para `message_count=5`.

**P: Scroll infinito não funciona?**
R: Checar se `has_next` é `true` antes de chamar próxima página.

**P: Muita latência no carregamento?**
R: Reduzir `page_size` (ex: 15) ou `message_count` (ex: 3).

**P: Cache não está atualizando?**
R: Cache TTL é 60s. Esperar ou fazer restart do backend.
