-- Fase 0 identifica ALFA. Inclui todas as fases presentes na edicao.
WITH por_fase AS (
    SELECT p.fase,
           COUNT(CASE WHEN p.defasagem <= -2 THEN 1 END) AS com_atraso,
           COUNT(CASE WHEN p.defasagem <= -2 AND r.sinalizado = 0 THEN 1 END) AS fora_da_regra
    FROM pede p
    LEFT JOIN pede_regra_25 r ON r.ano = p.ano AND r.ra = p.ra
    WHERE p.ano = 2025
    GROUP BY p.fase
)
SELECT fase, com_atraso, fora_da_regra,
       ROUND(100.0 * fora_da_regra / NULLIF(com_atraso, 0), 1) AS percentual
FROM por_fase
ORDER BY fase;
