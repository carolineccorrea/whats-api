from typing import Dict, Any, Optional
import httpx
import logging
from src.config import settings
from fastapi import HTTPException

logger = logging.getLogger(__name__)

class WAHAClient:
    def __init__(self):
        self.base_url = settings.WAHA_BASE_URL
        self.api_key = settings.WAHA_API_KEY

    async def request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generic method to make requests to WAHA API"""
        try:
            # Add session parameter if needed
            if data is None:
                data = {}
            
            if (endpoint.startswith("/api/") and 
                not endpoint.startswith("/api/sessions") and 
                "session" not in data):
                data["session"] = "default"
                logger.info("Added session=default to payload")
            
            if method.upper() == "GET" and params is None:
                params = {}
            
            if method.upper() == "GET" and params is not None and "session" not in params:
                if not endpoint.startswith("/api/sessions") and not endpoint == "/api/ping":
                    params["session"] = "default"
                    logger.info("Added session=default to query params")
            
            logger.info(f"Endpoint: {endpoint}")
            logger.info(f"Payload: {data}")
            logger.info(f"Params: {params}")

            url = f"{self.base_url}{endpoint}"
            logger.info(f"Final URL: {url}")

            headers = {"X-Api-Key": self.api_key} if self.api_key else {}
            
            async with httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=30.0
            ) as client:
                if method.upper() == "GET":
                    response = await client.get(url, params=params)
                elif method.upper() == "POST":
                    response = await client.post(url, json=data, params=params)
                elif method.upper() == "PUT":
                    response = await client.put(url, json=data, params=params)
                elif method.upper() == "DELETE":
                    response = await client.delete(url, params=params)
                else:
                    raise HTTPException(status_code=405, detail=f"Method {method} not supported")

                response.raise_for_status()
                
                try:
                    return response.json()
                except:
                    return {"result": response.text}

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error in proxy {method} {endpoint}: {e.response.status_code} - {e.response.text}")
            raise HTTPException(status_code=e.response.status_code, detail=e.response.text)
        except Exception as e:
            logger.error(f"Error in proxy {method} {endpoint}: {e}")
            raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")