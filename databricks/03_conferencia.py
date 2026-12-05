# Databricks notebook source
# MAGIC %md
# MAGIC # Conferência das 11 perguntas
# MAGIC Informe a mesma tabela do notebook 01. As referências são os CSVs agregados do projeto.

# COMMAND ----------

from pathlib import Path
import re
import sys
import pandas as pd
import numpy as np

dbutils.widgets.text("tabela", "", "Tabela Delta (catalogo.esquema.tabela)")
dbutils.widgets.text("referencias", str(Path.cwd().parent / "resultados_pede"), "Diretório dos CSVs locais")
tabela = dbutils.widgets.get("tabela")
if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){2}", tabela):
    raise ValueError("Informe catalogo.esquema.tabela com identificadores simples.")
spark.table(tabela).createOrReplaceTempView("pede")

# COMMAND ----------

# MAGIC %run ./02_consultas

# COMMAND ----------

# O bootstrap usa a mesma ordem das linhas, gerador e semente da análise publicada.
sys.path.insert(0, str(Path.cwd().parent))
from analise_pede import comparacoes
amostra = spark.sql("SELECT ano, fase, faixa, ida FROM perfis ORDER BY ordem_origem").toPandas()
bootstrap = comparacoes(amostra)

# COMMAND ----------

chaves = {
    "qualidade": ["ano"],
    "adequacao": ["ano", "fase", "atraso", "ian"],
    "ida_anual": ["ano"], "ida_fase": ["ano", "fase"], "componentes": ["ano", "fase"],
    "fase5_2025": ["atraso"], "disciplinas_2025": ["disciplinas_validas"],
    "composicao_ida": ["ano"], "comparacoes_ida": ["ano", "grupo"],
    "associacoes": ["ano", "fase", "par"], "engajamento": ["ano", "grupo_ieg"],
    "engajamento_dentro_fase": ["ano", "indicador"],
    "autoavaliacao": ["ano", "fase"], "iaa_anual": ["ano"],
    "ips_por_faixa": ["ano", "grupo"], "psicopedagogia": ["ano", "atraso", "ian"],
    "pv_registro": ["ano", "pv"], "sensibilidade_ipv": ["ano"],
    "multidimensional": ["ano", "perfil"], "prioridade": ["ano", "fase"],
    "sensibilidade_regra": ["ano", "quantil"], "vinculo": ["ano_inicial", "ano_seguinte"],
    "pedras": ["ano", "pedra"], "transicoes": ["ano", "pedra_anterior", "pedra"],
    "movimento_pedras": ["ano"],
}
# A revisão complementar (P11) é conferida por ano e fase contra prioridade.csv.
# A fase 11/2025 permanece na população da regra de acompanhamento.
def conferir(nome, observado, esperado, chave):
    if set(esperado.columns) != set(observado.columns):
        raise AssertionError(f"{nome}: colunas diferentes")
    for campo in chave:
        if pd.api.types.is_string_dtype(esperado[campo].dropna()):
            observado[campo] = observado[campo].map(lambda x: str(x) if pd.notna(x) else x)
    for df in (esperado, observado):
        if df.duplicated(chave).any():
            raise AssertionError(f"{nome}: chave duplicada {chave}")
    ambos = esperado.merge(observado, on=chave, how="outer", indicator=True, suffixes=("_local", "_spark"))
    erros = ambos["_merge"] != "both"
    for c in esperado.columns.difference(chave):
        e, o = ambos[c+"_local"], ambos[c+"_spark"]
        if pd.api.types.is_numeric_dtype(esperado[c]):
            # Os CSVs arredondam os indicadores a cinco casas decimais.
            tol = 0 if pd.api.types.is_integer_dtype(esperado[c]) else 0.0000050001
            iguais = np.isclose(e.astype(float), o.astype(float), rtol=0, atol=tol, equal_nan=True)
        else:
            iguais = e.eq(o) | (e.isna() & o.isna())
        erros |= ~iguais
    if erros.any():
        print(nome, ambos.loc[erros].head(10).to_string(index=False))
    return (nome, len(esperado), len(observado), int(erros.sum()))

referencias = Path(dbutils.widgets.get("referencias"))
resumo = []
for nome, chave in chaves.items():
    esperado = pd.read_csv(referencias / f"{nome}.csv", sep=";", decimal=",", encoding="utf-8-sig")
    observado = bootstrap.copy() if nome == "comparacoes_ida" else spark.table(nome).toPandas()
    resumo.append(conferir(nome, observado, esperado, chave))

esperado = pd.read_csv(referencias / "prioridade.csv", sep=";")[["ano", "fase", "adicionais"]]
observado = spark.sql("SELECT ano, fase, adicionais FROM revisao_complementar").toPandas()
resumo.append(conferir("revisao_complementar", observado, esperado, ["ano", "fase"]))
resultado = pd.DataFrame(resumo, columns=["consulta", "linhas_locais", "linhas_calculadas", "linhas_divergentes"])
display(resultado)
if resultado.linhas_divergentes.sum():
    raise AssertionError("Há divergências. Consulte as amostras acima.")

# COMMAND ----------

display(spark.sql("""SELECT i.ano, i.alunos, i.validos AS ida_validos, i.mediana AS ida_mediana,
       sum(p.sinalizados) AS sinalizados, sum(p.adicionais) AS revisao_complementar
FROM ida_anual i JOIN prioridade p USING (ano)
GROUP BY i.ano, i.alunos, i.validos, i.mediana ORDER BY i.ano"""))
