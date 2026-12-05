# Databricks notebook source
# MAGIC %md
# MAGIC # Ingestão PEDE 2022–2025
# MAGIC Informe o XLSX no Volume e uma tabela Delta dedicada ao projeto.

# COMMAND ----------

from pathlib import Path
import hashlib
import sys
import re

dbutils.widgets.text("arquivo", "", "Caminho do XLSX em /Volumes")
dbutils.widgets.text("tabela", "", "Tabela de destino (catalogo.esquema.tabela)")
arquivo = Path(dbutils.widgets.get("arquivo"))
tabela = dbutils.widgets.get("tabela")
if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){2}", tabela):
    raise ValueError("Informe catalogo.esquema.tabela com identificadores simples.")
if not arquivo.is_file():
    raise FileNotFoundError(arquivo)

# COMMAND ----------

sys.path.insert(0, str(Path.cwd().parent))
from analise_pede import ler

digest = hashlib.sha256(arquivo.read_bytes()).hexdigest()
if digest != "5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4":
    raise ValueError(f"Planilha diferente da usada no relatório local. SHA-256 encontrado: {digest}")

dados = ler(arquivo)
dados["ordem_origem"] = range(len(dados))
schema = """ano INT, ra STRING, turma STRING, fase INT, defasagem INT, pedra STRING,
pedra_anterior STRING, inde DOUBLE, pv STRING, ano_nasc INT, ian DOUBLE, ida DOUBLE,
ieg DOUBLE, ips DOUBLE, ipp DOUBLE, iaa DOUBLE, ipv DOUBLE, ipv_bruto DOUBLE,
mat DOUBLE, por DOUBLE, ing DOUBLE, ordem_origem INT"""
import pandas as pd

colunas = [campo.strip().split()[0] for campo in schema.split(",")]
def linhas():
    for linha in dados[colunas].itertuples(index=False, name=None):
        yield tuple(None if pd.isna(v) else int(v) if c == "ano_nasc" else v
                    for c, v in zip(colunas, linha))

alunos = spark.createDataFrame(list(linhas()), schema)
if alunos.count() != 4092 or alunos.select("ano", "ra").distinct().count() != 4092:
    raise ValueError("Quantidade ou unicidade de aluno por edição divergente.")
alunos.write.format("delta").mode("overwrite").saveAsTable(tabela)
display(spark.table(tabela).groupBy("ano").count().orderBy("ano"))
