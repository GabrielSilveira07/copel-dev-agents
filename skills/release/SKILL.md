---
name: release
description: Fecha uma versão do projeto - calcula o número, atualiza a versão em todos os lugares que o CLAUDE.md lista, escreve a entrada do CHANGELOG, roda os testes e prepara commit e PR. Use quando o usuário pedir release, fechar versão, subir versão ou bump.
argument-hint: "[funcao|correcao|X.Y.Z]"
disable-model-invocation: true
---

# Release

Argumento: $ARGUMENTS (vazio = deduzir pelo conteúdo da mudança).

## 1. Regras do projeto

Do `CLAUDE.md`, extraia:
- **Esquema de versão** (ex.: `MAJOR.FUNÇÃO.CORREÇÃO`) e o que cada número significa.
- **Todos os lugares** onde a versão aparece (arquivos, constantes, títulos, cabeçalhos, CHANGELOG).
- **Convenção de branch e PR** (ex.: uma branch por versão `vX.Y.Z`, PR para `main`).
- **Comando de testes** e condição de merge.

Se algum desses itens não estiver no CLAUDE.md, pergunte antes de seguir.

## 2. Versão

- Versão atual: leia nos lugares listados e confira se todos batem. Divergência = pare e mostre.
- Nova versão: pelo argumento (`funcao` / `correcao` / número explícito) ou, sem argumento, pelo conteúdo (`git log` e diff desde a última versão): função nova sobe o número do meio; só correção sobe o último.
- Confirme com o usuário: `atual → nova`, motivo, e a lista de mudanças que vai para o CHANGELOG.

## 3. Arquivos

1. Branch conforme a convenção (crie se ainda não estiver nela).
2. Atualize a versão em **cada** lugar listado. Depois, `Grep` pela versão antiga para garantir que não sobrou nenhum lugar listado.
3. CHANGELOG: nova entrada no formato e na posição das existentes (copie o padrão da tabela ou lista atual: data, versão, texto). Texto em linguagem do usuário do sistema, sem jargão interno, sem dado real.
4. Rode os testes do projeto. Falhou: pare e mostre.

## 4. Commit e PR

- Mostre o diff resumido e a mensagem de commit proposta (`vX.Y.Z: <principal entrega>`).
- Só faça commit, push e PR depois de o usuário confirmar.
- Descrição do PR: o que mudou (do CHANGELOG), como testar (exemplos/casos novos), checklist do projeto (testes ✓, exemplo novo, dados fictícios).

## 5. Fora do git (opcional)

Se o CLAUDE.md citar página externa de versões ou kanban (Notion etc.) e houver ferramenta disponível, **pergunte** se deve atualizar e mostre o texto antes. Nunca atualize sem confirmação.

## 6. Deploy

Se o CLAUDE.md descrever deploy, liste os passos para o usuário executar depois do merge. Não execute deploy.
