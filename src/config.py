import os
from dotenv import load_dotenv

load_dotenv()

# Configurações para WAHA (WhatsApp HTTP API)
WAHA_BASE_URL = os.getenv("WAHA_BASE_URL", "http://localhost:3000")
WAHA_API_KEY = os.getenv("WAHA_API_KEY")

# Configurações do broker
BROKER_PORT = int(os.getenv("BROKER_PORT", "8000"))
BROKER_HOST = os.getenv("BROKER_HOST", "0.0.0.0")
