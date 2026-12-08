#!/usr/bin/env python3
"""Guarda LGPD (hook PreToolUse do Bash).

Antes de `git commit`, `git push` e `gh pr create|edit`, procura dado pessoal no que
vai sair da máquina: linhas adicionadas no diff, mensagens de commit e texto do PR.
Encontrou: bloqueia (exit 2) e diz onde está, com o valor mascarado.

Detecta por padrão: CPF (com dígito verificador), telefone formatado e e-mail.
Cada projeto ajusta em `.claude/lgpd.conf` (na raiz do repositório):

    bloquear <nome> <regex>    padrão extra a bloquear (ex.: formato de UC do projeto)
    permitir <regex>           valor que casar é ignorado (dados fictícios)
    ignorar-caminho <glob>     arquivo fora da verificação (ex.: tests/dados/*-ficticio.*)

Só biblioteca padrão. Erro interno nunca bloqueia: avisa e libera.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

CONF = os.path.join(".claude", "lgpd.conf")
MAX_ACHADOS = 20
MAX_BYTES = 5_000_000

RE_GIT = re.compile(r"\bgit\b[^;&|\n]*?\s(commit|push)\b")
RE_GH = re.compile(r"\bgh\s+pr\s+(create|edit)\b")
RE_GIT_C = re.compile(r"\bgit\s+-C\s+(\"[^\"]+\"|'[^']+'|\S+)")
RE_CD = re.compile(r"(?:^|&&|;)\s*cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)")
RE_COMMIT = re.compile(r"commit [0-9a-f]{7,}\b")
RE_BODY_FILE =re.compile(r"(?:--body-file|-F)\s+(\"[^\"]+\"|'[^']+'|\S+)")

RE_CPF = re.compile(r"(?<![\d.\-/])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d\-/])")
RE_TEL = re.compile(
    r"\(\d{2}\)\s?9?\d{4}[-\s]?\d{4}(?!\d)"
    r"|\+55\s?\d{2}\s?9?\d{4}[-\s]?\d{4}(?!\d)"
    r"|(?<![\d.\-])\d{2}\s9\d{4}-\d{4}(?!\d)"
)
RE_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

EMAIL_PERMITIDO = re.compile(
    r"@(?:[\w.\-]+\.)?(?:example\.(?:com|org|net)|example|invalid|test|localhost)$"
    r"|@users\.noreply\.github\.com$|^noreply@(?:anthropic|github)\.com$",
    re.IGNORECASE,
)


def cpf_valido(txt):
    d = re.sub(r"\D", "", txt)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def tel_ficticio(txt):
    d = re.sub(r"\D", "", txt)
    if d.startswith("55") and len(d) > 11:
        d = d[2:]
    ddd, num = d[:2], d[2:]
    return ddd == "00" or len(set(num[-8:])) == 1


def mascarar(v):
    if len(v) <= 6:
        return "*" * len(v)
    return v[:3] + "*" * (len(v) - 5) + v[-2:]


def ler_conf(raiz):
    conf = {"bloquear": [], "permitir": [], "ignorar": []}
    caminho = os.path.join(raiz, CONF)
    if not os.path.isfile(caminho):
        return conf
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue
            partes = linha.split(None, 2)
            chave = partes[0]
            try:
                if chave == "bloquear" and len(partes) == 3:
                    conf["bloquear"].append((partes[1], re.compile(partes[2])))
                elif chave == "permitir" and len(partes) >= 2:
                    conf["permitir"].append(re.compile(linha.split(None, 1)[1]))
                elif chave == "ignorar-caminho" and len(partes) >= 2:
                    conf["ignorar"].append(linha.split(None, 1)[1])
                else:
                    aviso(f"{CONF}:{n}: linha não reconhecida, ignorada")
            except re.error as e:
                aviso(f"{CONF}:{n}: regex inválida ({e}), ignorada")
    return conf


def aviso(msg):
    print(f"guarda LGPD: {msg}", file=sys.stderr)


def procurar(texto, conf):
    """Lista (tipo, valor) de dados pessoais em uma linha."""
    achados = []
    for m in RE_CPF.finditer(texto):
        if cpf_valido(m.group()):
            achados.append(("CPF", m.group()))
    for m in RE_TEL.finditer(texto):
        if not tel_ficticio(m.group()):
            achados.append(("telefone", m.group()))
    for m in RE_EMAIL.finditer(texto):
        if not EMAIL_PERMITIDO.search(m.group()):
            achados.append(("e-mail", m.group()))
    for nome, rx in conf["bloquear"]:
        for m in rx.finditer(texto):
            achados.append((nome, m.group()))
    return [(t, v) for t, v in achados if not any(p.search(v) for p in conf["permitir"])]


def git(raiz, *args):
    r = subprocess.run(
        ["git", "-C", raiz, *args], capture_output=True, timeout=20
    )
    return r.stdout[:MAX_BYTES].decode("utf-8", "replace") if r.returncode == 0 else ""


def linhas_do_diff(saida, origem_msg="mensagem de commit"):
    """Gera (arquivo, nº da linha, texto) das linhas adicionadas; texto fora do diff vira mensagem."""
    arquivo, n, dentro_diff = None, 0, False
    for linha in saida.splitlines():
        if linha.startswith("diff --git"):
            dentro_diff, arquivo = True, None
            continue
        if RE_COMMIT.match(linha):
            dentro_diff = False
            continue
        if dentro_diff:
            if linha.startswith("+++ "):
                arquivo = linha[6:] if linha.startswith("+++ b/") else None
            elif linha.startswith("@@"):
                m = re.search(r"\+(\d+)", linha)
                n = int(m.group(1)) if m else 0
            elif linha.startswith("+") and arquivo:
                yield arquivo, n, linha[1:]
                n += 1
        elif linha.startswith("    "):
            yield origem_msg, None, linha[4:]


def sem_aspas(s):
    return s[1:-1] if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'" else s


def raiz_do_repo(cmd, cwd):
    base = cwd
    m = RE_CD.search(cmd)
    if m:
        base = os.path.join(cwd, os.path.expanduser(sem_aspas(m.group(1))))
    m = RE_GIT_C.search(cmd)
    if m:
        base = os.path.join(base, os.path.expanduser(sem_aspas(m.group(1))))
    r = subprocess.run(
        ["git", "-C", base, "rev-parse", "--show-toplevel"], capture_output=True, text=True
    )
    return r.stdout.strip() if r.returncode == 0 else None


def commit_com_all(cmd):
    try:
        tokens = shlex.split(cmd)
    except ValueError:
        tokens = cmd.split()
    if "commit" not in tokens:
        return False
    resto = iter(tokens[tokens.index("commit") + 1:])
    for t in resto:
        if t in ("&&", ";", "||", "|"):
            break
        if t == "--all":
            return True
        if t.startswith("-") and not t.startswith("--"):
            if "a" in t[1:]:
                return True
            if t[-1] in "mFcCt":  # opção curta que recebe valor: pula o valor
                next(resto, None)
        elif t in ("--message", "--file", "--author", "--date", "--template"):
            next(resto, None)
    return False


def coletar(cmd, cwd):
    """Gera (origem, linha, texto) de tudo que o comando vai publicar."""
    for i, linha in enumerate(cmd.splitlines(), 1):
        yield "comando", i, linha
    raiz = raiz_do_repo(cmd, cwd)
    if RE_GH.search(cmd):
        m = RE_BODY_FILE.search(cmd)
        if m:
            caminho = os.path.join(raiz or cwd, sem_aspas(m.group(1)))
            if os.path.isfile(caminho):
                with open(caminho, encoding="utf-8", errors="replace") as f:
                    for i, linha in enumerate(f, 1):
                        yield os.path.basename(caminho), i, linha.rstrip("\n")
    if not raiz:
        return
    acao = RE_GIT.search(cmd)
    if acao and acao.group(1) == "commit":
        yield from linhas_do_diff(git(raiz, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff"))
        if commit_com_all(cmd):
            yield from linhas_do_diff(git(raiz, "diff", "-U0", "--no-color", "--no-ext-diff"))
    elif acao and acao.group(1) == "push":
        saida = git(raiz, "log", "-p", "-U0", "--no-color", "--no-ext-diff", "HEAD", "--not", "--remotes")
        yield from linhas_do_diff(saida)


def verificar(cmd, cwd):
    if not (RE_GIT.search(cmd) or RE_GH.search(cmd)):
        return []
    raiz = raiz_do_repo(cmd, cwd) or cwd
    conf = ler_conf(raiz)
    ignorar = conf["ignorar"] + [CONF.replace(os.sep, "/")]
    achados = []
    for origem, n, texto in coletar(cmd, cwd):
        if any(fnmatch.fnmatch(origem, g) for g in ignorar):
            continue
        for tipo, valor in procurar(texto, conf):
            achados.append((origem, n, tipo, valor))
    vistos, unicos = set(), []
    for a in achados:
        chave = (a[0], a[2], a[3])
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(a)
    return unicos


def main():
    try:
        dados = json.load(sys.stdin)
        cmd = (dados.get("tool_input") or {}).get("command") or ""
        cwd = dados.get("cwd") or os.getcwd()
        achados = verificar(cmd, cwd)
    except Exception as e:  # nunca travar o trabalho por erro do próprio hook
        aviso(f"erro interno ({type(e).__name__}: {e}); verificação não executada.")
        return 0
    if not achados:
        return 0
    linhas = [
        "guarda LGPD: bloqueado. Possível dado pessoal no que vai para o git/GitHub:"
    ]
    for origem, n, tipo, valor in achados[:MAX_ACHADOS]:
        local = f"{origem}:{n}" if n else origem
        linhas.append(f"  {local}  {tipo}  {mascarar(valor)}")
    if len(achados) > MAX_ACHADOS:
        linhas.append(f"  ... e mais {len(achados) - MAX_ACHADOS}")
    linhas += [
        "Troque por dado fictício (e-mail @exemplo.invalid, telefone (00) 90000-0000, CPF inválido).",
        f"Se o valor já é fictício, acrescente 'permitir <regex>' em {CONF} do projeto",
        "(o arquivo entra no diff e fica visível na revisão). Não contorne o hook.",
    ]
    print("\n".join(linhas), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
