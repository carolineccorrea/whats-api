import httpx
import asyncio
import json

async def test_api():
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print("Testando endpoint de pictures...")

            # Fazer requisição para o endpoint de pictures com concurrency baixa
            response = await client.get("http://localhost:8000/api/default/chats/pictures?concurrency=1")

            print(f"Status code: {response.status_code}")
            print(f"Response headers: {dict(response.headers)}")

            if response.status_code == 200:
                data = response.json()
                print(f"Número de resultados: {len(data)}")

                # Mostrar primeiros 3 resultados
                for i, item in enumerate(data[:3]):
                    print(f"Item {i+1}: {item}")

                if len(data) > 3:
                    print(f"... e mais {len(data)-3} itens")

            else:
                print(f"Erro na resposta: {response.text}")

    except Exception as e:
        print(f"Erro ao conectar: {e}")

if __name__ == "__main__":
    asyncio.run(test_api())
