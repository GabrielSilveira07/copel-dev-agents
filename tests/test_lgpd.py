import json
import os
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import lgpd  # noqa: E402

SCRIPT = os.path.join(AQUI, "..", "hooks", "lgpd.sh")
CONF_VAZIA = {"bloquear": [], "permitir": [], "ignorar": []}

CPF_OK = "529.982.247-25"      # dígito verificador válido (exemplo público clássico)
CPF_RUIM = "123.456.789-00"    # dígito inválido


def tipos(texto, conf=CONF_VAZIA):
    return [t for t, _ in lgpd.procurar(texto, conf)]


class Deteccao(unittest.TestCase):
    def test_cpf(self):
        self.assertEqual(tipos(f"cpf {CPF_OK}"), ["CPF"])
        self.assertEqual(tipos("cpf 52998224725"), ["CPF"])
        self.assertEqual(tipos(f"cpf {CPF_RUIM}"), [])
        self.assertEqual(tipos("000.000.000-00"), [])

    def test_telefone(self):
        self.assertEqual(tipos("(41) 98765-4321"), ["telefone"])
        self.assertEqual(tipos("+55 41 98765-4321"), ["telefone"])
        self.assertEqual(tipos("41 98765-4321"), ["telefone"])
        self.assertEqual(tipos("(00) 98765-4321"), [])
        self.assertEqual(tipos("(41) 99999-9999"), [])
        self.assertEqual(tipos("SS 01.90000001 UC 1234567890"), [])

    def test_email(self):
        self.assertEqual(tipos("fulano@gmail.com"), ["e-mail"])
        for ok in ("a@exemplo.invalid", "x@example.com", "y@teste.test",
                   "noreply@anthropic.com", "1+u@users.noreply.github.com"):
            self.assertEqual(tipos(ok), [], ok)

    def test_conf_permitir_e_bloquear(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, ".claude"))
            with open(os.path.join(d, ".claude", "lgpd.conf"), "w", encoding="utf-8") as f:
                f.write("# comentário\n"
                        r"permitir \(41\) 9?0000-" "\n"
                        r"bloquear UC (?<!\d)1\d{9}(?!\d)" "\n"
                        "ignorar-caminho tests/dados/*\n"
                        "linha estranha\n")
            conf = lgpd.ler_conf(d)
        self.assertEqual(tipos("(41) 90000-0901", conf), [])
        self.assertEqual(tipos("UC 1234567890", conf), ["UC"])
        self.assertEqual(conf["ignorar"], ["tests/dados/*"])

    def test_mascara(self):
        self.assertEqual(lgpd.mascarar("fulano@gmail.com"), "ful***********om")

    def test_commit_com_all(self):
        self.assertTrue(lgpd.commit_com_all('git commit -am "x"'))
        self.assertTrue(lgpd.commit_com_all("git commit --all -m x"))
        self.assertFalse(lgpd.commit_com_all('git commit -m "-a nada"'))
        self.assertFalse(lgpd.commit_com_all("git commit -m x && git status -a"))


class PontaAPonta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@exemplo.invalid")
        self.g("config", "user.name", "Teste")

    def tearDown(self):
        self.tmp.cleanup()

    def g(self, *args):
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def escrever(self, nome, texto):
        caminho = os.path.join(self.repo, nome)
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)

    def hook(self, comando, cwd=None):
        entrada = json.dumps({"tool_name": "Bash", "cwd": cwd or self.repo,
                              "tool_input": {"command": comando}})
        r = subprocess.run(["sh", SCRIPT], input=entrada, capture_output=True, text=True)
        return r.returncode, r.stderr

    def test_ignora_outros_comandos(self):
        self.assertEqual(self.hook("ls -la")[0], 0)
        self.assertEqual(self.hook("git status")[0], 0)

    def test_bloqueia_commit_com_cpf(self):
        self.escrever("a.txt", f"cliente {CPF_OK}\n")
        self.g("add", "a.txt")
        codigo, err = self.hook('git commit -m "teste"')
        self.assertEqual(codigo, 2)
        self.assertIn("a.txt:1", err)
        self.assertNotIn(CPF_OK, err)

    def test_libera_ficticio_e_caminho_ignorado(self):
        self.escrever(".claude/lgpd.conf", "ignorar-caminho dados/*\n")
        self.escrever("dados/base.csv", f"{CPF_OK}\n")
        self.escrever("b.txt", "contato a@exemplo.invalid (00) 90000-0000\n")
        self.g("add", ".")
        self.assertEqual(self.hook("git commit -m ok")[0], 0)

    def test_mensagem_do_commit(self):
        self.escrever("c.txt", "nada\n")
        self.g("add", "c.txt")
        codigo, _ = self.hook('git commit -m "ligar para (41) 98765-4321"')
        self.assertEqual(codigo, 2)

    def test_commit_all_ve_alteracao_nao_preparada(self):
        self.escrever("d.txt", "v1\n")
        self.g("add", "d.txt")
        self.g("commit", "-qm", "v1")
        self.escrever("d.txt", "v1\nfulano@gmail.com\n")
        self.assertEqual(self.hook('git commit -m "x"')[0], 0)
        self.assertEqual(self.hook('git commit -am "x"')[0], 2)

    def test_push_ve_commits_locais(self):
        self.escrever("e.txt", f"{CPF_OK}\n")
        self.g("add", "e.txt")
        self.g("commit", "-qm", "local")
        codigo, err = self.hook("git push -u origin main")
        self.assertEqual(codigo, 2)
        self.assertIn("e.txt:1", err)

    def test_git_C_e_cd(self):
        self.escrever("f.txt", "fulano@gmail.com\n")
        self.g("add", "f.txt")
        fora = os.path.dirname(self.repo)
        self.assertEqual(self.hook(f'git -C "{self.repo}" commit -m x', cwd=fora)[0], 2)
        self.assertEqual(self.hook(f'cd "{self.repo}" && git commit -m x', cwd=fora)[0], 2)

    def test_pr_body_file(self):
        self.escrever("corpo.md", "Cliente: fulano@gmail.com\n")
        codigo, _ = self.hook("gh pr create --title t --body-file corpo.md")
        self.assertEqual(codigo, 2)

    def test_fora_de_repo_nao_quebra(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.hook("git commit -m x", cwd=d)[0], 0)


if __name__ == "__main__":
    unittest.main()
