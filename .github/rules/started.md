# COMEÇE POR AQUI

## Obrigatório:
- Mapeie e aplique o necessário em /rules e /skills
- Consulte o `manifest.yml` para entender domínios, owners e cross-references
- NAO edite/delete/ajuste nada em started.md, /rules e /skills
- Ao criar ou editar rules/skills → siga o processo do **Observer** (rules/observer.mdc)

## Observer (Guardião de Consistência):
- Antes de criar/editar qualquer rule ou skill, EXECUTE o checklist do Observer
- Consulte `manifest.yml` para verificar owners e evitar conflitos
- Rode `python3 scripts/validate_rules.py --verbose` para validar
- Após alterações, sincronize com `python3 scripts/validate_rules.py --fix-sync`

## Git Worktrees:
- NUNCA crie ou use git worktrees
- Trabalhe APENAS no diretório local: /Users/caroline/Desktop/Projects/wpp-api/
- Todas as edições devem ser feitas diretamente na worktree principal


## Ao finalizar:
- Evite criar excessos de arquivos .md .txt .sh que são sumários,  resumos; em geral arquivos que não serão necessários
- Rode todos os testes unitários
