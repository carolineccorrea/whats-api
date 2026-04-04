# Quality gate, cobertura e CI

> **Domínio**: tooling
> **Owner de**: ci-quality-patterns
> **Tipo**: Skill (conhecimento contextual)
> **Manifesto**: .cursor/manifest.yml

## Objetivo
- Traduz a rule **testing** (coverage-enforcement, quality-gate) em comandos e configuração reproduzíveis localmente e no GitHub Actions
- → Para a política (o que é obrigatório), ver **testing**

## Pytest e cobertura local
- Instale dependências de teste (`pyproject.toml`, extra `test`)
- Comando típico: `pytest tests/ -v --cov=src --cov-report=term-missing --cov-report=xml`
- O limite `fail_under` deve estar centralizado em `[tool.coverage.report]` no `pyproject.toml` para sustentar meta de 100% sem duplicar números no CI
- Gere HTML opcional para revisão: `--cov-report=html`

## Exclusões e pragmas
- Prefira testes a `# pragma: no cover`; use pragma só com comentário curto explicando o motivo (ex.: ramo defensivo irrecuperável)
- `omit` em `[tool.coverage.run]` só para caminhos realmente fora do escopo (ex.: tipagem apenas em `TYPE_CHECKING`) — documente no PR

## CI (GitHub Actions)
- Jobs de lint e teste devem falhar o job em erro real (evite `|| true` em regras acordadas)
- Ordem sugerida: checkout → Python → instalar projeto com extras de teste → `ruff check` → `black --check` → `pytest` com `--cov=src`
- Publique `coverage.xml` como artefato quando útil para integrações externas
- Varreduras de segurança (ex.: bandit) podem ser informativas ou bloqueantes conforme acordo do time; → Ver **security**

## Ratchet (quando a base ainda não é 100%)
- O `fail_under` no `pyproject.toml` é a **linha de base travada no CI**; aumente apenas quando a cobertura medida já estiver estável acima do novo mínimo
- Se a base atual for menor que a meta final, use aumentos incrementais por PR até convergir para 100%, sem abandonar a meta definida na rule **testing**
