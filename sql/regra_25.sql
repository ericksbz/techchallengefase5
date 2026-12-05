-- Entrada: pede(ano, ra, fase, defasagem, ida, ieg), com fase e indicadores numericos.
-- Uma linha por RA e edicao. Indicadores ausentes ou invalidos entram como NULL.
CREATE TEMPORARY VIEW pede_regra_25 AS
WITH validos AS (
    SELECT * FROM pede
    WHERE ra IS NOT NULL AND defasagem IS NOT NULL
      AND ida BETWEEN 0 AND 10 AND ieg BETWEEN 0 AND 10
), ordenados AS (
    SELECT validos.*,
           ROW_NUMBER() OVER (PARTITION BY ano ORDER BY ida, ra) AS pos_ida,
           ROW_NUMBER() OVER (PARTITION BY ano ORDER BY ieg, ra) AS pos_ieg,
           1 + (COUNT(*) OVER (PARTITION BY ano) - 1) * 0.25 AS pos_quartil
    FROM validos
), limites AS (
    SELECT ano, pos_quartil - FLOOR(pos_quartil) AS fracao,
           MAX(CASE WHEN pos_ida = FLOOR(pos_quartil) THEN ida END) AS ida_inf,
           MAX(CASE WHEN pos_ida = CEIL(pos_quartil) THEN ida END) AS ida_sup,
           MAX(CASE WHEN pos_ieg = FLOOR(pos_quartil) THEN ieg END) AS ieg_inf,
           MAX(CASE WHEN pos_ieg = CEIL(pos_quartil) THEN ieg END) AS ieg_sup
    FROM ordenados
    GROUP BY ano, pos_quartil
), cortes AS (
    SELECT ano, ida_inf + fracao * (ida_sup - ida_inf) AS corte_ida,
           ieg_inf + fracao * (ieg_sup - ieg_inf) AS corte_ieg
    FROM limites
)
SELECT v.*, c.corte_ida, c.corte_ieg,
       CASE WHEN defasagem <= -1 AND (ida <= corte_ida OR ieg <= corte_ieg)
            THEN 1 ELSE 0 END AS sinalizado,
       CASE WHEN defasagem <= -1 AND ida <= corte_ida AND ieg <= corte_ieg
            THEN 1 ELSE 0 END AS tres_sinais
FROM validos v JOIN cortes c ON c.ano = v.ano;

SELECT ano, COUNT(*) AS classificaveis, MAX(corte_ida) AS corte_ida,
       MAX(corte_ieg) AS corte_ieg, SUM(sinalizado) AS sinalizados
FROM pede_regra_25 GROUP BY ano ORDER BY ano;

SELECT fase, SUM(sinalizado) AS sinalizados, SUM(tres_sinais) AS tres_sinais
FROM pede_regra_25
WHERE ano = 2025 AND fase IN (3, 4, 5)
GROUP BY fase ORDER BY fase;
