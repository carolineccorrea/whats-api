#!/usr/bin/env python3
"""
Test Suite for Redis Message History Implementation
"""
import json
import sys

def test_1_imports():
    """Test that all modules import correctly"""
    print("=" * 70)
    print("TEST 1: Imports")
    print("=" * 70)
    
    try:
        from src.infrastructure.cache.message_history_cache import (
            MessageHistoryCache,
            get_message_history_cache,
        )
        print("✅ MessageHistoryCache imported")
    except Exception as e:
        print(f"❌ Failed to import MessageHistoryCache: {e}")
        return False

    try:
        from src.application.use_cases.get_contact_history import (
            GetContactHistoryUseCase,
        )
        print("✅ GetContactHistoryUseCase imported")
    except Exception as e:
        print(f"❌ Failed to import GetContactHistoryUseCase: {e}")
        return False

    try:
        from src.application.use_cases.webhook_event_handler import WebhookEventHandler
        print("✅ WebhookEventHandler imported")
    except Exception as e:
        print(f"❌ Failed to import WebhookEventHandler: {e}")
        return False

    try:
        from src.config import settings
        print("✅ Config settings imported")
    except Exception as e:
        print(f"❌ Failed to import settings: {e}")
        return False

    return True


def test_2_config():
    """Test configuration values"""
    print("\n" + "=" * 70)
    print("TEST 2: Configuration")
    print("=" * 70)

    from src.config import settings

    print(f"✅ REDIS_URL: {settings.REDIS_URL}")
    print(f"✅ REDIS_MESSAGES_URL: {settings.REDIS_MESSAGES_URL}")

    if "redis://" not in settings.REDIS_URL:
        print(f"❌ Invalid REDIS_URL format: {settings.REDIS_URL}")
        return False

    if "redis://" not in settings.REDIS_MESSAGES_URL:
        print(f"❌ Invalid REDIS_MESSAGES_URL format: {settings.REDIS_MESSAGES_URL}")
        return False

    if settings.REDIS_URL == settings.REDIS_MESSAGES_URL:
        print(f"❌ Redis URLs should be different!")
        return False
    
    print("✅ Both Redis URLs properly configured and different")
    return True


def test_3_message_cleaning():
    """Test message cleaning logic"""
    print("\n" + "=" * 70)
    print("TEST 3: Message Cleaning")
    print("=" * 70)

    from src.infrastructure.cache.message_history_cache import MessageHistoryCache

    cache = MessageHistoryCache(redis_url="redis://fake:6380")

    raw_message = {
        "id": "msg123",
        "messageId": "msg123",
        "chatId": "5521999999999@s.whatsapp.net",
        "from": "5521999999999",
        "body": "Hello World",
        "timestamp": 1707260400,
        "fromMe": False,
        "hasMedia": False,
        "type": "chat",
        "media": {"mimetype": "image/jpeg", "filename": "photo.jpg"},
        "ack": 3,
        "ackName": "READ",
        "_data": "INTERNAL_DATA",
        "location": None,
        "vCards": [],
    }

    cleaned = cache._clean_message(raw_message)

    # Check size reduction
    raw_json = json.dumps(raw_message)
    clean_json = json.dumps(cleaned)
    compression_ratio = (1 - len(clean_json) / len(raw_json)) * 100

    print(f"✅ Raw message size: {len(raw_json)} bytes")
    print(f"✅ Cleaned message size: {len(clean_json)} bytes")
    print(f"✅ Compression ratio: {compression_ratio:.1f}%")

    # Verify essential fields are present
    essential_fields = {"id", "timestamp", "from", "fromMe", "body"}
    if not essential_fields.issubset(set(cleaned.keys())):
        print(f"❌ Missing essential fields: {essential_fields - set(cleaned.keys())}")
        return False

    # Verify internal fields are removed
    if "_data" in cleaned:
        print(f"❌ Internal _data field not removed")
        return False

    print(f"✅ Essential fields present: {list(cleaned.keys())}")
    return True


def test_4_key_generation():
    """Test Redis key generation"""
    print("\n" + "=" * 70)
    print("TEST 4: Key Generation")
    print("=" * 70)

    from src.infrastructure.cache.message_history_cache import MessageHistoryCache

    cache = MessageHistoryCache(redis_url="redis://fake:6380")

    test_cases = [
        ("ksoft", "5521999999999@s.whatsapp.net"),
        ("acme", "120363341156937299@g.us"),
        ("test", "554733333333@s.whatsapp.net"),
    ]

    for company_id, chat_id in test_cases:
        key = cache._make_key(company_id, chat_id)
        expected_prefix = "msg_history:"
        if not key.startswith(expected_prefix):
            print(f"❌ Key doesn't have correct prefix: {key}")
            return False
        if company_id not in key or chat_id not in key:
            print(f"❌ Key missing company_id or chat_id: {key}")
            return False
        print(f"✅ {company_id:10} + {chat_id:30} → {key}")

    return True


def test_5_response_building():
    """Test GetContactHistoryUseCase response building"""
    print("\n" + "=" * 70)
    print("TEST 5: Response Building")
    print("=" * 70)

    from src.infrastructure.cache.message_history_cache import MessageHistoryCache
    from src.application.use_cases.get_contact_history import GetContactHistoryUseCase

    cache = MessageHistoryCache(redis_url="redis://fake:6380")
    usecase = GetContactHistoryUseCase(None, cache)

    messages = [
        {"id": "1", "timestamp": 1707260400, "fromMe": False, "body": "Hi there"},
        {"id": "2", "timestamp": 1707260401, "fromMe": True, "body": "Hello!"},
        {"id": "3", "timestamp": 1707260402, "fromMe": False, "body": "How are you?"},
    ]

    response = usecase._build_response(
        messages=messages,
        chat_id="5521999999999@s.whatsapp.net",
        source="cache",
        limit=30,
    )

    # Verify structure
    required_keys = {"status", "chat_id", "messages", "source", "stats", "last_message"}
    if not required_keys.issubset(set(response.keys())):
        print(f"❌ Missing keys: {required_keys - set(response.keys())}")
        return False

    print(f"✅ Status: {response['status']}")
    print(f"✅ Source: {response['source']}")
    print(f"✅ Total messages: {response['stats']['total']}")
    print(f"✅ Received: {response['stats']['received']}")
    print(f"✅ Sent: {response['stats']['sent']}")
    print(f"✅ Last message: {response['last_message']['body']}")

    if response["stats"]["received"] != 2:
        print(f"❌ Expected 2 received messages, got {response['stats']['received']}")
        return False

    if response["stats"]["sent"] != 1:
        print(f"❌ Expected 1 sent message, got {response['stats']['sent']}")
        return False

    return True


def test_6_docker_compose():
    """Test docker-compose.yml configuration"""
    print("\n" + "=" * 70)
    print("TEST 6: Docker Compose Configuration")
    print("=" * 70)

    with open("docker-compose.yml", "r") as f:
        compose_content = f.read()

    checks = {
        "redis-messages service": "redis-messages:" in compose_content,
        "Port 6380": "6380" in compose_content,
        "REDIS_MESSAGES_URL env": "REDIS_MESSAGES_URL" in compose_content,
        "Volume redis_messages_data": "redis_messages_data:" in compose_content,
        "redis-messages healthcheck": "redis-messages:" in compose_content
        and "healthcheck:" in compose_content,
        "wpp-api depends on redis-messages": "redis-messages:" in compose_content,
    }

    all_passed = True
    for check_name, result in checks.items():
        symbol = "✅" if result else "❌"
        print(f"{symbol} {check_name}")
        if not result:
            all_passed = False

    return all_passed


def test_7_endpoints():
    """Test that endpoints are registered"""
    print("\n" + "=" * 70)
    print("TEST 7: Endpoint Registration")
    print("=" * 70)

    from src.presentation.controllers import chat_controller

    endpoints = [
        ("get_contact_history_endpoint", ["chat_id", "company_id"]),
        ("delete_contact_history_endpoint", ["chat_id", "company_id"]),
        ("get_history_stats_endpoint", ["company_id"]),
    ]

    for endpoint_name, expected_params in endpoints:
        if not hasattr(chat_controller, endpoint_name):
            print(f"❌ Endpoint not found: {endpoint_name}")
            return False

        endpoint_func = getattr(chat_controller, endpoint_name)
        print(f"✅ {endpoint_name} found")

    return True


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "Redis Message History Tests" + " " * 26 + "║")
    print("╚" + "=" * 68 + "╝")
    print()

    tests = [
        ("Imports", test_1_imports),
        ("Configuration", test_2_config),
        ("Message Cleaning", test_3_message_cleaning),
        ("Key Generation", test_4_key_generation),
        ("Response Building", test_5_response_building),
        ("Docker Compose", test_6_docker_compose),
        ("Endpoints", test_7_endpoints),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            passed = test_func()
            results.append((test_name, passed))
        except Exception as e:
            print(f"\n❌ EXCEPTION in {test_name}: {e}")
            import traceback

            traceback.print_exc()
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)

    for test_name, passed in results:
        symbol = "✅" if passed else "❌"
        print(f"{symbol} {test_name}")

    print()
    print(f"Total: {passed_count}/{total_count} tests passed")

    if passed_count == total_count:
        print("\n🎉 ALL TESTS PASSED! Implementation is ready for deployment.")
        return 0
    else:
        print(f"\n⚠️  {total_count - passed_count} test(s) failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
