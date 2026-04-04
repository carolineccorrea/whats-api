# Estilo de Código & Padrões

> **Domínio**: code-style
> **Owner de**: pep8, type-hints, python-features, naming-conventions, import-organization, docstrings, documentation-location
> **Manifesto**: .cursor/manifest.yml

## Diretrizes Gerais
- Escreva código limpo, legível e de fácil manutenção
- Siga as diretrizes PEP 8 do Python
- Use type hints para todos os parâmetros de função e valores de retorno
- Prefira código explícito ao invés de implícito
- Mantenha funções pequenas e focadas em uma única responsabilidade
- → Para princípios SOLID e organização por camadas, ver **architecture**

## Específico do Python
- Use recursos do Python 3.11+ quando apropriado
- Prefira f-strings para formatação de strings
- Use dataclasses ou modelos Pydantic para estruturas de dados
- Implemente tratamento de erros adequado com exceções customizadas
- → Para padrões async/await detalhados, ver **performance** (owner: async-patterns)
- Siga padrões de injeção de dependência

## Organização do Código
- Uma classe por arquivo quando possível
- Agrupe funcionalidades relacionadas em módulos
- Use nomes significativos para arquivos, classes e funções
- Mantenha imports organizados (stdlib, third-party, local)
- Evite dependências circulares

## Documentação
- Toda documentação deve estar dentro de /docs
- Adicione docstrings a todas as funções, classes e módulos públicos
- Use docstrings no estilo Google
- Documente algoritmos complexos e regras de negócio
- Mantenha o README.md atualizado com instruções de setup e uso
