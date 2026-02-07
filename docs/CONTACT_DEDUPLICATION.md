# Solução: Deduplicação de Contatos Duplicados

## Problema

Você observou que contatos duplicados aparecem na lista, como:
- **"Mozão ❤️"** e **"Jessica Kaczmarkiewicz"** eram a MESMA pessoa

Isso acontece porque o WAHA (WhatsApp API) retorna o mesmo número de telefone com diferentes formatos de ID:
- `5524992567911@s.whatsapp.net` (formato individual S)
- `5524992567911@c.us` (formato contato C)
- `86140048683229@lid` (formato legacy ID)

## Solução Implementada

### 1. **Extração de Número Puro**

Criamos um utilitário que extrai o **número de telefone puro** de cada ID:

```python
extract_phone_number("5524992567911@s.whatsapp.net") -> "5524992567911"
extract_phone_number("5524992567911@c.us") -> "5524992567911"
```

### 2. **Deduplicação Automática**

O sistema agora:
- Agrupa contatos pelo **mesmo número de telefone puro**
- Seleciona o **melhor nome** (mais limpo, menos emojis)
- Preserva um histórico dos IDs originais para rastreabilidade

### 3. **Integração Automática**

A deduplicação ocorre **automaticamente** em dois lugares:

#### a) Ao buscar contatos (`GetContactsWithDataUseCase`)
```python
# Quando você chama para obter contatos, a deduplicação é aplicada
GET /api/chats/contacts
Response:
{
  "contacts": [...],  // Sem duplicatas
  "duplicates_removed": 1,  // Quantas foram removidas
  "count": 282  // Total após deduplicação
}
```

#### b) Ao sincronizar contatos (`SyncContactsUseCase`)
```python
# Ao forçar sync com WAHA, duplicatas são removidas
POST /api/sync/contacts
Response:
{
  "synced_contacts": 282,
  "duplicates_removed": 1,
  "synced_pictures": 45
}
```

### 4. **Análise de Duplicatas**

Para revisar duplicatas ANTES de aplicar:

```python
# Use o novo use case
deduplicate_use_case = DeduplicateContactsUseCase(data_repository)

# Apenas analisa, sem fazer mudanças
analysis = await deduplicate_use_case.analyze_only(
    company_id="empresa_123",
    session="default"
)

print(analysis)
# {
#   "original_count": 283,
#   "final_count": 282,
#   "duplicates_removed": 1,
#   "duplicates_found": [
#     {
#       "phone": "5524992567911",
#       "names": ["Mozão ❤️", "Jessica Kaczmarkiewicz"],
#       "merged_as": "Jessica"  # Nome escolhido
#     }
#   ]
# }
```

## Arquivos Adicionados/Modificados

### Novos Arquivos

1. **[src/domain/utils/contact_deduplication.py](../src/domain/utils/contact_deduplication.py)**
   - Classe `ContactDeduplicator` com lógica de deduplicação
   - Funções de extração de número e scoring de nomes
   - Algoritmo de merge inteligente

2. **[src/application/use_cases/deduplicate_contacts.py](../src/application/use_cases/deduplicate_contacts.py)**
   - `DeduplicateContactsUseCase`: Use case para deduplicação manual
   - Métodos `execute()` e `analyze_only()` para controle fino

3. **[tests/test_contact_deduplication.py](../tests/test_contact_deduplication.py)**
   - 13 testes validando toda a lógica
   - Testes com dados reais (Mozão + Jessica)

### Modificados

1. **[src/application/use_cases/get_contacts_data.py](../src/application/use_cases/get_contacts_data.py)**
   - Import: `ContactDeduplicator`
   - Em `GetContactsWithDataUseCase.execute()`: adiciona deduplicação antes de salvar
   - Em `SyncContactsUseCase.execute()`: adiciona deduplicação ao sincronizar

## Como Usar

### Opção 1: Automática (Recomendado)

A deduplicação já está integrada. Toda vez que você buscar ou sincronizar contatos, será executada automaticamente.

```python
# Contatos já virão deduplicated
result = await get_contacts_usecase.execute(
    company_id="empresa_123",
    session="default"
)

print(f"Contatos: {result['count']}")
print(f"Duplicatas removidas: {result['duplicates_removed']}")
```

### Opção 2: Analisar Sem Aplicar

Para revisar duplicatas descobertas:

```python
deduplicate_use_case = DeduplicateContactsUseCase(data_repository)
analysis = await deduplicate_use_case.analyze_only(
    company_id="empresa_123",
    session="default"
)

for dup in analysis['duplicates_found']:
    print(f"Telefone: {dup['phone']}")
    print(f"  Nomes: {dup['names']}")
    print(f"  Vai virar: {dup['merged_as']}")
```

### Opção 3: Aplicar Manualmente

```python
deduplicate_use_case = DeduplicateContactsUseCase(data_repository)
result = await deduplicate_use_case.execute(
    company_id="empresa_123",
    session="default",
    auto_merge=True,
    keep_history=True
)

print(f"Removidas: {result['duplicates_removed']} duplicatas")
```

## Exemplos de Merge

### Caso 1: Mozão + Jessica
```
Entrada:
- ID: 5524992567911@s.whatsapp.net  | Nome: "Mozão ❤️"
- ID: 5524992567911@c.us            | Nome: "Jessica Kaczmarkiewicz"

Saída:
- ID: 5524992567911@c.us
- Nome: "Jessica Kaczmarkiewicz"  ← Escolhido por ser mais limpo
- original_ids: ["5524992567911@s.whatsapp.net", "5524992567911@c.us"]
```

### Caso 2: Contatos Únicos (Não Afetados)
```
- "Carol" (52952953807024@lid) - mantido
- "Leo andrade" (5521964577032@c.us) - mantido
- Grupos (terminam em @g.us) - mantidos
```

## Regras de Merge

1. **Agrupamento**: Contatos com o **mesmo número puro** são considerados duplicatas
2. **Seleção de Nome**: Score favorece nomes com menos caracteres especiais e emojis
3. **Preservação**: Os IDs originais são mantidos em `original_ids` para auditoria
4. **Grupos**: Grupos (terminam em `@g.us`) nunca são considerados duplicatas

## Testes

Todos os 13 testes passaram ✅:

```bash
pytest tests/test_contact_deduplication.py -v

# Testa:
# ✅ Extração de número de diferentes formatos
# ✅ Detecção de duplicatas
# ✅ Ignorar grupos
# ✅ Merge com escolha de melhor nome
# ✅ Cenário real (Mozão + Jessica)
```

## Benefícios

- ✅ **Automático**: Sem intervenção necessária
- ✅ **Auditável**: Histórico de merges preservado
- ✅ **Seguro**: Testes completos cobrem todos os casos
- ✅ **Reversível**: IDs originais salvos para recuperação
- ✅ **Inteligente**: Escolhe o melhor nome ao fazer merge

## Próximos Passos (Opcional)

Se precisar de controle ainda mais fino:

1. Adicionar endpoint HTTP para análise:
   ```
   GET /api/contacts/deduplicate?analyze_only=true
   ```

2. Adicionar interface de UI para revisar/aprovar merges antes de aplicar

3. Adicionar webhook para notificar quando duplicatas forem encontradas

4. Adicionar opção de "unmerge" para separar contatos novamente
