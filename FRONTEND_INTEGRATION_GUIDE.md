# Redis Message History - Frontend Integration Guide (React/Next.js)

## 📋 3 Novos Endpoints

### 1️⃣ GET /api/contacts/{chat_id}/history
**Retrieve conversation history for a contact**

```
GET /api/contacts/{chat_id}/history?company_id=ksoft&limit=30&force_refresh=false
```

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `chat_id` | string | ✅ Yes | - | URL path parameter (e.g., `5521999999999@s.whatsapp.net`) |
| `company_id` | string | ✅ Yes | - | Query parameter for multi-tenant isolation |
| `session` | string | ❌ No | "default" | WhatsApp session name |
| `limit` | number | ❌ No | 30 | Messages to retrieve (1-50) |
| `force_refresh` | boolean | ❌ No | false | Bypass cache, fetch from WAHA |

**Response:**
```json
{
  "status": "success",
  "chat_id": "5521999999999@s.whatsapp.net",
  "messages": [
    {
      "id": "wam_xxx",
      "body": "Message content",
      "timestamp": 1234567890,
      "from_me": false,
      "sender_name": "John",
      "has_media": false
    }
  ],
  "source": "redis",  // or "waha" if cache miss
  "stats": {
    "total": 5,
    "received": 3,
    "sent": 2,
    "with_media": 1,
    "limit_requested": 30,
    "cached_count": 5
  },
  "last_message": {
    "id": "wam_xxx",
    "body": "Last message",
    "timestamp": 1234567890,
    "from_me": false
  }
}
```

**Use Cases:**
- Load conversation on chat open
- Infinite scroll pagination (load more messages)
- Show "cached" badge when `source: "redis"`
- Detect fast loads (~1ms) vs slow loads (~500-2000ms)

---

### 2️⃣ DELETE /api/contacts/{chat_id}/history
**Clear conversation history for a specific contact**

```
DELETE /api/contacts/{chat_id}/history?company_id=ksoft
```

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `chat_id` | string | ✅ Yes | - | URL path parameter |
| `company_id` | string | ✅ Yes | - | Query parameter |

**Response:**
```json
{
  "status": "success",
  "chat_id": "5521999999999@s.whatsapp.net",
  "cleared": true
}
```

**Use Cases:**
- "Clear history" button in chat settings
- Privacy/cleanup action
- Confirm before executing (show modal)
- Show success toast notification

---

### 3️⃣ GET /api/contacts/history/stats
**Get cache statistics for company**

```
GET /api/contacts/history/stats?company_id=ksoft
```

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `company_id` | string | ❌ No | - | Filter by company; if empty shows all |

**Response:**
```json
{
  "status": "success",
  "contacts_cached": 15,
  "total_messages_cached": 287,
  "redis_memory": "1.2 MB",
  "operations": {
    "messages_saved": 500,
    "messages_retrieved": 1200,
    "cache_hits": 1100,
    "cache_misses": 100,
    "trims": 25
  }
}
```

**Use Cases:**
- Admin dashboard statistics
- Cache performance metrics
- Storage usage monitoring
- Hit rate analytics

---

## 🎯 Frontend Best Practices

### 1. Data Fetching & Caching

**DON'T:**
- Fetch history on every component render
- Ignore the `source` field (cache vs live)
- Fetch with low `limit` values repeatedly

**DO:**
- Use React Query or SWR for client-side caching
- Store messages in component state/store
- Implement infinite scroll with pagination
- Fetch with `limit=30` and append to existing messages
- Show loading state during first fetch

**Pattern:**
- First visit: Fetch from cache (fast, ~1ms)
- If empty: Fallback shows WAHA badge (slower, ~500-2000ms)
- Subsequent visits: Cache serves instantly
- User can force refresh if needed

---

### 2. Performance Considerations

**Latency Management:**
- **Fast path (Redis):** ~1ms - no spinner needed
- **Slow path (WAHA):** ~500-2000ms - show loading
- Use timeout to detect network issues (>5s)

**Message Limits:**
- Don't request more than 50 messages (API limit)
- Don't request less than 5 (inefficient)
- Sweet spot: 20-30 messages per fetch

**Infinite Scroll:**
- Load next batch when user scrolls up (old messages)
- Query `?limit=20&force_refresh=false` for better perf
- Cache results locally to avoid re-fetching

---

### 3. Error Handling

**Expected Errors:**
- 404: Chat ID not found
- 400: Invalid company_id or parameters
- 500: Server error (try again)
- Timeout: Network issue

**Handling:**
- Show user-friendly error message
- Retry button with exponential backoff
- Don't crash the app on error
- Log error for debugging
- Fall back to empty state gracefully

---

### 4. Real-time Updates (Webhook Integration)

**Pattern:**
- Webhook sends new message to API
- Message auto-saves to Redis
- Frontend should poll or use WebSocket to detect new messages
- When new message detected: append to current conversation
- Don't refetch entire history (inefficient)

**Optimization:**
- Use `force_refresh=true` only manually
- Trust webhook for real-time updates
- Use polling interval: 2-5 seconds
- Or implement WebSocket for instant updates

---

### 5. Multi-tenant Handling

**IMPORTANT:**
- Always pass `company_id` in query
- Store company_id in auth context/Redux
- Don't expose other companies' data
- Filter by company_id at all times

**Pattern:**
- Get company_id from user context
- Pass to every endpoint call
- Validate at component level
- Show appropriate error if missing

---

### 6. UI/UX Patterns

**Message List:**
- Display sender name when available
- Show timestamp (human-readable format)
- Highlight sent vs received messages
- Show media indicator if `has_media: true`
- Display message count in header

**Loading State:**
- Show skeleton loaders for first fetch
- Don't block entire conversation view
- Show spinner only if >1s wait
- Cancel requests if user navigates away

**Cache Badge:**
- Show subtle badge when `source: "redis"`
- Indicate "Cached - loaded from local memory"
- No badge for `source: "waha"`

**Clear History:**
- Confirm with modal before clearing
- Show success toast after delete
- Reload conversation after clear
- Show fallback message (no history)

---

### 7. Stats & Monitoring (Admin Panel)

**Dashboard:**
- Display `contacts_cached` count
- Show `total_messages_cached` total
- Monitor `redis_memory` usage
- Track cache hit rate: `(cache_hits / (cache_hits + cache_misses)) * 100`
- Alert if memory > 80% capacity

**Refresh:**
- Poll stats endpoint every 5-10 seconds
- Or subscribe to admin WebSocket
- Show real-time cache statistics

---

### 8. Request Optimization

**Batch Requests:**
- Don't fetch history for every contact on page load
- Load only for active conversation
- Prefetch next 2-3 contacts if possible
- Cancel prefetch if user navigates away

**Query Parameters:**
- Use same `limit` consistently (e.g., always 30)
- Only use `force_refresh=true` on manual refresh
- Keep `session` parameter if multiple sessions
- Validate company_id before sending

---

### 9. Offline & Network Issues

**Handling:**
- Check internet connection before fetch
- Show "No connection" message gracefully
- Implement retry logic with backoff
- Store last fetched messages locally
- Show stale data with "offline" indicator

**Timeout Strategy:**
- Set timeout to 5 seconds
- Show helpful error message
- Offer "Try again" button
- Don't block UI

---

### 10. Security Considerations

**Never:**
- Store company_id or user data in localStorage
- Expose API URLs in frontend code
- Allow direct API calls without auth
- Pass sensitive data in URL params
- Bypass company_id validation

**Always:**
- Use authentication header for all requests
- Validate company_id matches user's company
- Use HTTPS only (already done in Cloud Run)
- Sanitize message display (XSS prevention)
- Handle CORS properly

---

## 📱 Component Structure Example (Concepts Only)

```
ChatView Component
├─ useHistory Hook
│  ├─ Fetch from GET /history on mount
│  ├─ Handle loading/error states
│  └─ Detect cache vs live
├─ MessageList Component
│  ├─ Display messages from useHistory
│  ├─ Format timestamps
│  └─ Show sender info
├─ InfiniteScroll Component
│  ├─ Load more on scroll up
│  └─ Detect end of history
└─ ChatActions
   ├─ Refresh button (force_refresh=true)
   ├─ Clear history button
   └─ Settings button
```

**Key Patterns:**
- Separate data fetching into custom hooks
- Use loading/error/success states
- Handle pagination with offset/limit
- Show cache indicators
- Implement optimistic updates
- Debounce rapid requests

---

## 🔄 Data Flow

```
User opens chat
    ↓
useHistory hook fires
    ↓
Check local cache (React Query/SWR)
    ↓
If cached: Return instantly (1ms)
    ↓
If empty: Fetch from API
    ↓
GET /api/contacts/{id}/history?company_id=X&limit=30
    ↓
Response includes source: "redis" or "waha"
    ↓
Show messages with badge if source=="redis"
    ↓
Store in local cache for next visit
    ↓
User scrolls up (infinite scroll)
    ↓
Fetch next batch: limit=20
    ↓
Append to existing messages
    ↓
Show "end of history" when no more messages
```

---

## 🎯 Feature Checklist

**Minimum Viable Product (MVP):**
- [ ] Load history on chat open
- [ ] Display messages with proper formatting
- [ ] Show loading state
- [ ] Handle errors gracefully
- [ ] Pass company_id correctly

**Enhanced Features:**
- [ ] Cache indicator badge
- [ ] Infinite scroll pagination
- [ ] Manual refresh button
- [ ] Force refresh option
- [ ] Timestamp formatting (relative dates)

**Advanced Features:**
- [ ] Clear history functionality
- [ ] Admin stats dashboard
- [ ] Offline support
- [ ] Real-time webhook updates
- [ ] Performance monitoring

---

## 📊 Expected Performance

**First Load (Redis Cache Hit):**
- Time: ~1ms
- Source: "redis"
- Show instantly, no spinner needed

**First Load (Cache Miss → WAHA):**
- Time: ~500-2000ms
- Source: "waha"
- Show spinner for 500ms+

**Subsequent Loads:**
- Time: ~1ms (localStorage + React Query cache)
- No API call needed if data fresh
- Instant display

**Infinite Scroll:**
- Each page: ~20 messages, ~1ms per page
- Smooth scroll without lag

---

## ⚙️ Configuration

**Set Once (Environment/Config):**
- API Base URL (from env var)
- Company ID (from user context)
- Default message limit (30)
- Cache TTL (auto-handled by API)
- Timeout (5s for requests)

**Never Hardcode:**
- API endpoints
- Company IDs
- User credentials
- API keys

---

## 🚨 Common Pitfalls to Avoid

1. **Fetching on every render** → Use React Query/SWR
2. **Not passing company_id** → Always include it
3. **Ignoring source field** → Show cache indicator
4. **Fetching all messages at once** → Use pagination
5. **No error handling** → Implement graceful fallbacks
6. **Blocking UI during load** → Show skeleton loaders
7. **Not handling offline** → Graceful degradation
8. **Security: exposing API URLs** → Use environment variables
9. **Not debouncing requests** → Add delay for rapid clicks
10. **Hardcoding limits** → Use configurable values

---

## 📚 Integration Summary

| Endpoint | Use | Frequency | Impact |
|----------|-----|-----------|--------|
| GET /history | Load conversation | On chat open | ~1-2000ms |
| DELETE /history | Clear history | Manual action | ~500ms |
| GET /stats | Dashboard stats | Every 5-10s | ~1ms |

**Total requests for typical user session:**
- 1 GET /history (on chat open)
- 0-10 additional GET /history (pagination)
- 0-1 DELETE /history (if user clears)
- 0 GET /stats (unless admin panel)

**Bandwidth per request:**
- GET /history: ~1-5 KB response
- DELETE /history: ~100 bytes response
- GET /stats: ~200 bytes response

---

**Ready to integrate?** Use these patterns and best practices to build a performant, user-friendly message history feature! 🚀
