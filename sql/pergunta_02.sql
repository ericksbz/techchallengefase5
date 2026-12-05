-- SQLite. A fase -1 representa o conjunto da edição.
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
), quantis(q) AS (VALUES (0.25), (0.50), (0.75)),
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
SELECT ano, fase, total, validas, ROUND(100.0 * validas / total, 1) AS cobertura_pct,
       ROUND(q1, 2) AS q1, ROUND(mediana, 2) AS mediana, ROUND(q3, 2) AS q3,
       ROUND(variacao, 3) AS variacao,
       CASE WHEN variacao IS NULL THEN 'sem comparação'
            WHEN variacao >= 0.10 THEN 'alta'
            WHEN variacao <= -0.10 THEN 'queda'
            ELSE 'estável' END AS tendencia
FROM comparacao ORDER BY ano, fase;
