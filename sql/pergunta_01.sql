-- Uma linha por aluno e edição. Fase 0 = ALFA.
SELECT ano, fase, COUNT(*) AS total,
       COUNT(CASE WHEN defasagem > 0 THEN 1 END) AS adiantados,
       COUNT(CASE WHEN defasagem = 0 THEN 1 END) AS em_dia,
       COUNT(CASE WHEN defasagem = -1 THEN 1 END) AS uma_atras,
       COUNT(CASE WHEN defasagem <= -2 THEN 1 END) AS duas_ou_mais_atras,
       COUNT(*) - COUNT(defasagem) AS sem_defasagem_informada
FROM pede
GROUP BY ano, fase
ORDER BY ano, fase;

-- O grau exato permite distinguir dois de três ou mais dentro do grupo 2+.
SELECT ano, fase, defasagem, ian, COUNT(*) AS alunos
FROM pede
GROUP BY ano, fase, defasagem, ian
ORDER BY ano, fase, defasagem, ian;
