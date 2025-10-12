import httpx
import asyncio

async def test_waha():
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Teste sem API key
            print("Testando sem API key...")
            response = await client.get("http://localhost:3000/api/ping")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")

            # Teste com API key
            print("\nTestando com API key...")
            headers = {"X-Api-Key": "f1415a892fd9406053d34a62424d0e6da189f3e0aab95a27c28b704fb60e1682d423b93e3cd1e3cf804c732226854069f06e14e774a4bcdbe3dfe93e0c0f0297"}
            response = await client.get("http://localhost:3000/api/ping", headers=headers)
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")

    except Exception as e:
        print(f"Erro: {e}")

if __name__ == "__main__":
    asyncio.run(test_waha())
