---
name: nova-funcao
description: Conduz uma função nova ou mudança de regra do pedido ao PR, seguindo o fluxo de trabalho do CLAUDE.md do projeto - interpretação validada antes de codar, mudança mínima, exemplo e teste, auditoria de dados e regras. Use quando pedirem uma função nova, uma regra nova ou mudança de comportamento que não seja correção pontual.
argument-hint: "<descrição da função>"
---

# Nova função

Pedido: $ARGUMENTS

Siga as etapas em ordem. Não pule a etapa 2.

## 1. Contexto

- Leia o `CLAUDE.md` do projeto: princípios, regras de dados, fluxo de trabalho, padrões de código e de teste.
- Localize no código onde a função entra. Prefira estender o que existe a criar módulo novo.
- Se o pedido citar documento de processo ou regra (docs/, Notion), leia.

## 2. Interpretação (pare aqui e espere aprovação)

Apresente ao usuário, e só isso:

**Entendimento:** 1 a 3 linhas.

| Situação / entrada | Comportamento proposto | Fonte (pedido, doc, regra existente) |
|---|---|---|

**Impacto:** arquivos que mudam, dados que passam a ser gravados ou expostos, regras existentes afetadas.

**Perguntas:** só as que mudam o resultado, numeradas, com a sua sugestão de resposta em cada uma.

Não escreva código antes da aprovação. Se a resposta mudar a interpretação, refaça a tabela.

## 3. Implementação

- Mudança mínima, preservando a arquitetura e os padrões do projeto.
- Crie a branch como o CLAUDE.md manda; se não mandar, `feat/<nome-curto>`.
- Toda situação da tabela da etapa 2 vira exemplo e/ou teste, no formato que o projeto exige (exemplo carregável, valor esperado, teste de backend).
- Dados de exemplo sempre fictícios.

## 4. Verificação

1. Rode os testes do projeto. Corrija até passar.
2. Use o agente `auditor-dados` se a mudança tocou banco, API, logs, exportação ou exemplos.
3. Use o agente `guardiao-regras` se a mudança tocou regra de negócio.
4. Use o agente `qa-interface` se a mudança tocou interface.
5. Resolva os achados que bloqueiam; liste os demais.

## 5. Entrega

Resumo curto: o que mudou, testes (passou/falhou com números), achados pendentes, e o que falta para versão. Para fechar versão, sugira `/copel-dev:release`. Não faça commit, push nem PR sem o usuário pedir.
