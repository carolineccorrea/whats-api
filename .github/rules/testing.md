# Diretrizes de Testes

> **Domínio**: testing
> **Owner de**: test-structure, pytest-framework, test-quality, test-naming, test-patterns, coverage-enforcement, quality-gate
> **Manifesto**: .cursor/manifest.yml

## Estrutura de Testes
- Escreva testes unitários para lógica de negócio
- Use testes de integração para endpoints da API
- Escreva testes end-to-end para fluxos críticos
- Organize testes para espelhar a estrutura do código fonte
- TODOS os testes criados devem estar na pasta informada /tests

## Framework de Testes
- Use pytest com suporte async
- Use pytest fixtures para setup comum
- Use testes parametrizados para múltiplos cenários
- Configure pytest em pytest.ini ou pyproject.toml

## Qualidade dos Testes
- Faça mock de dependências externas
- Teste tanto caminhos felizes quanto casos de erro
- Teste casos extremos e condições de fronteira
- Ao final de rodar todos os testes e todos passarem como SUCCESS, rode o lint

## Cobertura (OWNER: coverage-enforcement)
- **Meta de longo prazo**: 100% de cobertura de **linhas** em `src/` no relatório do `coverage`/`pytest-cov`, salvo exclusões explicitamente justificadas
- **Linha de base no repositório**: o valor `fail_under` em `[tool.coverage.report]` / `addopts` do `pyproject.toml` reflete o mínimo exigido hoje; **só aumente** esse número em PRs que subam cobertura (ratchet)
- Use `pytest --cov=src` (ou equivalente no CI) com o mesmo `fail_under` centralizado no `pyproject.toml`
- Exclusões permitidas apenas com comentário `# pragma: no cover` e motivo claro, ou entradas `omit` em `[tool.coverage.run]` documentadas no PR (trechos impossíveis de testar de forma estável, ou gerados)
- Não use exclusões amplas para mascarar falta de testes em regra de negócio ou tratamento de erro
- → Para exemplos de configuração local e CI, ver skill **ci-quality-gate**

## Quality gate (OWNER: quality-gate)
- **Definição**: o pipeline só é considerado aprovado quando **todos** os passos obrigatórios passam sem `|| true` ou ignorar falhas
- Gate mínimo recomendado: `ruff check`, `black --check`, `pytest` com cobertura e limite configurado, e varreduras de segurança acordadas (ex.: bandit) onde aplicável
- Falhas de lint, teste ou cobertura bloqueiam merge; corrija na branch antes de integrar
- Mantenha o workflow em `.github/workflows/ci.yml` alinhado a estes critérios
- → Para detalhes operacionais (comandos, artefatos, ratchet de cobertura), ver skill **ci-quality-gate**

## Nomenclatura de Testes
- Use nomes descritivos (test_should_do_something_when_condition)
- Formato: test_should_<resultado_esperado>_when_<condicao>
- Torne nomes de testes auto-documentados
- Agrupe testes relacionados em classes

## Padrões de Teste
- Padrão Arrange-Act-Assert
- Uma asserção por teste (quando possível)
- Use factories para dados de teste
- Limpe recursos no teardown
