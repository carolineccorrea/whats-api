#!/bin/bash

# Script de teste da rota GET /api/chats/with-messages
# Use após fazer o deploy/restart da aplicação

API_URL="https://wpp-api-dev-904720679240.us-central1.run.app"

echo "🚀 TESTANDO ROTA: GET /api/chats/with-messages"
echo "=================================================="

# Teste 1: Padrão
echo -e "\n[TEST 1] Default (20 chats, 5 msgs, smart sort)"
echo "URL: $API_URL/api/chats/with-messages"
curl -s "$API_URL/api/chats/with-messages" | jq '.data | length, .[0]'

# Teste 2: Com message_count customizado
echo -e "\n[TEST 2] message_count=10"
echo "URL: $API_URL/api/chats/with-messages?message_count=10"
curl -s "$API_URL/api/chats/with-messages?message_count=10" | jq '.pagination.message_count_per_chat, .data[0].lastMessages | length'

# Teste 3: Paginação
echo -e "\n[TEST 3] Pagination (page=0, page_size=15)"
echo "URL: $API_URL/api/chats/with-messages?page=0&page_size=15"
curl -s "$API_URL/api/chats/with-messages?page=0&page_size=15" | jq '.pagination'

# Teste 4: Sort by unread
echo -e "\n[TEST 4] Sort by UNREAD"
echo "URL: $API_URL/api/chats/with-messages?sort_by=unread&order=desc"
curl -s "$API_URL/api/chats/with-messages?sort_by=unread&order=desc" | jq '.data[0].chat | {name, unreadCount}'

# Teste 5: Sort by timestamp
echo -e "\n[TEST 5] Sort by TIMESTAMP (recent)"
echo "URL: $API_URL/api/chats/with-messages?sort_by=timestamp&message_count=3"
curl -s "$API_URL/api/chats/with-messages?sort_by=timestamp&message_count=3" | jq '.data[0] | {chat: .chat.name, msgs: (.lastMessages | length)}'

echo -e "\n✅ TESTES COMPLETOS"
echo "=================================================="
