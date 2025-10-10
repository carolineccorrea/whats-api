#!/usr/bin/env python
"""
Script para executar testes de integração.
Este script executa apenas os testes marcados com @pytest.mark.integration.

ATENÇÃO: Estes testes enviam mensagens reais para os números configurados.
Execute apenas quando necessário.
"""

import os
import sys
import subprocess
import time

def main():
    print("=" * 80)
    print("TESTES DE INTEGRAÇÃO - WPP API")
    print("=" * 80)
    print("\nATENÇÃO: Estes testes enviam mensagens reais para os números configurados.")
    print("Execute apenas quando necessário.\n")
    
    # Perguntar ao usuário se deseja continuar
    confirmation = input("Deseja continuar com os testes de integração? (s/N): ")
    if confirmation.lower() != 's':
        print("Testes de integração cancelados.")
        return
    
    print("\nExecutando testes de integração...\n")
    
    # Verificar se a API está em execução
    try:
        # Executar os testes de integração
        result = subprocess.run([
            "pytest", 
            "-v", 
            "--asyncio-mode=auto",
            "-m", "integration", 
            "tests/test_integration.py"
        ], check=True)
        
        if result.returncode == 0:
            print("\nTestes de integração concluídos com sucesso!")
        else:
            print(f"\nErro ao executar os testes de integração. Código de saída: {result.returncode}")
            
    except subprocess.CalledProcessError as e:
        print(f"\nErro ao executar os testes de integração: {e}")
    except KeyboardInterrupt:
        print("\nTestes de integração interrompidos pelo usuário.")

if __name__ == "__main__":
    main()
