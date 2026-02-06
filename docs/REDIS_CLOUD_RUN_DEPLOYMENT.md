# Redis Message History - Cloud Run Deployment Guide

## 🔴 Current Issue

The endpoints are registered and working on Cloud Run, but Redis connection fails:
- **Error**: `Error 111 connecting to localhost:6380. Connection refused`
- **Root Cause**: `redis-messages` service is not deployed on Cloud Run
- **Impact**: 
  - ✅ GET /api/contacts/{chat_id}/history works (WAHA fallback)
  - ❌ DELETE /api/contacts/{chat_id}/history fails (needs Redis)
  - ❌ GET /api/contacts/history/stats fails (needs Redis)

---

## 📋 Deployment Options

### Option 1: Google Cloud Memorystore (Recommended for Production)

**Pros:**
- Fully managed Redis service
- High availability & automatic backups
- Easy to integrate with Cloud Run
- Best for production

**Steps:**
1. Create Memorystore Redis instance:
```bash
gcloud redis instances create redis-messages-prod \
  --size=1 \
  --region=us-central1 \
  --redis-version=7.0 \
  --project=wpp-tech
```

2. Get the IP address:
```bash
gcloud redis instances describe redis-messages-prod \
  --region=us-central1 \
  --project=wpp-tech \
  --format='value(host)'
```

3. Update Cloud Run environment variable:
```bash
gcloud run services update wpp-api \
  --region=us-central1 \
  --project=wpp-tech \
  --set-env-vars "REDIS_MESSAGES_URL=redis://<IP>:6379"
```

4. Ensure VPC connectivity (Cloud Run must be in same VPC as Memorystore)

---

### Option 2: Redis in Cloud Run Container (Simple Development)

**Pros:**
- No additional infrastructure
- Works immediately
- Good for development/staging

**Steps:**

1. Update `docker-compose.yml` to include redis in main container or as sidecar
2. Modify Cloud Run build to include Redis in the same container
3. Start Redis in the entrypoint:
```bash
# In Dockerfile.api
RUN apk add redis
COPY docker/redis-entrypoint.sh /
RUN chmod +x /redis-entrypoint.sh
ENTRYPOINT ["/redis-entrypoint.sh"]
```

4. Create `docker/redis-entrypoint.sh`:
```bash
#!/bin/sh
# Start Redis in background
redis-server --port 6380 --appendonly yes &
# Start API
exec python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

---

### Option 3: Redis as Separate Cloud Run Container (Production-Ready)

**Pros:**
- Scalable
- Easy to manage
- Follows microservices pattern

**Steps:**

1. Create `Dockerfile.redis`:
```dockerfile
FROM redis:7-alpine
RUN mkdir -p /data
VOLUME /data
EXPOSE 6380
CMD ["redis-server", "--port", "6380", "--appendonly", "yes", "--dir", "/data"]
```

2. Deploy Redis to Cloud Run:
```bash
gcloud run deploy redis-messages \
  --region=us-central1 \
  --project=wpp-tech \
  --source . \
  --dockerfile docker/Dockerfile.redis \
  --memory=512Mi \
  --cpu=1 \
  --port=6380 \
  --no-allow-unauthenticated
```

3. Configure networking between services:
```bash
gcloud run services update wpp-api \
  --region=us-central1 \
  --project=wpp-tech \
  --set-env-vars "REDIS_MESSAGES_URL=redis://redis-messages:6380"
```

---

## 🧪 Testing Each Endpoint

After deploying Redis, test the endpoints:

### 1. GET History (works with/without Redis)
```bash
curl -s "https://wpp-api-dev-904720679240.us-central1.run.app/api/contacts/5521999999999@s.whatsapp.net/history?company_id=ksoft&limit=10" \
  | jq '.'
```

Expected response:
```json
{
  "status": "success",
  "chat_id": "5521999999999@s.whatsapp.net",
  "messages": [],
  "source": "waha",
  "stats": {
    "total": 0,
    "received": 0,
    "sent": 0,
    "with_media": 0,
    "limit_requested": 10,
    "cached_count": 0
  },
  "last_message": null
}
```

### 2. GET Stats (requires Redis)
```bash
curl -s "https://wpp-api-dev-904720679240.us-central1.run.app/api/contacts/history/stats?company_id=ksoft" \
  | jq '.'
```

Expected response (when Redis is connected):
```json
{
  "status": "success",
  "contacts_cached": 0,
  "total_messages_cached": 0,
  "redis_memory": "0.00 MB",
  "operations": {
    "messages_saved": 0,
    "messages_retrieved": 0,
    "messages_deleted": 0,
    "errors": 0
  }
}
```

### 3. DELETE History (requires Redis)
```bash
curl -X DELETE "https://wpp-api-dev-904720679240.us-central1.run.app/api/contacts/5521999999999@s.whatsapp.net/history?company_id=ksoft" \
  | jq '.'
```

Expected response:
```json
{
  "status": "success",
  "chat_id": "5521999999999@s.whatsapp.net",
  "cleared": true
}
```

---

## 🔄 Full Integration Test Flow

1. **Send a message** via WhatsApp (triggers webhook)
2. **Wait 2 seconds** for webhook processing
3. **GET /history** - should return the message from Redis cache
4. **GET /stats** - should show 1 message cached
5. **Send 5 more messages** 
6. **GET /history?limit=3** - should return last 3 messages
7. **DELETE /history** - clears the contact's cache
8. **GET /history** - should fallback to WAHA (will be empty now)

---

## 🚨 Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| `Error 111 connecting to localhost:6380` | Redis service not running | Deploy Redis first |
| `Connection refused on localhost:6379` | Main Redis not configured | Check REDIS_URL env var |
| Empty messages in GET /history | No messages sent yet | Send WhatsApp message to trigger webhook |
| Messages in cache but not in history | Webhook not saving to Redis | Check webhook_event_handler.py logs |
| `READONLY You can't write against a read-only replica` | Redis in read-only mode | Check Redis instance health |

---

## 📊 Current Status

**Implementation:** ✅ COMPLETE
- ✅ Code deployed to Cloud Run
- ✅ 3 endpoints registered and responding
- ✅ GET history works (WAHA fallback)
- ✅ Local unit tests pass (7/7)

**Infrastructure:** ⚠️ PENDING
- ❌ Redis not running on Cloud Run
- ❌ REDIS_MESSAGES_URL points to localhost:6380 (doesn't exist)
- ⚠️ Need to deploy Redis instance

**Next Action:**
Choose deployment option above and execute setup steps.

---

## 🔗 Related Files

- [src/config.py](../src/config.py) - Configuration
- [src/infrastructure/cache/message_history_cache.py](../src/infrastructure/cache/message_history_cache.py) - Redis operations
- [src/presentation/controllers/chat_controller.py](../src/presentation/controllers/chat_controller.py) - Endpoints
- [docker-compose.yml](../docker-compose.yml) - Local Redis setup
- [Dockerfile](../Dockerfile) - API container

---

## 📈 Monitoring

After Redis is deployed, monitor with:

```bash
# Watch Redis memory
watch 'curl -s "https://wpp-api-dev-904720679240.us-central1.run.app/api/contacts/history/stats?company_id=ksoft" | jq ".redis_memory"'

# Check operations
curl -s "https://wpp-api-dev-904720679240.us-central1.run.app/api/contacts/history/stats?company_id=ksoft" | jq ".operations"
```

---

**Last Updated:** $(date)
**Implementation Status:** Production-Ready (awaiting Redis deployment)
