# Regras do projeto — <nome>

Contexto: <o que o sistema faz, para quem>. Arquitetura em `docs/arquitetura.md`; histórico em `CHANGELOG.md`.

<!-- Os agentes do plugin copel-dev leem as seções abaixo pelo título. Mantenha os títulos. -->

## Princípios
- <ex.: o sistema sugere, a pessoa decide>
- Toda função nova vem com <exemplo / teste>.

## Dados (inegociável)
- Nunca dado real de cliente no repo, issues, PRs ou commits.
- <o que pode ser gravado, onde, por quanto tempo (retenção)>
- <quem pode acessar o quê: rotas, instâncias, IPs>
- <regras de identidade dos registros: o que nunca juntar/deduplicar>

## Versionamento
- Esquema: `MAJOR.FUNÇÃO.CORREÇÃO`.
- Versão aparece em: <arquivo:constante>, <outro lugar>, `CHANGELOG.md`.

## Fluxo de trabalho
1. Validar a interpretação (tabela + perguntas de impacto) antes de mudança grande.
2. Uma branch por versão (`vX.Y.Z`), PR para `main`. Merge só com CI ✓.
3. Deploy: <passos>.

## Regras de negócio
- Código: <onde as regras vivem>.
- Documentação: <docs/..., página externa>.
- Testes de referência: <arquivo com valores esperados>.

## Código
- <stack, dependências permitidas, padrões>
- Testes: `<comando>` precisa passar antes do PR.

## Comunicação
- Respostas diretas e curtas, em português.
