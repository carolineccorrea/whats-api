#!/usr/bin/env python3
"""
Script de verificação automática do código WPP API
Detecta e reporta potenciais problemas no código
"""

import os
import sys
import subprocess
import ast
import re
from pathlib import Path

# Adiciona o diretório raiz ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class CodeReviewer:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.issues = []
        
    def add_issue(self, level: str, file: str, line: int, message: str):
        """Adiciona um problema encontrado"""
        self.issues.append({
            'level': level,
            'file': file,
            'line': line,
            'message': message
        })
    
    def check_deprecated_patterns(self):
        """Verifica padrões depreciados no código"""
        print("🔍 Verificando padrões depreciados...")
        
        python_files = list(self.project_root.glob("src/**/*.py"))
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                
                for i, line in enumerate(lines, 1):
                    # Check for deprecated datetime.utcnow()
                    if 'datetime.utcnow()' in line:
                        self.add_issue('ERROR', str(file_path), i, 
                                     'Use datetime.now(timezone.utc) instead of datetime.utcnow()')
                    
                    # Check for deprecated Pydantic Config class
                    if re.search(r'class\s+Config\s*:', line):
                        self.add_issue('WARNING', str(file_path), i, 
                                     'Use ConfigDict instead of class Config (Pydantic v2)')
                    
                    # Check for deprecated example= in Query
                    if 'example=' in line and 'Query(' in line:
                        self.add_issue('WARNING', str(file_path), i, 
                                     'Use examples={} instead of example= in Query')
                    
                    # Check for .dict() method (deprecated in Pydantic v2)
                    if re.search(r'\.dict\(\)', line):
                        self.add_issue('WARNING', str(file_path), i, 
                                     'Use .model_dump() instead of .dict() (Pydantic v2)')
                        
            except Exception as e:
                self.add_issue('ERROR', str(file_path), 0, f'Error reading file: {e}')
    
    def check_syntax_errors(self):
        """Verifica erros de sintaxe"""
        print("🔍 Verificando sintaxe Python...")
        
        python_files = list(self.project_root.glob("src/**/*.py"))
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Try to parse the file
                ast.parse(content)
                
            except SyntaxError as e:
                self.add_issue('ERROR', str(file_path), e.lineno, f'Syntax error: {e.msg}')
            except Exception as e:
                self.add_issue('ERROR', str(file_path), 0, f'Error parsing file: {e}')
    
    def check_imports(self):
        """Verifica imports problemáticos"""
        print("🔍 Verificando imports...")
        
        python_files = list(self.project_root.glob("src/**/*.py"))
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                for i, line in enumerate(lines, 1):
                    line = line.strip()
                    
                    # Check for relative imports that might be problematic
                    if line.startswith('from .') and '..' in line:
                        self.add_issue('WARNING', str(file_path), i, 
                                     'Complex relative import - consider absolute import')
                    
                    # Check for missing imports
                    if 'timezone.utc' in line and 'from datetime import' not in ''.join(lines):
                        self.add_issue('ERROR', str(file_path), i, 
                                     'timezone.utc used but timezone not imported')
                        
            except Exception as e:
                self.add_issue('ERROR', str(file_path), 0, f'Error checking imports: {e}')
    
    def check_configuration_issues(self):
        """Verifica problemas de configuração"""
        print("🔍 Verificando configurações...")
        
        # Check .env.example exists and has required variables
        env_example = self.project_root / '.env.example'
        if not env_example.exists():
            self.add_issue('ERROR', '.env.example', 0, 'Missing .env.example file')
        else:
            required_vars = [
                'WAHA_BASE_URL', 'WAHA_API_KEY', 'MONGODB_URL', 
                'JWT_SECRET_KEY', 'JWT_ALGORITHM'
            ]
            
            with open(env_example, 'r') as f:
                content = f.read()
                
            for var in required_vars:
                if var not in content:
                    self.add_issue('WARNING', '.env.example', 0, f'Missing variable: {var}')
    
    def run_tests(self):
        """Executa testes básicos"""
        print("🧪 Executando testes básicos...")
        
        try:
            # Run authentication tests
            result = subprocess.run([
                sys.executable, '-m', 'pytest', 
                'tests/test_auth_logic_only.py', 
                '-v', '--tb=short'
            ], cwd=self.project_root, capture_output=True, text=True)
            
            if result.returncode != 0:
                self.add_issue('ERROR', 'tests/', 0, 
                             f'Authentication tests failed: {result.stdout}')
            else:
                print("✅ Testes de autenticação passaram")
                
        except Exception as e:
            self.add_issue('ERROR', 'tests/', 0, f'Error running tests: {e}')
    
    def check_security_issues(self):
        """Verifica problemas de segurança"""
        print("🔒 Verificando segurança...")
        
        python_files = list(self.project_root.glob("src/**/*.py"))
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    lines = content.split('\n')
                
                for i, line in enumerate(lines, 1):
                    # Check for hardcoded secrets
                    if re.search(r'(password|secret|key)\s*=\s*["\'][^"\']{8,}["\']', line, re.I):
                        if 'your-' not in line.lower() and 'example' not in line.lower():
                            self.add_issue('CRITICAL', str(file_path), i, 
                                         'Possible hardcoded secret detected')
                    
                    # Check for SQL injection patterns (even though we use MongoDB)
                    if re.search(r'f["\'].*\{.*\}.*["\']', line) and any(
                        keyword in line.lower() for keyword in ['select', 'update', 'delete', 'insert']
                    ):
                        self.add_issue('WARNING', str(file_path), i, 
                                     'Possible SQL injection vulnerability in f-string')
                        
            except Exception as e:
                self.add_issue('ERROR', str(file_path), 0, f'Error checking security: {e}')
    
    def generate_report(self):
        """Gera relatório dos problemas encontrados"""
        print("\n" + "="*80)
        print("📋 RELATÓRIO DE REVISÃO DE CÓDIGO")
        print("="*80)
        
        if not self.issues:
            print("🎉 Nenhum problema encontrado! Código está limpo.")
            return True
        
        # Group issues by level
        critical = [i for i in self.issues if i['level'] == 'CRITICAL']
        errors = [i for i in self.issues if i['level'] == 'ERROR']
        warnings = [i for i in self.issues if i['level'] == 'WARNING']
        
        if critical:
            print(f"\n🚨 CRÍTICO ({len(critical)} problemas):")
            for issue in critical:
                print(f"   {issue['file']}:{issue['line']} - {issue['message']}")
        
        if errors:
            print(f"\n❌ ERROS ({len(errors)} problemas):")
            for issue in errors:
                print(f"   {issue['file']}:{issue['line']} - {issue['message']}")
        
        if warnings:
            print(f"\n⚠️ AVISOS ({len(warnings)} problemas):")
            for issue in warnings:
                print(f"   {issue['file']}:{issue['line']} - {issue['message']}")
        
        print(f"\n📊 RESUMO:")
        print(f"   🚨 Críticos: {len(critical)}")
        print(f"   ❌ Erros: {len(errors)}")  
        print(f"   ⚠️ Avisos: {len(warnings)}")
        print(f"   📝 Total: {len(self.issues)}")
        
        return len(critical) == 0 and len(errors) == 0
    
    def review(self):
        """Executa revisão completa do código"""
        print("🔍 INICIANDO REVISÃO AUTOMÁTICA DE CÓDIGO")
        print("="*50)
        
        self.check_syntax_errors()
        self.check_deprecated_patterns()
        self.check_imports()
        self.check_configuration_issues()
        self.check_security_issues()
        self.run_tests()
        
        return self.generate_report()


def main():
    project_root = Path(__file__).parent.parent
    reviewer = CodeReviewer(project_root)
    
    success = reviewer.review()
    
    if success:
        print("\n✅ REVISÃO CONCLUÍDA: Código aprovado!")
        sys.exit(0)
    else:
        print("\n❌ REVISÃO CONCLUÍDA: Problemas encontrados.")
        sys.exit(1)


if __name__ == "__main__":
    main()