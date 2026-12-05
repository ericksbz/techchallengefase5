"""Uso: python analise_pede.py "BASE DE DADOS PEDE - DATATHON.xlsx" [diretorio_saida]

Dependências: numpy, pandas e openpyxl. Exporta apenas dados agregados.
"""
import hashlib
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
PEDRAS = ["Quartzo", "Ágata", "Ametista", "Topázio"]
PARES = {
    "IEG × IDA": ("ieg", "ida"), "IEG × IPV": ("ieg", "ipv"),
    "IAA × IDA": ("iaa", "ida"), "IAA × IEG": ("iaa", "ieg"),
    "IPS × IDA": ("ips", "ida"), "IPS × IEG": ("ips", "ieg"),
    "IDA × IPV": ("ida", "ipv"), "IPS × IPV": ("ips", "ipv"),
    "IPP × IPV": ("ipp", "ipv"), "IAA × IPV": ("iaa", "ipv"),
    "IDA × INDE": ("ida", "inde"), "IEG × INDE": ("ieg", "inde"),
    "IPS × INDE": ("ips", "inde"), "IPP × INDE": ("ipp", "inde"),
}


def chave(x):
    return unicodedata.normalize("NFKD", str(x).strip().lower()).encode("ascii", "ignore").decode()


def nota(x):
    try:
        x = float(x)
        return x if 0 <= x <= 10 else None
    except (ValueError, TypeError):
        return None


def ler(arquivo):
    w = load_workbook(arquivo, read_only=True, data_only=True)
    registros = []
    nomes = {chave(p): p for p in PEDRAS}
    for ano in range(2022, 2026):
        linhas = iter(w[f"PEDE{ano}"].values)
        campos = next(linhas)
        for linha in linhas:
            r = dict(zip(campos, linha))
            if not str(r["RA"] or "").strip():
                continue
            fase = str(r["Fase"]).upper().strip()
            sufixo = "22" if ano == 2022 else str(ano)
            nascimento = r["Ano nasc" if ano==2022 else "Data de Nasc"]
            ano_nasc = re.search(r"(?:19|20)\d{2}",str(nascimento))
            d = dict(ano=ano, ra=str(r["RA"]).strip(), turma=str(r["Fase"]).strip().upper(),
                     fase=0 if fase=="ALFA" else int(re.search(r"\d+", fase).group()),
                     defasagem=int(r["Defas" if ano==2022 else "Defasagem"]),
                     pedra=nomes.get(chave(r["Pedra "+sufixo])),
                     pedra_anterior=nomes.get(chave(r[f"Pedra {ano%100-1}"])),
                     inde=nota(r["INDE "+sufixo]), pv=r["Atingiu PV"],
                     ano_nasc=int(ano_nasc.group()) if ano_nasc else None)
            for c in ("IAN","IDA","IEG","IPS","IPP","IAA","IPV"):
                d[c.lower()] = nota(r.get(c))
            d["ipv_bruto"] = pd.to_numeric(r.get("IPV"), errors="coerce")
            if ano==2025 and d["fase"]==11:
                d.update(ipp=None, ipv=None, ipv_bruto=None)
            for k, antigo in zip(["mat","por","ing"],["Matem","Portug","Inglês"]):
                d[k] = nota(r[antigo if ano==2022 else k.title()])
            registros.append(d)
    w.close()
    df = pd.DataFrame(registros)
    assert not df.duplicated(["ano","ra"]).any()
    return df


class Quantil:
    q = 0.5

    def __init__(self):
        self.valores = []

    def step(self, x):
        if x is not None:
            self.valores.append(x)

    def finalize(self):
        if self.valores:
            return float(np.quantile(self.valores, self.q))


class Quartil(Quantil):
    q = 0.25


class Spearman:
    def __init__(self):
        self.pares = []

    def step(self, x, y):
        if x is not None and y is not None:
            self.pares.append((x,y))

    def finalize(self):
        if len(self.pares)>=3:
            ranks = pd.DataFrame(self.pares).rank()
            if (ranks.nunique()>1).all():
                return float(ranks[0].corr(ranks[1]))


def comparacoes(df):
    rng = np.random.default_rng(42)
    rows = []
    for ano in [2023, 2024, 2025]:
        anterior, atual = (df[df.ano==y] for y in [ano-1,ano])
        coluna = "faixa" if ano==2025 else "fase"
        grupos = sorted(set(anterior[coluna]) & set(atual[coluna]), key=str)
        for grupo in ["Todas",*grupos]:
            amostras = [f if grupo=="Todas" else f[f[coluna]==grupo] for f in (anterior,atual)]
            a,b = [f.ida.dropna().to_numpy() for f in amostras]
            if not len(a) or not len(b):
                continue
            delta = np.median(b)-np.median(a)
            lo = hi = np.nan
            if min(len(a),len(b))>=10:
                sims = np.zeros(2000)
                for x,sinal in [(a,-1),(b,1)]:
                    sims += sinal*np.median(rng.choice(x,(len(sims),len(x))),axis=1)
                lo,hi = np.quantile(sims,[.025,.975])
            rows.append([ano,grupo,len(a),len(b),len(amostras[0]),len(amostras[1]),
                         np.median(a),np.median(b),delta,lo,hi])
    return pd.DataFrame(rows,columns="ano grupo n_antes n_depois total_antes total_depois med_antes med_depois delta p025 p975".split())


def executar(arquivo, destino):
    destino.mkdir(parents=True,exist_ok=True)
    db = sqlite3.connect(":memory:")
    db.create_aggregate("med",1,Quantil)
    db.create_aggregate("q25",1,Quartil)
    db.create_aggregate("rho",2,Spearman)
    dados = ler(arquivo)
    dados.to_sql("alunos",db,index=False)
    db.executescript((ROOT/"sql"/"analise_pede.sql").read_text(encoding="utf-8"))
    def sql(query):
        return pd.read_sql_query(query,db)
    tabelas = {v:sql(f"SELECT * FROM {v}") for v in
               "adequacao componentes pv_registro autoavaliacao psicopedagogia multidimensional pedras transicoes prioridade".split()}
    df = sql("SELECT * FROM perfis")
    testes = comparacoes(df)
    tabelas["comparacoes_ida"] = testes
    anual = sql("""SELECT ano,COUNT(*) AS alunos,COUNT(ida) AS validos,med(ida) AS mediana,
        q25(ida) AS q1,-q25(-ida) AS q3,med(COALESCE(ida,0)) AS limite_inferior,
        med(COALESCE(ida,10)) AS limite_superior FROM perfis GROUP BY ano""")
    fase5 = sql("""SELECT atraso,COUNT(*) AS alunos,med(ida) AS ida_med,med(ieg) AS ieg_med,
        SUM(sinal) AS sinalizados FROM classificados WHERE ano=2025 AND fase=5 GROUP BY atraso""")
    testes_regra = []
    for ano,g in df.groupby("ano"):
        completos = g.dropna(subset=["ida","ieg","defasagem"])
        for q in [.20,.25,.30]:
            a,e = completos[["ida","ieg"]].quantile(q)
            flag = (completos.defasagem<0)&((completos.ida<=a)|(completos.ieg<=e))
            testes_regra.append([ano,q,a,e,len(completos),int(flag.sum())])
    sens = pd.DataFrame(testes_regra,columns=["ano","quantil","corte_ida","corte_ieg","validos","sinalizados"])
    tabelas.update(ida_anual=anual,fase5_2025=fase5,sensibilidade_regra=sens)
    associacoes = []
    for par,(x,y) in PARES.items():
        exclusao = "AND NOT (ano=2025 AND fase=11)" if y=="inde" else ""
        for por_fase in [False,True]:
            fase = "fase" if por_fase else "'Todas'"
            grupos = "ano,fase" if por_fase else "ano"
            associa = sql(f"""SELECT ano,{fase} AS fase,COUNT(*) AS n,rho({x},{y}) AS rho
                 FROM perfis WHERE {x} IS NOT NULL AND {y} IS NOT NULL {exclusao}
                 GROUP BY {grupos}""")
            associacoes.append(associa.assign(par=par))
    cor = pd.concat(associacoes,ignore_index=True)
    tabelas["associacoes"] = cor
    por_dentro = []
    for ano,g in df.groupby("ano"):
        for y in ["ida","ipv"]:
            pares = g[["fase","ieg",y]].dropna().copy()
            for indicador in ["ieg",y]:
                postos = pares.groupby("fase")[indicador].rank(pct=True)
                pares[indicador] = postos-postos.groupby(pares.fase).transform("mean")
            por_dentro.append([ano,y,len(pares),pares.ieg.corr(pares[y])])
    tabelas["engajamento_dentro_fase"] = pd.DataFrame(por_dentro,columns=["ano","indicador","pares","correlacao_postos_centrados"])
    resumo = cor[cor.fase=="Todas"].pivot(index="par",columns="ano",values="rho").reset_index()
    ips = sql("""WITH cortes_ips AS (SELECT ano,q25(ips) AS q1,-q25(-ips) AS q3 FROM perfis GROUP BY ano),
       grupos AS (SELECT p.*,CASE WHEN ips<=q1 THEN 'Inferior' WHEN ips>=q3 THEN 'Superior'
       ELSE 'Intermediário' END AS grupo FROM perfis p JOIN cortes_ips USING (ano) WHERE ips IS NOT NULL)
       SELECT ano,grupo,COUNT(*) AS alunos,COUNT(ida) AS n_ida,med(ida) AS ida_med,
       COUNT(ieg) AS n_ieg,med(ieg) AS ieg_med FROM grupos GROUP BY ano,grupo""")
    tab_iaa = sql("""SELECT ano,COUNT(*) AS pares,med(iaa-ida) AS dif_med,
        SUM(iaa-ida>=2) AS iaa_maior_2,SUM(ida-iaa>=2) AS ida_maior_2
        FROM perfis WHERE iaa IS NOT NULL AND ida IS NOT NULL GROUP BY ano""")
    trans = tabelas["transicoes"].copy()
    ordem = {p:i for i,p in enumerate(PEDRAS)}
    mov = trans.pedra.map(ordem)-trans.pedra_anterior.map(ordem)
    trans["movimento"] = np.select([mov>0,mov<0],["Subiu","Desceu"],default="Mesma pedra")
    fluxo = trans.pivot_table(index="ano",columns="movimento",values="alunos",aggfunc="sum").reset_index()
    tabelas.update(ips_por_faixa=ips,iaa_anual=tab_iaa,movimento_pedras=fluxo)
    tabelas["engajamento"] = sql("""WITH limites AS (
        SELECT ano,q25(ieg) AS baixo,-q25(-ieg) AS alto FROM perfis GROUP BY ano)
        SELECT ano,CASE WHEN ieg<=baixo THEN 'Inferior' WHEN ieg>=alto THEN 'Superior'
            ELSE 'Intermediário' END AS grupo_ieg,COUNT(*) AS alunos,COUNT(ida) AS n_ida,
            med(ida) AS ida_med,COUNT(ipv) AS n_ipv,med(ipv) AS ipv_med
        FROM perfis JOIN limites USING(ano) WHERE ieg IS NOT NULL GROUP BY ano,grupo_ieg""")
    assert not tabelas["engajamento"].duplicated(["ano","grupo_ieg"]).any()
    tabelas["vinculo"] = sql("""SELECT a.ano AS ano_inicial,b.ano AS ano_seguinte,COUNT(*) AS ra_comum,
        COUNT(CASE WHEN a.ano_nasc=b.ano_nasc THEN 1 END) AS mesmo_ano_nascimento,
        COUNT(CASE WHEN a.ano_nasc<>b.ano_nasc THEN 1 END) AS anos_incompativeis
        FROM alunos a JOIN alunos b ON b.ra=a.ra AND b.ano=a.ano+1
        GROUP BY a.ano,b.ano""")
    tabelas["qualidade"] = sql("""SELECT ano, COUNT(*) AS alunos, COUNT(ida) AS ida,
        COUNT(ieg) AS ieg,COUNT(iaa) AS iaa,COUNT(ips) AS ips,COUNT(ipp) AS ipp,
        COUNT(ipv) AS ipv, SUM(CASE WHEN ipv_bruto>10 THEN 1 ELSE 0 END) AS ipv_acima_10,
        COUNT(inde) AS inde,COUNT(pedra) AS pedra,COUNT(pv) AS registro_pv
        FROM perfis GROUP BY ano""")
    comum = df[df.ano.isin([2024,2025]) & df.faixa.isin(["ALFA","1","2","3","4","5","6","7"])].dropna(subset=["ida"]).copy()
    pesos = comum[comum.ano==2024].faixa.value_counts(normalize=True)
    ajuste = []
    for ano,g in comum.groupby("ano"):
        g = g.sort_values("ida")
        peso = g.faixa.map(pesos)/g.groupby("faixa").ida.transform("size")
        assert np.isclose(peso.sum(),1)
        ajuste.append([ano,len(g),g.ida.median(),g.loc[peso.cumsum()>=.5,"ida"].iloc[0],
                       np.average(g.ida,weights=peso)])
    tabelas["composicao_ida"] = pd.DataFrame(ajuste,columns=["ano","validos","mediana_observada","mediana_padronizada","media_padronizada"])
    auditoria = df[(df.ano==2025)&(df.fase!=11)].copy()
    notas = auditoria[["mat","por","ing"]]
    auditoria["disciplinas_validas"] = notas.count(axis=1)
    auditoria["erro"] = (notas.mean(axis=1)-auditoria.ida).abs()
    tabelas["disciplinas_2025"] = auditoria.groupby("disciplinas_validas").agg(
        alunos=("ida","size"),diferenca_mediana=("erro","median"),
        dentro_de_005=("erro",lambda x:(x<=.050000001).sum())).reset_index()
    cob = sql("""SELECT ano,rho(ieg,ipv) AS ieg_estrito,rho(ieg,ipv_bruto) AS ieg_numerico,
        rho(ida,ipv) AS ida_estrito,rho(ida,ipv_bruto) AS ida_numerico
        FROM perfis GROUP BY ano""")
    tabelas["sensibilidade_ipv"] = cob
    fase_ano = (ROOT/"sql"/"pergunta_02.sql").read_text(encoding="utf-8")
    db.execute("CREATE TEMP VIEW pede AS SELECT * FROM alunos")
    tabelas["ida_fase"] = sql(fase_ano)
    for (ano,fase),g in df.groupby(["ano","fase"]):
        linha = tabelas["ida_fase"].query("ano==@ano and fase==@fase").iloc[0]
        assert linha.validas == g.ida.count() and linha.total == len(g)
        if linha.validas:
            assert abs(linha.mediana-g.ida.median())<=0.005001
    for ano,g in df.groupby("ano"):
        assert t_count(tabelas["engajamento"],ano)==g.ieg.count()
        assert t_count(tabelas["pedras"],ano)==len(g)
    prioridade = tabelas["prioridade"].groupby("ano",as_index=False)[["alunos","validos","sinalizados","adicionais"]].sum()
    assert prioridade.sinalizados.tolist()==[251,251,205,281] and prioridade.adicionais.tolist()==[97,57,46,139]
    assert anual.validos.tolist()==[860,937,1055,1062] and np.allclose(anual.mediana,[6.3,6.8,6.75,6.15])
    assert int(sql("SELECT COUNT(*) n FROM classificados WHERE ano=2025 AND fase IN (3,4,5) AND sinal=1 AND perfil='Ambos baixos'").n[0])==78
    assert df.groupby("ano").size().tolist()==[860,1014,1156,1062]
    assert (df.ian==np.select([df.defasagem>=0,df.defasagem>=-2],[10,5],default=2.5)).all()
    assert (fase5.alunos.sum(),fase5.loc[fase5.atraso=="2+ atrás","alunos"].iloc[0])==(107,60)
    assert (sens[sens.quantil==.25].sinalizados.to_numpy()==prioridade.sinalizados.to_numpy()).all()
    for nome,t in tabelas.items():
        t.to_csv(destino/f"{nome}.csv",index=False,encoding="utf-8-sig",sep=";",decimal=",",float_format="%.5f")
    from relatorio_pede import relatorio
    relatorio(destino,tabelas,resumo,prioridade,arquivo,hashlib.sha256(arquivo.read_bytes()).hexdigest())
    db.close()


def t_count(tabela, ano):
    return tabela.loc[tabela.ano==ano,"alunos"].sum()


if __name__=="__main__":
    executar(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/"resultados_pede")
