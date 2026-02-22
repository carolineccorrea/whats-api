# 🔍 OBSERVER — Guardião de Consistência de Rules & Skills

## Propósito
O Observer é um processo de validação OBRIGATÓRIO que roda **antes** de qualquer
criação ou edição de rules e skills. Ele garante que:
- Não existam conflitos entre instruções
- Não haja duplicação de tópicos
- Cada assunto tenha um único owner autoritativo
- Cross-references estejam corretas

---

## ⚠️ QUANDO ATIVAR O OBSERVER
Sempre que for solicitada qualquer uma dessas ações:
1. **Criar** uma nova rule ou skill
2. **Editar** uma rule ou skill existente
3. **Mover** tópicos entre rules/skills
4. **Remover** uma rule ou skill

## 🤖 ATIVAÇÃO AUTOMÁTICA
O Observer é **automaticamente ativado** via git pre-commit hook quando:
- Arquivos `.mdc` em `.cursor/rules/` ou `.cursor/skills/` são modificados
- O arquivo `manifest.yml` é modificado

O hook executa `scripts/validate_rules.py` e **bloqueia o commit** se houver erros.
Para pular a validação (não recomendado), use: `git commit --no-verify`

---

## 📋 CHECKLIST DE VALIDAÇÃO (obrigatório)

Antes de aplicar qualquer mudança em rules/skills, execute este checklist:

### 1. Consultar o Manifesto
- Leia `manifest.yml` (em `.cursor/` ou `.github/`)
- Identifique os domínios e tópicos já registrados
- Identifique o owner atual de cada tópico relacionado

### 2. Verificar Conflito Direto
Um conflito direto ocorre quando:
- ❌ Duas rules definem instruções **contraditórias** para o mesmo comportamento
- ❌ Exemplo: Rule A diz "sempre use sync" + Rule B diz "sempre use async"
- ❌ Exemplo: Rule A diz "end-of-file com comentário" + Rule B diz "end-of-file em branco"

**Ação**: Se detectar conflito direto → PARE. Reporte o conflito ao usuário e
peça decisão sobre qual instrução prevalece.

### 3. Verificar Duplicação de Tópico
Uma duplicação ocorre quando:
- ⚠️ Duas ou mais rules/skills detalham o MESMO tópico
- ⚠️ Exemplo: Tanto `security` quanto `fastapi` detalham "validação de entrada"

**Ação**: Se detectar duplicação:
  - Determine quem é o owner (via `manifest.yml` → `ownership`)
  - O owner DETALHA o tópico
  - Os outros apenas REFERENCIAM: `→ Ver [rule-name] para detalhes sobre [tópico]`

### 4. Verificar Escopo (Globs)
- ⚠️ Duas rules com o mesmo glob E mesmo tópico = conflito de escopo
- ✅ Duas rules com globs diferentes podem cobrir tópicos similares se contextualizados

**Ação**: Se globs se sobrepõem + tópico é o mesmo → aplique regra de ownership.

### 5. Verificar Consistência de Linguagem
- ✅ Todas as rules devem usar o mesmo idioma (português brasileiro)
- ✅ Termos técnicos devem ser consistentes entre rules
- ✅ O nível de detalhe deve ser compatível com o tipo (rule = diretriz, skill = conhecimento)

### 6. Atualizar Manifesto
Após validar, SEMPRE atualize:
- `manifest.yml` com os novos tópicos/domínios
- Seção `ownership` se houver overlap resolvido
- Campo `updated_at` com a data atual

---

## 🏗️ PROCESSO DE CRIAÇÃO DE NOVA RULE

```
1. Definir domínio e tópicos da nova rule
2. Consultar manifest.yml → existe owner para esses tópicos?
   ├─ SIM → A nova rule pode apenas REFERENCIAR, não duplicar
   └─ NÃO → A nova rule se torna OWNER desses tópicos
3. Verificar conflitos diretos com rules existentes
4. Criar a rule com cross-references onde necessário
5. Registrar no manifest.yml
6. Sincronizar .cursor/ ↔ .github/
```

## 🏗️ PROCESSO DE EDIÇÃO DE RULE EXISTENTE

```
1. Identificar tópicos afetados pela edição
2. Consultar manifest.yml → quem é owner de cada tópico?
   ├─ EU SOU owner → posso editar livremente
   └─ OUTRO é owner → não posso adicionar detalhes, apenas referenciar
3. Verificar se a edição cria conflito com outras rules
4. Aplicar a edição
5. Atualizar manifest.yml se necessário
6. Sincronizar .cursor/ ↔ .github/
```

---

## 📐 REGRAS DE OWNERSHIP

| Situação | Ação |
|----------|------|
| Tópico sem owner | A rule/skill que detalha se torna owner |
| Tópico com owner, outra rule quer mencionar | Apenas referencie: `→ Ver [owner]` |
| Conflito direto entre 2 rules | PARE e peça decisão ao usuário |
| Owner quer transferir tópico | Atualize manifest.yml + mova conteúdo |
| Tópico cross-cutting (ex: logs) | Defina 1 owner principal + refs nas demais |

---

## 🔄 DIFERENÇA ENTRE RULE E SKILL

| Aspecto | Rule | Skill |
|---------|------|-------|
| Natureza | Diretriz (o que FAZER/NÃO FAZER) | Conhecimento (COMO fazer) |
| Tom | Imperativo, prescritivo | Descritivo, contextual |
| Exemplo | "Use type hints em todos os parâmetros" | "MongoDB usa Motor para async, configure pool com..." |
| Conflitos | Alto risco (instruções conflitantes) | Baixo risco (conhecimento complementar) |
| Overlap | NUNCA duplicar entre rules | Skills podem complementar rules |

---

## 📎 TEMPLATE DE CROSS-REFERENCE

Quando uma rule precisa mencionar um tópico que pertence a outra:

```markdown
## [Tópico]
→ Owner: [nome-da-rule-owner]
→ Esta rule apenas contextualiza [tópico] no escopo de [domínio-atual].
→ Para diretrizes completas, consulte a rule [nome-da-rule-owner].
```

---

## 🚫 O OBSERVER NUNCA PERMITE

1. **Criar rule/skill sem registrar no manifesto**
2. **Dois owners para o mesmo tópico**
3. **Instruções contraditórias entre rules**
4. **Duplicação de conteúdo detalhado entre rules**
5. **Rules/skills sem domínio definido**
6. **Dessincronia entre .cursor/ e .github/**
