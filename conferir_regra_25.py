"""Uso: python conferir_regra_25.py "BASE DE DADOS PEDE - DATATHON.xlsx"

Requer openpyxl. Importa as quatro abas em SQLite na memoria.
"""

import re
import sqlite3
import sys
from math import ceil, floor
from pathlib import Path

from openpyxl import load_workbook


def numero(valor):
    try:
        return float(valor)
    except (ValueError, TypeError):
        return None


def carregar_base(arquivo):
    banco = sqlite3.connect(":memory:")
    banco.create_function("floor", 1, floor)
    banco.create_function("ceil", 1, ceil)
    banco.execute("""CREATE TABLE pede (
        ano INTEGER, ra TEXT, fase INTEGER, defasagem REAL, ida REAL, ieg REAL, ian REAL,
        PRIMARY KEY (ano, ra))""")
    livro = load_workbook(arquivo, read_only=True, data_only=True)
    for ano in range(2022, 2026):
        linhas = iter(livro[f"PEDE{ano}"].values)
        campos = list(next(linhas))
        indices = [campos.index(c) for c in
                   ("RA", "Fase", "Defas" if ano == 2022 else "Defasagem", "IDA", "IEG", "IAN")]
        for linha in linhas:
            ra, fase, atraso, ida, ieg, ian = (linha[i] for i in indices)
            if ra is None or not str(ra).strip():
                continue
            codigo = re.match(r"(?:FASE\s+)?(\d+)", str(fase).strip(), re.IGNORECASE)
            fase_num = int(codigo.group(1)) if codigo else None
            if str(fase).strip().upper() == "ALFA":
                fase_num = 0
            banco.execute("INSERT INTO pede VALUES (?, ?, ?, ?, ?, ?, ?)",
                          (ano, str(ra).strip(), fase_num, numero(atraso), numero(ida), numero(ieg), numero(ian)))
    livro.close()
    return banco


def conferir(arquivo):
    banco = carregar_base(arquivo)
    consulta = (Path(__file__).resolve().parent / "sql" / "regra_25.sql").read_text(encoding="utf-8")
    resultados = []
    for instrucao in consulta.split(";"):
        if instrucao.strip():
            cursor = banco.execute(instrucao)
            if cursor.description:
                linhas = cursor.fetchall()
                print([coluna[0] for coluna in cursor.description])
                print(*linhas, sep="\n")
                resultados.append(linhas)
    anuais, fases = resultados
    if [(r[0], r[-1]) for r in anuais] != [(2022, 251), (2023, 251), (2024, 205), (2025, 281)]:
        raise ValueError("Divergencia nos totais anuais da planilha")
    if fases != [(3, 88, 38), (4, 48, 19), (5, 43, 21)]:
        raise ValueError("Divergencia na abertura por fase de 2025")
    consulta_atraso = (Path(__file__).resolve().parent / "sql" / "pergunta_11.sql").read_text(encoding="utf-8")
    cursor = banco.execute(consulta_atraso)
    print([coluna[0] for coluna in cursor.description])
    for linha in cursor:
        print(linha)
    consulta_fases = (Path(__file__).resolve().parent / "sql" / "pergunta_11_fases_2025.sql").read_text(encoding="utf-8")
    cursor = banco.execute(consulta_fases)
    print([coluna[0] for coluna in cursor.description])
    linhas = cursor.fetchall()
    print(*linhas, sep="\n")
    if sum(r[1] for r in linhas) != 296 or sum(r[2] for r in linhas) != 139:
        raise ValueError("Divergencia na distribuicao por fase da pergunta 11")
    historico = (Path(__file__).resolve().parent / "sql" / "pergunta_11_fases_historico.sql").read_text(encoding="utf-8")
    cursor = banco.execute(historico)
    print([coluna[0] for coluna in cursor.description])
    print(*cursor, sep="\n")
    consulta_ian = (Path(__file__).resolve().parent / "sql" / "pergunta_01.sql").read_text(encoding="utf-8")
    for instrucao in consulta_ian.split(";"):
        if instrucao.strip():
            cursor = banco.execute(instrucao)
            print([coluna[0] for coluna in cursor.description])
            print(*cursor, sep="\n")
    banco.close()


if __name__ == "__main__":
    conferir(sys.argv[1])
