-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Consultas das 11 perguntas
-- MAGIC Execute o notebook 03 para vincular a tabela Delta e conferir todas as saídas.

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW perfis AS
SELECT *, CASE WHEN defasagem <= -2 THEN '2+ atrás' WHEN defasagem=-1 THEN '1 atrás'
               WHEN defasagem=0 THEN 'Em dia' ELSE 'Adiantado' END AS atraso,
       CASE WHEN ano=2024 AND fase=7 AND turma='7E' THEN 'Casa'
            WHEN ano=2025 AND fase=11 THEN 'Casa'
            WHEN ano=2025 THEN CASE WHEN fase<=1 THEN 'ALFA' WHEN fase<=5 THEN CAST(fase-1 AS STRING)
                  WHEN fase<=7 THEN '5' WHEN fase<=9 THEN '6' WHEN fase=10 THEN '7' END
            WHEN fase=0 THEN 'ALFA' ELSE CAST(fase AS STRING) END AS faixa
FROM pede;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW cortes AS
SELECT ano, percentile(ida, 0.25) AS a, percentile(ieg, 0.25) AS e FROM perfis
WHERE ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL GROUP BY ano;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW classificados AS
SELECT p.*, CASE WHEN ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL
                 THEN CAST(defasagem<0 AND (ida<=a OR ieg<=e) AS INTEGER) END AS sinal,
       CASE WHEN ida<=a AND ieg<=e THEN 'Ambos baixos' WHEN ida<=a THEN 'Só IDA baixo'
            WHEN ieg<=e THEN 'Só IEG baixo' ELSE 'Ambos acima' END AS perfil
FROM perfis p JOIN cortes USING (ano);

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW qualidade AS
SELECT ano, COUNT(*) AS alunos, COUNT(ida) AS ida,
        COUNT(ieg) AS ieg,COUNT(iaa) AS iaa,COUNT(ips) AS ips,COUNT(ipp) AS ipp,
        COUNT(ipv) AS ipv, SUM(CASE WHEN ipv_bruto>10 THEN 1 ELSE 0 END) AS ipv_acima_10,
        COUNT(inde) AS inde,COUNT(pedra) AS pedra,COUNT(pv) AS registro_pv
        FROM perfis GROUP BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 1. Defasagem e IAN

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW adequacao AS
SELECT ano,fase,atraso,ian,COUNT(*) AS alunos,COUNT(ida) AS ida_validos,median(ida) AS ida_med
FROM perfis GROUP BY ano,fase,atraso,ian;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 2. Evolução e composição do IDA

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW ida_anual AS
SELECT ano,COUNT(*) AS alunos,COUNT(ida) AS validos,median(ida) AS mediana,
        percentile(ida, 0.25) AS q1,-percentile(-ida, 0.25) AS q3,median(COALESCE(ida,0)) AS limite_inferior,
        median(COALESCE(ida,10)) AS limite_superior FROM perfis GROUP BY ano;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW componentes AS
SELECT ano, fase, COUNT(*) AS alunos, COUNT(mat) AS n_mat, median(mat) AS matematica,
       COUNT(por) AS n_por, median(por) AS portugues, COUNT(ing) AS n_ing, median(ing) AS ingles
FROM perfis GROUP BY ano,fase;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW fase5_2025 AS
SELECT atraso,COUNT(*) AS alunos,median(ida) AS ida_med,median(ieg) AS ieg_med,
        SUM(sinal) AS sinalizados FROM classificados WHERE ano=2025 AND fase=5 GROUP BY atraso;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW ida_fase AS
WITH grupos AS (
    SELECT ano, fase, ida FROM pede
    UNION ALL
    SELECT ano, -1, ida FROM pede
), cobertura AS (
    SELECT ano, fase, COUNT(*) AS total FROM grupos GROUP BY ano, fase
), ordenados AS (
    SELECT ano, fase, ida, ROW_NUMBER() OVER (PARTITION BY ano, fase ORDER BY ida) AS pos,
           COUNT(*) OVER (PARTITION BY ano, fase) AS n
    FROM grupos WHERE ida BETWEEN 0 AND 10
), quantis AS (SELECT * FROM VALUES (0.25), (0.50), (0.75) AS t(q)),
posicoes AS (
    SELECT ordenados.*, q, 1 + q * (n - 1) AS alvo FROM ordenados CROSS JOIN quantis
), interpolados AS (
    SELECT ano, fase, n, q,
           MAX(CASE WHEN pos = FLOOR(alvo) THEN ida END) * (1 - (alvo - FLOOR(alvo))) +
           MAX(CASE WHEN pos = CEIL(alvo) THEN ida END) * (alvo - FLOOR(alvo)) AS valor
    FROM posicoes GROUP BY ano, fase, n, q, alvo
), resumo AS (
    SELECT c.ano, c.fase, c.total, COALESCE(MAX(i.n), 0) AS validas,
           MAX(CASE WHEN q = 0.25 THEN valor END) AS q1,
           MAX(CASE WHEN q = 0.50 THEN valor END) AS mediana,
           MAX(CASE WHEN q = 0.75 THEN valor END) AS q3
    FROM cobertura c LEFT JOIN interpolados i ON i.ano = c.ano AND i.fase = c.fase
    GROUP BY c.ano, c.fase, c.total
), comparacao AS (
    SELECT atual.*, ROUND(atual.mediana - anterior.mediana, 10) AS variacao
    FROM resumo atual LEFT JOIN resumo anterior
      ON anterior.ano = atual.ano - 1 AND anterior.fase = atual.fase
)
-- O SQLite de referência arredonda a representação binária das notas.
-- Escalar por 2^53 preserva o lado do meio centésimo nos empates aparentes.
, arredondados AS (
    SELECT *, transform(array(q1, mediana, q3), x ->
        ((cast(cast(x * 9007199254740992D AS BIGINT) AS DECIMAL(20,0)) * 100 + 4503599627370496)
          DIV 9007199254740992) / 100D
    ) AS quartis
    FROM comparacao
)
SELECT ano, fase, total, validas, ROUND(100.0 * validas / total, 1) AS cobertura_pct,
       quartis[0] AS q1, quartis[1] AS mediana, quartis[2] AS q3,
       ROUND(variacao, 3) AS variacao,
       CASE WHEN variacao IS NULL THEN 'sem comparação'
            WHEN variacao >= 0.10 THEN 'alta'
            WHEN variacao <= -0.10 THEN 'queda'
            ELSE 'estável' END AS tendencia
FROM arredondados ORDER BY ano, fase;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW disciplinas_2025 AS
WITH notas AS (
  SELECT ida, filter(array(mat, por, ing), x -> x IS NOT NULL) AS notas
  FROM perfis WHERE ano=2025 AND fase<>11
), erros AS (
  SELECT size(notas) AS disciplinas_validas,
         abs(ida - try_divide(aggregate(notas, 0D, (s, x) -> s+x), size(notas))) AS erro
  FROM notas
)
SELECT disciplinas_validas, count(*) AS alunos, median(erro) AS diferenca_mediana,
       count_if(erro <= 0.050000001) AS dentro_de_005
FROM erros GROUP BY disciplinas_validas;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW composicao_ida AS
WITH regulares AS (
  SELECT ano, faixa, ida, ordem_origem, count(*) OVER (PARTITION BY ano, faixa) AS n
  FROM perfis WHERE ano IN (2024,2025) AND faixa IN ('ALFA','1','2','3','4','5','6','7')
  AND ida IS NOT NULL
), pesos AS (
  SELECT faixa, count(*) / sum(count(*)) OVER () AS peso FROM regulares WHERE ano=2024 GROUP BY faixa
), acumulados AS (
  SELECT ano, ida, peso/n AS individual,
         sum(peso/n) OVER (PARTITION BY ano ORDER BY ida, ordem_origem ROWS UNBOUNDED PRECEDING) AS acumulado
  FROM regulares JOIN pesos USING (faixa)
)
SELECT ano, count(*) AS validos, median(ida) AS mediana_observada,
       min(CASE WHEN acumulado>=0.5 THEN ida END) AS mediana_padronizada,
       sum(ida*individual)/sum(individual) AS media_padronizada
FROM acumulados GROUP BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 3. Engajamento e associações por edição e fase

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW engajamento AS
WITH limites AS (
        SELECT ano,percentile(ieg, 0.25) AS baixo,-percentile(-ieg, 0.25) AS alto FROM perfis GROUP BY ano)
        SELECT ano,CASE WHEN ieg<=baixo THEN 'Inferior' WHEN ieg>=alto THEN 'Superior'
            ELSE 'Intermediário' END AS grupo_ieg,COUNT(*) AS alunos,COUNT(ida) AS n_ida,
            median(ida) AS ida_med,COUNT(ipv) AS n_ipv,median(ipv) AS ipv_med
        FROM perfis JOIN limites USING(ano) WHERE ieg IS NOT NULL GROUP BY ano,grupo_ieg;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW pares_validos AS
SELECT ano, fase, par, x, y FROM perfis
LATERAL VIEW stack(16,
       'IEG × IDA', ieg, ida,
       'IEG × IPV', ieg, ipv,
       'IAA × IDA', iaa, ida,
       'IAA × IEG', iaa, ieg,
       'IPS × IDA', ips, ida,
       'IPS × IEG', ips, ieg,
       'IDA × IPV', ida, ipv,
       'IPS × IPV', ips, ipv,
       'IPP × IPV', ipp, ipv,
       'IAA × IPV', iaa, ipv,
       'IDA × INDE', ida, inde,
       'IEG × INDE', ieg, inde,
       'IPS × INDE', ips, inde,
       'IPP × INDE', ipp, inde,
       'IEG × IPV bruto', ieg, ipv_bruto,
       'IDA × IPV bruto', ida, ipv_bruto
) pares AS par, x, y
WHERE x IS NOT NULL AND y IS NOT NULL AND NOT (ano=2025 AND fase=11 AND par LIKE '%INDE');

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW postos AS
WITH grupos AS (
  SELECT ano, cast(fase AS STRING) AS fase, par, x, y FROM pares_validos
  UNION ALL SELECT ano, 'Todas', par, x, y FROM pares_validos
)
SELECT ano, fase, par, count(*) OVER (PARTITION BY ano, fase, par) AS n,
       rank() OVER (PARTITION BY ano, fase, par ORDER BY x)
       + (count(*) OVER (PARTITION BY ano, fase, par, x)-1)/2 AS rx,
       rank() OVER (PARTITION BY ano, fase, par ORDER BY y)
       + (count(*) OVER (PARTITION BY ano, fase, par, y)-1)/2 AS ry
FROM grupos;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW correlacoes AS
SELECT ano, fase, n, CASE WHEN n>=3 AND min(rx)<max(rx) AND min(ry)<max(ry)
       THEN corr(rx, ry) END AS rho, par FROM postos GROUP BY ano, fase, par, n;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW associacoes AS
SELECT * FROM correlacoes WHERE par NOT LIKE '%bruto';

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW engajamento_dentro_fase AS
SELECT ano, CASE par WHEN 'IEG × IDA' THEN 'ida' ELSE 'ipv' END AS indicador,
       count(*) AS pares, corr((rx-(n+1)/2)/n, (ry-(n+1)/2)/n) AS correlacao_postos_centrados
FROM postos WHERE fase<>'Todas' AND par IN ('IEG × IDA','IEG × IPV')
GROUP BY ano, par;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 4. Autoavaliação e desempenho

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW autoavaliacao AS
SELECT ano,fase,COUNT(*) AS pares,median(iaa-ida) AS diferenca_mediana,
       count_if(iaa-ida>=2) AS iaa_maior_2, count_if(ida-iaa>=2) AS ida_maior_2,
       count_if(abs(iaa-ida)<2) AS diferenca_menor_2,median(ieg) AS ieg_med
FROM perfis WHERE iaa IS NOT NULL AND ida IS NOT NULL GROUP BY ano,fase;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW iaa_anual AS
SELECT ano,COUNT(*) AS pares,median(iaa-ida) AS dif_med,
        count_if(iaa-ida>=2) AS iaa_maior_2,count_if(ida-iaa>=2) AS ida_maior_2
        FROM perfis WHERE iaa IS NOT NULL AND ida IS NOT NULL GROUP BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 5. Indicador psicossocial

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW ips_por_faixa AS
WITH cortes_ips AS (SELECT ano,percentile(ips, 0.25) AS q1,-percentile(-ips, 0.25) AS q3 FROM perfis GROUP BY ano),
       grupos AS (SELECT p.*,CASE WHEN ips<=q1 THEN 'Inferior' WHEN ips>=q3 THEN 'Superior'
       ELSE 'Intermediário' END AS grupo FROM perfis p JOIN cortes_ips USING (ano) WHERE ips IS NOT NULL)
       SELECT ano,grupo,COUNT(*) AS alunos,COUNT(ida) AS n_ida,median(ida) AS ida_med,
       COUNT(ieg) AS n_ieg,median(ieg) AS ieg_med FROM grupos GROUP BY ano,grupo;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 6. Indicador psicopedagógico e defasagem

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW psicopedagogia AS
WITH limites AS (SELECT ano,percentile(ipp, 0.25) AS corte FROM perfis WHERE ipp IS NOT NULL GROUP BY ano)
SELECT ano,atraso,ian,corte,COUNT(*) AS alunos,COUNT(ipp) AS validos,median(ipp) AS mediana,
       SUM(CASE WHEN ipp<=corte THEN 1 ELSE 0 END) AS ipp_baixo
FROM perfis LEFT JOIN limites USING (ano) GROUP BY ano,atraso,ian,corte;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 7. Indicadores associados ao ponto de virada

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW pv_registro AS
SELECT ano,pv,COUNT(*) AS alunos, median(ipv) AS ipv_med,median(ida) AS ida_med,median(ieg) AS ieg_med
FROM perfis GROUP BY ano,pv;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW sensibilidade_ipv AS
SELECT ano,
  max(CASE WHEN par='IEG × IPV' THEN rho END) AS ieg_estrito,
  max(CASE WHEN par='IEG × IPV bruto' THEN rho END) AS ieg_numerico,
  max(CASE WHEN par='IDA × IPV' THEN rho END) AS ida_estrito,
  max(CASE WHEN par='IDA × IPV bruto' THEN rho END) AS ida_numerico
FROM correlacoes WHERE fase='Todas' GROUP BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 8. Perfis e INDE

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW multidimensional AS
SELECT ano,perfil,COUNT(*) AS alunos,COUNT(inde) AS n_inde,median(inde) AS inde_med,
       median(ips) AS ips_med,median(ipp) AS ipp_med
FROM classificados WHERE ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL
AND NOT (ano=2025 AND fase=11) GROUP BY ano,perfil;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 9. Prioridade e sensibilidade da regra

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW prioridade AS
SELECT ano,fase,COUNT(*) AS alunos,COUNT(sinal) AS validos,SUM(sinal) AS sinalizados,
       SUM(CASE WHEN defasagem<=-2 AND sinal=0 THEN 1 ELSE 0 END) AS adicionais
FROM classificados GROUP BY ano,fase;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW vinculo AS
SELECT a.ano AS ano_inicial,b.ano AS ano_seguinte,COUNT(*) AS ra_comum,
        COUNT(CASE WHEN a.ano_nasc=b.ano_nasc THEN 1 END) AS mesmo_ano_nascimento,
        COUNT(CASE WHEN a.ano_nasc<>b.ano_nasc THEN 1 END) AS anos_incompativeis
        FROM pede a JOIN pede b ON b.ra=a.ra AND b.ano=a.ano+1
        GROUP BY a.ano,b.ano;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW sensibilidade_regra AS
WITH completos AS (
  SELECT * FROM perfis WHERE ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL
), limites AS (
  SELECT ano, percentile(ida,array(0.2D,0.25D,0.3D)) AS a,
         percentile(ieg,array(0.2D,0.25D,0.3D)) AS e FROM completos GROUP BY ano
), por_quantil AS (
  SELECT ano, quantil, a[i] AS corte_ida, e[i] AS corte_ieg
  FROM limites LATERAL VIEW posexplode(array(0.2D,0.25D,0.3D)) q AS i, quantil
)
SELECT ano, quantil, corte_ida, corte_ieg, count(*) AS validos,
       count_if(defasagem<0 AND (ida<=corte_ida OR ieg<=corte_ieg)) AS sinalizados
FROM completos JOIN por_quantil USING (ano) GROUP BY ano, quantil, corte_ida, corte_ieg;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 10. Distribuição e movimento das pedras

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW pedras AS
SELECT ano,pedra,COUNT(*) AS alunos,median(ida) AS ida_med,median(ieg) AS ieg_med,median(inde) AS inde_med
FROM perfis GROUP BY ano,pedra;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW transicoes AS
SELECT ano,pedra_anterior,pedra,COUNT(*) AS alunos FROM perfis
WHERE pedra_anterior IS NOT NULL AND pedra IS NOT NULL GROUP BY ano,pedra_anterior,pedra;

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW movimento_pedras AS
WITH movimentos AS (
  SELECT ano, alunos,
    array_position(array('Quartzo','Ágata','Ametista','Topázio'), pedra) -
    array_position(array('Quartzo','Ágata','Ametista','Topázio'), pedra_anterior) AS movimento
  FROM transicoes
)
SELECT ano, sum(CASE WHEN movimento<0 THEN alunos END) AS Desceu,
       sum(CASE WHEN movimento=0 THEN alunos END) AS `Mesma pedra`,
       sum(CASE WHEN movimento>0 THEN alunos END) AS Subiu
FROM movimentos GROUP BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 11. Revisão complementar por fase

-- COMMAND ----------

CREATE OR REPLACE TEMP VIEW revisao_complementar AS
SELECT ano, fase, count_if(defasagem<=-2) AS com_atraso,
       count_if(defasagem<=-2 AND sinal=1) AS sinalizados,
       count_if(defasagem<=-2 AND sinal=0) AS adicionais,
       count_if(defasagem<=-2 AND sinal IS NULL) AS dados_insuficientes
FROM classificados GROUP BY ano, fase;
