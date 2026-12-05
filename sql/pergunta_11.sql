-- Usa os cortes anuais calculados em regra_25.sql antes do filtro de atraso.
SELECT p.ano,
       COUNT(*) AS com_atraso_de_duas_ou_mais_fases,
       COUNT(CASE WHEN r.sinalizado = 1 THEN 1 END) AS sinalizados,
       COUNT(CASE WHEN r.sinalizado = 0 THEN 1 END) AS fora_da_regra,
       COUNT(*) - COUNT(r.ra) AS dados_insuficientes
FROM pede p
LEFT JOIN pede_regra_25 r ON r.ano = p.ano AND r.ra = p.ra
WHERE p.defasagem <= -2
GROUP BY p.ano
ORDER BY p.ano;
