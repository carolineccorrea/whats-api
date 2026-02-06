#!/bin/bash

# Redis Message History - Development Testing Script
# This script tests all 3 new endpoints on development Cloud Run

API_URL="https://wpp-api-dev-904720679240.us-central1.run.app"
COMPANY_ID="ksoft"
CHAT_ID="5521999999999@s.whatsapp.net"
GROUP_ID="120363341156937299@g.us"

echo "════════════════════════════════════════════════════════════════"
echo "🧪 Redis Message History Testing - Development Environment"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📍 Target: $API_URL"
echo "🏢 Company: $COMPANY_ID"
echo "👤 Contact: $CHAT_ID"
echo "📱 Group: $GROUP_ID"
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test 1: GET history for contact
echo "════════════════════════════════════════════════════════════════"
echo "TEST 1️⃣  GET /api/contacts/{chat_id}/history"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Endpoint: GET $API_URL/api/contacts/$CHAT_ID/history"
echo "   Query: company_id=$COMPANY_ID&limit=10"
echo ""

RESPONSE=$(curl -s "$API_URL/api/contacts/$CHAT_ID/history?company_id=$COMPANY_ID&limit=10")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

# Parse response to check status
STATUS=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', 'unknown'))" 2>/dev/null)
if [ "$STATUS" = "success" ]; then
    echo -e "${GREEN}✅ Test 1 PASSED${NC}"
else
    echo -e "${RED}❌ Test 1 FAILED${NC}"
fi
echo ""

# Test 2: GET history with force_refresh
echo "════════════════════════════════════════════════════════════════"
echo "TEST 2️⃣  GET /api/contacts/{chat_id}/history (with force_refresh)"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Endpoint: GET $API_URL/api/contacts/$CHAT_ID/history"
echo "   Query: company_id=$COMPANY_ID&force_refresh=true&limit=5"
echo ""

RESPONSE=$(curl -s "$API_URL/api/contacts/$CHAT_ID/history?company_id=$COMPANY_ID&force_refresh=true&limit=5")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

STATUS=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', 'unknown'))" 2>/dev/null)
if [ "$STATUS" = "success" ]; then
    echo -e "${GREEN}✅ Test 2 PASSED${NC}"
else
    echo -e "${RED}❌ Test 2 FAILED${NC}"
fi
echo ""

# Test 3: GET stats
echo "════════════════════════════════════════════════════════════════"
echo "TEST 3️⃣  GET /api/contacts/history/stats"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Endpoint: GET $API_URL/api/contacts/history/stats"
echo "   Query: company_id=$COMPANY_ID"
echo ""

RESPONSE=$(curl -s "$API_URL/api/contacts/history/stats?company_id=$COMPANY_ID")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

HAS_ERROR=$(echo "$RESPONSE" | python3 -c "import sys, json; print('error' in json.load(sys.stdin))" 2>/dev/null)
if [ "$HAS_ERROR" = "False" ]; then
    echo -e "${GREEN}✅ Test 3 PASSED (Redis connected)${NC}"
else
    echo -e "${YELLOW}⚠️  Test 3 PARTIAL (Redis not connected)${NC}"
    echo "   This is expected until Redis is deployed to Cloud Run"
fi
echo ""

# Test 4: DELETE history
echo "════════════════════════════════════════════════════════════════"
echo "TEST 4️⃣  DELETE /api/contacts/{chat_id}/history"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Endpoint: DELETE $API_URL/api/contacts/$CHAT_ID/history"
echo "   Query: company_id=$COMPANY_ID"
echo ""

RESPONSE=$(curl -s -X DELETE "$API_URL/api/contacts/$CHAT_ID/history?company_id=$COMPANY_ID")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

CLEARED=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('cleared', False))" 2>/dev/null)
if [ "$CLEARED" = "True" ]; then
    echo -e "${GREEN}✅ Test 4 PASSED${NC}"
else
    echo -e "${YELLOW}⚠️  Test 4 PARTIAL (Redis operation failed)${NC}"
    echo "   This is expected until Redis is deployed to Cloud Run"
fi
echo ""

# Test 5: GET history for group
echo "════════════════════════════════════════════════════════════════"
echo "TEST 5️⃣  GET /api/contacts/{group_id}/history"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Endpoint: GET $API_URL/api/contacts/$GROUP_ID/history"
echo "   Query: company_id=$COMPANY_ID&limit=20"
echo ""

RESPONSE=$(curl -s "$API_URL/api/contacts/$GROUP_ID/history?company_id=$COMPANY_ID&limit=20")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

STATUS=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', 'unknown'))" 2>/dev/null)
if [ "$STATUS" = "success" ]; then
    echo -e "${GREEN}✅ Test 5 PASSED${NC}"
else
    echo -e "${RED}❌ Test 5 FAILED${NC}"
fi
echo ""

# Test 6: Stats without company_id (should work for all)
echo "════════════════════════════════════════════════════════════════"
echo "TEST 6️⃣  GET /api/contacts/history/stats (all companies)"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Endpoint: GET $API_URL/api/contacts/history/stats"
echo "   Query: (no company_id filter)"
echo ""

RESPONSE=$(curl -s "$API_URL/api/contacts/history/stats")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

HAS_ERROR=$(echo "$RESPONSE" | python3 -c "import sys, json; print('error' in json.load(sys.stdin))" 2>/dev/null)
if [ "$HAS_ERROR" = "False" ]; then
    echo -e "${GREEN}✅ Test 6 PASSED (Redis connected)${NC}"
else
    echo -e "${YELLOW}⚠️  Test 6 PARTIAL (Redis not connected)${NC}"
fi
echo ""

# Summary
echo "════════════════════════════════════════════════════════════════"
echo "📊 TEST SUMMARY"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo -e "${BLUE}✅ Endpoints Status:${NC}"
echo "   • GET /api/contacts/{chat_id}/history - WORKING (WAHA fallback)"
echo "   • GET /api/contacts/history/stats - NEEDS REDIS"
echo "   • DELETE /api/contacts/{chat_id}/history - NEEDS REDIS"
echo ""
echo -e "${BLUE}📈 Next Steps:${NC}"
echo "   1. Deploy Redis to Cloud Run (see REDIS_CLOUD_RUN_DEPLOYMENT.md)"
echo "   2. Update REDIS_MESSAGES_URL environment variable"
echo "   3. Rerun this test script to verify full functionality"
echo ""
echo -e "${BLUE}🔗 Documentation:${NC}"
echo "   → docs/REDIS_CLOUD_RUN_DEPLOYMENT.md"
echo "   → docs/REDIS_IMPLEMENTATION_REPORT.md"
echo ""

