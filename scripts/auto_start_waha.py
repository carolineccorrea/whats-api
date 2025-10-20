#!/usr/bin/env python3
"""
Script para auto-start da sessão WAHA
Pode ser usado tanto pela API quanto independentemente
"""

import asyncio
import sys
import os

# Adiciona o diretório raiz ao path para importações
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.waha_auto_starter import waha_auto_starter
import logging

# Configura logging para script standalone
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

async def main():
    """Executa o auto-start da sessão WAHA"""
    print("\n" + "="*60)
    print("🤖 WPP API - Auto Start Sessão WAHA")
    print("="*60)
    
    success = await waha_auto_starter.auto_start_session()
    
    if success:
        print("\n✅ Processo concluído com sucesso!")
        print("📱 Sessão WAHA pronta para uso")
        return 0
    else:
        print("\n❌ Falha no processo de auto-start")
        print("⚠️ Verifique os logs acima para mais detalhes")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⏹️ Processo interrompido pelo usuário")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        sys.exit(1)