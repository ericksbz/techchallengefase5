"""Uso: python conferir_ida.py planilha.xlsx > pergunta_02_distribuicao.csv"""

import csv
import sys
from contextlib import closing
from pathlib import Path

from conferir_regra_25 import carregar_base


def exportar(arquivo, saida):
    consulta = (Path(__file__).resolve().parent / "sql" / "pergunta_02.sql").read_text(encoding="utf-8")
    with closing(carregar_base(arquivo)) as banco:
        cursor = banco.execute(consulta)
        tabela = csv.writer(saida, delimiter=";")
        tabela.writerow(coluna[0] for coluna in cursor.description)
        for ano, fase, *valores in cursor:
            rotulo = {-1: "Todas", 0: "ALFA"}.get(fase, fase)
            tabela.writerow([ano, rotulo, *(str(v).replace(".", ",") if isinstance(v, float)
                                            else v for v in valores)])


if __name__ == "__main__":
    exportar(sys.argv[1], sys.stdout)
