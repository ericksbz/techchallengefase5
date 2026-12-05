-- Cortes de IDA e IEG calculados por edição em pede_regra_25.
WITH por_fase AS (
    SELECT p.ano, p.fase,
           COUNT(CASE WHEN p.defasagem <= -2 THEN 1 END) AS com_atraso,
           COUNT(CASE WHEN p.defasagem <= -2 AND r.sinalizado = 0 THEN 1 END) AS fora_da_regra
    FROM pede p
    LEFT JOIN pede_regra_25 r ON r.ano = p.ano AND r.ra = p.ra
    WHERE p.ano BETWEEN 2022 AND 2024
    GROUP BY p.ano, p.fase
)
SELECT ano, fase, com_atraso, fora_da_regra,
       ROUND(100.0 * fora_da_regra / NULLIF(com_atraso, 0), 1) AS percentual_na_fase,
       RANK() OVER (PARTITION BY ano ORDER BY fora_da_regra DESC) AS posicao_por_contagem
FROM por_fase
ORDER BY ano, fase;
