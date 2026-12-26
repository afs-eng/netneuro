"""Resumo local por agente, categoria e versão. Somente códigos não sensíveis."""

import csv
import json
import re
import sys
from collections import defaultdict
from statistics import median

COLUMNS = "categoria versao agente caso tentativa resultado retrabalho segundos critica".split()
CODE = re.compile(r"[A-Za-z0-9_.-]{1,64}")
RESULTS = ("ok", "falha", "incompleta")


def resumo(arquivo):
    grupos = defaultdict(dict)
    tabela = csv.DictReader(arquivo)
    if tabela.fieldnames != COLUMNS:
        raise ValueError("Cabeçalho incompatível com exemplo.csv")
    for number, row in enumerate(tabela, 2):
        if None in row or any(not CODE.fullmatch(value or "") for value in row.values()):
            raise ValueError(f"Campo inválido na linha {number}")
        key = (row["categoria"], row["versao"], row["agente"])
        case = row["caso"]
        if case in grupos[key] or row["tentativa"] != "1":
            raise ValueError(f"Use uma linha por caso, primeira tentativa, linha {number}")
        if row["resultado"] not in RESULTS or row["critica"] not in ("0", "1"):
            raise ValueError(f"Resultado inválido na linha {number}")
        if not all(re.fullmatch(r"[0-9]+", row[column]) for column in ("retrabalho", "segundos")):
            raise ValueError(f"Informe inteiros não negativos na linha {number}")
        grupos[key][case] = row
    if not grupos:
        raise ValueError("Sem medições")
    for (category, version, agent), cases in sorted(grupos.items()):
        rows = list(cases.values())
        counts = {result: sum(row["resultado"] == result for row in rows) for result in RESULTS}
        sets = [set(value) for key, value in grupos.items() if key[:2] == (category, version)]
        yield {
            "categoria": category,
            "versao": version,
            "agente": agent,
            "casos": sorted(cases),
            "mesmos_casos": len(sets) > 1 and all(value == set(cases) for value in sets),
            "acerto_inicial_pct": round(100 * counts["ok"] / len(rows), 2),
            "retrabalho": sum(int(row["retrabalho"]) for row in rows),
            "mediana_s": median(int(row["segundos"]) for row in rows),
            "bloqueado": any(row["critica"] == "1" for row in rows),
            **counts,
        }


def main():
    if len(sys.argv) != 2:
        sys.exit("Uso: python3 avaliar.py caminho.csv")
    try:
        with open(sys.argv[1], encoding="utf-8-sig", newline="") as arquivo:
            result = list(resumo(arquivo))
    except (OSError, ValueError, csv.Error):
        # Não repetir caminho nem conteúdo inválido potencialmente sensível no terminal.
        sys.exit("CSV inválido ou indisponível; use o cabeçalho do exemplo e códigos técnicos.")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
