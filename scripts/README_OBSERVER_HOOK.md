# 🤖 Observer — Ativação Automática via Git Hook

## Como Funciona

O Observer é **automaticamente ativado** quando você tenta fazer commit de mudanças em:
- Arquivos `.mdc` em `.cursor/rules/` ou `.cursor/skills/`
- Arquivo `manifest.yml` (em `.cursor/` ou `.github/`)

## Comportamento

### ✅ Validação Passa
Se todas as validações passarem, o commit prossegue normalmente:
```
🔍 OBSERVER — Validação automática de Rules & Skills
→ Detectadas mudanças em rules/skills ou manifest.yml

1. Verificando registro no manifesto...
  ✓ Todos os arquivos estão registrados no manifesto
2. Verificando conflitos de ownership...
  ✓ Nenhum conflito de ownership detectado
...

✓ Observer: Todas as validações passaram!
```

### ❌ Validação Falha
Se houver erros, o commit é **bloqueado**:
```
✗ Commit bloqueado: O Observer detectou problemas!
→ Corrija os erros acima antes de fazer commit
→ Use 'python3 scripts/validate_rules.py --fix-sync' para sincronizar
```

## Pular a Validação (Não Recomendado)

Se você realmente precisar pular a validação (por exemplo, em um commit de WIP):
```bash
git commit --no-verify
```

⚠️ **Atenção**: Use apenas em casos excepcionais. O Observer existe para garantir a consistência do projeto.

## Testar Manualmente

Para testar o Observer sem fazer commit:
```bash
python3 scripts/validate_rules.py --verbose
```

Para sincronizar `.cursor/` → `.github/`:
```bash
python3 scripts/validate_rules.py --fix-sync
```

## Localização do Hook

O hook está em: `.git/hooks/pre-commit`

Ele é executado automaticamente pelo Git antes de cada commit.
