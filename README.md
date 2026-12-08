# copel-dev-agents

Plugin do Claude Code com agentes de desenvolvimento para projetos internos.
Nada de regra de projeto fica aqui: cada agente lê o `CLAUDE.md` do repositório em que está rodando.

| Componente | Tipo | Como usar | O que faz |
|---|---|---|---|
| Guarda LGPD | Hook (automático) | — | Antes de `git commit`, `git push` e `gh pr create/edit`, bloqueia CPF, telefone, e-mail e padrões do projeto no que vai sair da máquina |
| `auditor-dados` | Subagente | "audite os dados desta mudança" | Confere o diff contra a seção de dados do CLAUDE.md (persistência, exposição, logs, retenção, fixtures) |
| `guardiao-regras` | Subagente | "a doc está em dia?" | Regra no código × documentação × testes × CHANGELOG |
| `qa-interface` | Subagente | "roda o QA" | Bateria de testes + exemplos da interface em navegador headless; devolve só as falhas |
| `/copel-dev:nova-funcao` | Skill | `/copel-dev:nova-funcao <descrição>` | Interpretação validada → implementação mínima → exemplo/teste → auditorias |
| `/copel-dev:release` | Skill | `/copel-dev:release [funcao\|correcao\|X.Y.Z]` | Versão em todos os lugares, CHANGELOG, testes, commit e PR (com confirmação) |

## Instalação

### No seu computador (uma vez)

```bash
claude plugin marketplace add GabrielSilveira07/copel-dev-agents
```

```bash
claude plugin install copel-dev@copel-dev-agents
```

Repositório privado: usa as credenciais git da máquina (`gh auth login` ou SSH).

### Em cada projeto

Commitar `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "copel-dev-agents": {
      "source": { "source": "github", "repo": "GabrielSilveira07/copel-dev-agents" }
    }
  },
  "enabledPlugins": {
    "copel-dev@copel-dev-agents": true
  }
}
```

E, opcionalmente, `.claude/lgpd.conf` (modelo em `modelos/lgpd.conf`) com os padrões fictícios e identificadores do projeto.

### Sessões na nuvem (claude.ai/code)

Sessões na nuvem **não** carregam o marketplace do `settings.json` do projeto. Adicione o plugin na conta, em claude.ai → Personalizar → Plugins, e abra uma sessão nova.

## Projeto novo

1. Copie `modelos/CLAUDE.md` para a raiz e preencha. Os agentes procuram as seções pelo título (Dados, Versionamento, Fluxo de trabalho, Regras de negócio, Código).
2. Adicione o `.claude/settings.json` acima.
3. Se houver dado fictício com formato de dado real, crie `.claude/lgpd.conf`.

## Desenvolvimento

```bash
python3 -m unittest -v
```

```bash
claude plugin validate ./
```

Testar localmente sem instalar: `claude --plugin-dir ./`.
Versão em `.claude-plugin/plugin.json`; histórico em `CHANGELOG.md`.
