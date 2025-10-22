#!/usr/bin/env python3
"""
Script de análise de qualidade contínua do código
Monitora métricas de qualidade, cobertura e desempenho
"""

import os
import sys
import subprocess
import json
import time
from pathlib import Path
from datetime import datetime

# Adiciona o diretório raiz ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class QualityAnalyzer:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.report = {
            'timestamp': datetime.now().isoformat(),
            'metrics': {},
            'tests': {},
            'coverage': {},
            'performance': {},
            'recommendations': []
        }
    
    def count_lines_of_code(self):
        """Conta linhas de código por tipo"""
        print("📊 Analisando métricas de código...")
        
        python_files = list(self.project_root.glob("src/**/*.py"))
        
        total_lines = 0
        code_lines = 0
        comment_lines = 0
        blank_lines = 0
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                for line in lines:
                    total_lines += 1
                    stripped = line.strip()
                    
                    if not stripped:
                        blank_lines += 1
                    elif stripped.startswith('#') or (stripped.startswith('"""') and stripped.endswith('"""')):
                        comment_lines += 1
                    else:
                        code_lines += 1
                        
            except Exception as e:
                print(f"Erro ao ler {file_path}: {e}")
        
        self.report['metrics'] = {
            'total_lines': total_lines,
            'code_lines': code_lines,
            'comment_lines': comment_lines,
            'blank_lines': blank_lines,
            'comment_ratio': round(comment_lines / max(code_lines, 1) * 100, 2),
            'files_count': len(python_files)
        }
    
    def analyze_test_coverage(self):
        """Analisa cobertura de testes"""
        print("🧪 Analisando cobertura de testes...")
        
        try:
            # Run tests with coverage
            result = subprocess.run([
                sys.executable, '-m', 'pytest', 
                '--cov=src', '--cov-report=json', 
                'tests/', '--quiet'
            ], cwd=self.project_root, capture_output=True, text=True)
            
            if result.returncode == 0:
                # Try to read coverage report
                coverage_file = self.project_root / 'coverage.json'
                if coverage_file.exists():
                    with open(coverage_file, 'r') as f:
                        coverage_data = json.load(f)
                    
                    self.report['coverage'] = {
                        'total_coverage': coverage_data.get('totals', {}).get('percent_covered', 0),
                        'files_covered': len(coverage_data.get('files', {})),
                        'missing_lines': coverage_data.get('totals', {}).get('missing_lines', 0)
                    }
                else:
                    self.report['coverage'] = {'error': 'Coverage report not generated'}
            else:
                self.report['coverage'] = {'error': f'Tests failed: {result.stderr}'}
                
        except Exception as e:
            self.report['coverage'] = {'error': f'Coverage analysis failed: {e}'}
    
    def check_dependencies(self):
        """Verifica dependências e vulnerabilidades"""
        print("📦 Verificando dependências...")
        
        pyproject_file = self.project_root / 'pyproject.toml'
        
        if pyproject_file.exists():
            try:
                with open(pyproject_file, 'r') as f:
                    content = f.read()
                
                # Count dependencies
                dependencies = content.count('=')
                
                self.report['dependencies'] = {
                    'has_pyproject': True,
                    'estimated_deps': dependencies
                }
                
                # Try to check for outdated packages
                result = subprocess.run([
                    sys.executable, '-m', 'pip', 'list', '--outdated'
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    outdated_count = len(result.stdout.strip().split('\n')) - 2 if result.stdout.strip() else 0
                    self.report['dependencies']['outdated_packages'] = max(0, outdated_count)
                
            except Exception as e:
                self.report['dependencies'] = {'error': f'Dependency check failed: {e}'}
        else:
            self.report['dependencies'] = {'has_pyproject': False}
    
    def performance_check(self):
        """Verifica desempenho básico"""
        print("⚡ Verificando desempenho...")
        
        try:
            # Simple startup time test
            start_time = time.time()
            
            result = subprocess.run([
                sys.executable, '-c', 
                'import sys; sys.path.append("src"); from main import app; print("OK")'
            ], cwd=self.project_root, capture_output=True, text=True)
            
            startup_time = time.time() - start_time
            
            self.report['performance'] = {
                'app_startup_time': round(startup_time, 3),
                'startup_success': result.returncode == 0
            }
            
        except Exception as e:
            self.report['performance'] = {'error': f'Performance check failed: {e}'}
    
    def generate_recommendations(self):
        """Gera recomendações baseadas na análise"""
        print("💡 Gerando recomendações...")
        
        recommendations = []
        
        # Code quality recommendations
        metrics = self.report.get('metrics', {})
        if metrics.get('comment_ratio', 0) < 10:
            recommendations.append("Considere adicionar mais comentários (< 10% do código)")
        
        if metrics.get('files_count', 0) > 50:
            recommendations.append("Projeto grande - considere modularização adicional")
        
        # Test coverage recommendations
        coverage = self.report.get('coverage', {})
        if coverage.get('total_coverage', 100) < 80:
            recommendations.append("Cobertura de testes baixa - adicione mais testes")
        
        # Performance recommendations
        performance = self.report.get('performance', {})
        if performance.get('app_startup_time', 0) > 2:
            recommendations.append("Tempo de startup alto - otimize imports")
        
        # Dependencies recommendations
        deps = self.report.get('dependencies', {})
        if deps.get('outdated_packages', 0) > 5:
            recommendations.append("Muitas dependências desatualizadas - considere atualização")
        
        if not recommendations:
            recommendations.append("Código está em boa forma! Continue o bom trabalho.")
        
        self.report['recommendations'] = recommendations
    
    def generate_report(self):
        """Gera relatório final"""
        print("\n" + "="*80)
        print("📈 RELATÓRIO DE QUALIDADE DE CÓDIGO")
        print("="*80)
        
        # Metrics section
        metrics = self.report.get('metrics', {})
        print(f"\n📊 MÉTRICAS:")
        print(f"   📁 Arquivos Python: {metrics.get('files_count', 'N/A')}")
        print(f"   📄 Linhas totais: {metrics.get('total_lines', 'N/A')}")
        print(f"   💻 Linhas de código: {metrics.get('code_lines', 'N/A')}")
        print(f"   💬 Taxa de comentários: {metrics.get('comment_ratio', 'N/A')}%")
        
        # Coverage section
        coverage = self.report.get('coverage', {})
        print(f"\n🧪 COBERTURA DE TESTES:")
        if 'error' in coverage:
            print(f"   ❌ Erro: {coverage['error']}")
        else:
            print(f"   📊 Cobertura total: {coverage.get('total_coverage', 'N/A')}%")
            print(f"   📁 Arquivos cobertos: {coverage.get('files_covered', 'N/A')}")
        
        # Performance section
        performance = self.report.get('performance', {})
        print(f"\n⚡ DESEMPENHO:")
        if 'error' in performance:
            print(f"   ❌ Erro: {performance['error']}")
        else:
            print(f"   🚀 Tempo de startup: {performance.get('app_startup_time', 'N/A')}s")
            print(f"   ✅ App inicializa: {'Sim' if performance.get('startup_success') else 'Não'}")
        
        # Dependencies section
        deps = self.report.get('dependencies', {})
        print(f"\n📦 DEPENDÊNCIAS:")
        print(f"   📋 pyproject.toml: {'Sim' if deps.get('has_pyproject') else 'Não'}")
        if 'outdated_packages' in deps:
            print(f"   ⚠️ Pacotes desatualizados: {deps['outdated_packages']}")
        
        # Recommendations section
        recommendations = self.report.get('recommendations', [])
        print(f"\n💡 RECOMENDAÇÕES:")
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
        
        # Overall score
        score = self.calculate_score()
        print(f"\n🎯 PONTUAÇÃO GERAL: {score}/100")
        
        if score >= 80:
            print("🎉 Excelente qualidade de código!")
        elif score >= 60:
            print("👍 Boa qualidade de código.")
        else:
            print("⚠️ Qualidade precisa melhorar.")
        
        return score
    
    def calculate_score(self):
        """Calcula pontuação geral de qualidade"""
        score = 100
        
        # Deduct for low test coverage
        coverage = self.report.get('coverage', {})
        if not coverage.get('error'):
            coverage_pct = coverage.get('total_coverage', 100)
            if coverage_pct < 80:
                score -= (80 - coverage_pct) * 0.5
        
        # Deduct for poor performance
        performance = self.report.get('performance', {})
        if not performance.get('error'):
            startup_time = performance.get('app_startup_time', 0)
            if startup_time > 2:
                score -= min(20, (startup_time - 2) * 10)
        
        # Deduct for outdated dependencies
        deps = self.report.get('dependencies', {})
        outdated = deps.get('outdated_packages', 0)
        if outdated > 5:
            score -= min(15, (outdated - 5) * 3)
        
        # Deduct for low comment ratio
        metrics = self.report.get('metrics', {})
        comment_ratio = metrics.get('comment_ratio', 20)
        if comment_ratio < 10:
            score -= (10 - comment_ratio)
        
        return max(0, round(score))
    
    def save_report(self):
        """Salva relatório em arquivo"""
        report_file = self.project_root / 'quality_report.json'
        with open(report_file, 'w') as f:
            json.dump(self.report, f, indent=2)
        print(f"\n📄 Relatório salvo em: {report_file}")
    
    def analyze(self):
        """Executa análise completa"""
        print("📈 INICIANDO ANÁLISE DE QUALIDADE")
        print("="*50)
        
        self.count_lines_of_code()
        self.analyze_test_coverage()
        self.check_dependencies()
        self.performance_check()
        self.generate_recommendations()
        
        score = self.generate_report()
        self.save_report()
        
        return score


def main():
    project_root = Path(__file__).parent.parent
    analyzer = QualityAnalyzer(project_root)
    
    score = analyzer.analyze()
    
    if score >= 80:
        print("\n✅ ANÁLISE CONCLUÍDA: Qualidade excelente!")
        sys.exit(0)
    elif score >= 60:
        print("\n👍 ANÁLISE CONCLUÍDA: Qualidade boa.")
        sys.exit(0)
    else:
        print("\n⚠️ ANÁLISE CONCLUÍDA: Qualidade precisa melhorar.")
        sys.exit(1)


if __name__ == "__main__":
    main()