"""Regressões sintéticas do avaliador; sem rede ou dependências externas."""

import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

from avaliar import resumo

HEADER = "categoria,versao,agente,caso,tentativa,resultado,retrabalho,segundos,critica\n"
SCRIPTS = Path(__file__).resolve().parent


class ResumoTests(unittest.TestCase):
    def evaluate(self, rows):
        return list(resumo(io.StringIO(HEADER + rows)))

    def test_example(self):
        rows = (
            "agenda,v1,ficticio-a,reserva,1,ok,0,30,0\n"
            "agenda,v1,ficticio-a,negado,1,ok,0,35,0\n"
            "agenda,v1,ficticio-a,concorrencia,1,falha,1,60,0\n"
            "agenda,v1,ficticio-b,reserva,1,ok,0,28,0\n"
            "agenda,v1,ficticio-b,negado,1,falha,2,55,1\n"
            "agenda,v1,ficticio-b,concorrencia,1,incompleta,0,70,0\n"
        )
        first, second = self.evaluate(rows)
        self.assertEqual(first["acerto_inicial_pct"], 66.67)
        self.assertEqual(first["mediana_s"], 35)
        self.assertTrue(first["mesmos_casos"])
        self.assertFalse(first["bloqueado"])
        self.assertTrue(second["bloqueado"])
        self.assertEqual(second["incompleta"], 1)

    def test_different_case_sets_are_not_comparable(self):
        rows = "agenda,v1,a,x,1,ok,0,1,0\nagenda,v1,b,y,1,ok,0,1,0\n"
        self.assertTrue(all(not row["mesmos_casos"] for row in self.evaluate(rows)))

    def test_single_agent_is_not_a_comparison(self):
        self.assertFalse(self.evaluate("agenda,v1,a,x,1,ok,0,1,0\n")[0]["mesmos_casos"])

    def test_category_and_version_stay_separate(self):
        rows = (
            "agenda,v1,a,x,1,ok,0,1,0\n"
            "agenda,v2,b,x,1,ok,0,1,0\n"
            "clinica,v1,b,x,1,ok,0,1,0\n"
        )
        result = self.evaluate(rows)
        self.assertEqual(len(result), 3)
        self.assertTrue(all(not row["mesmos_casos"] for row in result))

    def test_invalid_input_is_rejected_without_echoing_contents(self):
        valid = "agenda,v1,a,x,1,ok,0,1,0\n"
        samples = (
            HEADER,
            "coluna-errada\n",
            HEADER + valid + valid,
            HEADER + valid.replace(",1,ok,", ",2,ok,"),
            HEADER + valid.replace(",ok,", ",talvez,"),
            HEADER + valid.replace(",0,1,0", ",-1,1,0"),
            HEADER + valid.replace(",0,1,0", ",0,1.5,0"),
            HEADER + valid.replace(",0,1,0", ",0,1,2"),
            HEADER + "agenda,v1,a,x,1,ok,0,1\n",
            HEADER + "agenda,v1,a,x,1,ok,0,1,0,extra\n",
            HEADER + valid.replace(",a,", ",email@example.invalid,"),
            HEADER + valid.replace(",a,", ",nome sigiloso,"),
            HEADER + valid.replace(",a,", "," + "a" * 65 + ","),
        )
        for sample in samples:
            with self.subTest(sample=sample):
                with self.assertRaises(ValueError) as raised:
                    list(resumo(io.StringIO(sample)))
                self.assertNotIn("email@example.invalid", str(raised.exception))
                self.assertNotIn("nome sigiloso", str(raised.exception))

    def test_cli_example(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "avaliar.py"), str(SCRIPTS / "exemplo.csv")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)[0]["acerto_inicial_pct"], 66.67)
        self.assertEqual(result.stderr, "")

    def test_cli_error_does_not_echo_path(self):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / "avaliar.py"),
             str(SCRIPTS / "inexistente-email@example.invalid" / "casos.csv")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("CSV inválido ou indisponível", result.stderr)
        self.assertNotIn("email@example.invalid", result.stderr)


if __name__ == "__main__":
    unittest.main()
