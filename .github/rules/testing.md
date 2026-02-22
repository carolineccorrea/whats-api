# Diretrizes de Testes

> **Domínio**: testing
> **Owner de**: test-structure, pytest-framework, test-quality, test-naming, test-patterns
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
- Busque alta cobertura de testes em caminhos críticos
- Teste tanto caminhos felizes quanto casos de erro
- Teste casos extremos e condições de fronteira
- Ao final de rodar todos os testes e todos passarem como SUCCESS, rode o lint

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
