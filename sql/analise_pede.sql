-- SQLite com agregados med, q25 e rho registrados por analise_pede.py.
CREATE TEMP VIEW perfis AS
SELECT *, CASE WHEN defasagem <= -2 THEN '2+ atrás' WHEN defasagem=-1 THEN '1 atrás'
               WHEN defasagem=0 THEN 'Em dia' ELSE 'Adiantado' END AS atraso,
       CASE WHEN ano=2024 AND fase=7 AND turma='7E' THEN 'Casa'
            WHEN ano=2025 AND fase=11 THEN 'Casa'
            WHEN ano=2025 THEN CASE WHEN fase<=1 THEN 'ALFA' WHEN fase<=5 THEN CAST(fase-1 AS TEXT)
                  WHEN fase<=7 THEN '5' WHEN fase<=9 THEN '6' WHEN fase=10 THEN '7' END
            WHEN fase=0 THEN 'ALFA' ELSE CAST(fase AS TEXT) END AS faixa
FROM alunos;

CREATE TEMP VIEW cortes AS
SELECT ano, q25(ida) AS a, q25(ieg) AS e FROM perfis
WHERE ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL GROUP BY ano;

CREATE TEMP VIEW classificados AS
SELECT p.*, CASE WHEN ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL
                 THEN CAST(defasagem<0 AND (ida<=a OR ieg<=e) AS INTEGER) END AS sinal,
       CASE WHEN ida<=a AND ieg<=e THEN 'Ambos baixos' WHEN ida<=a THEN 'Só IDA baixo'
            WHEN ieg<=e THEN 'Só IEG baixo' ELSE 'Ambos acima' END AS perfil
FROM perfis p JOIN cortes USING (ano);

CREATE TEMP VIEW adequacao AS
SELECT ano,fase,atraso,ian,COUNT(*) AS alunos,COUNT(ida) AS ida_validos,med(ida) AS ida_med
FROM perfis GROUP BY ano,fase,atraso,ian;

CREATE TEMP VIEW componentes AS
SELECT ano, fase, COUNT(*) AS alunos, COUNT(mat) AS n_mat, med(mat) AS matematica,
       COUNT(por) AS n_por, med(por) AS portugues, COUNT(ing) AS n_ing, med(ing) AS ingles
FROM perfis GROUP BY ano,fase;

CREATE TEMP VIEW pv_registro AS
SELECT ano,pv,COUNT(*) AS alunos, med(ipv) AS ipv_med,med(ida) AS ida_med,med(ieg) AS ieg_med
FROM perfis GROUP BY ano,pv;

CREATE TEMP VIEW autoavaliacao AS
SELECT ano,fase,COUNT(*) AS pares,med(iaa-ida) AS diferenca_mediana,
       SUM(iaa-ida>=2) AS iaa_maior_2, SUM(ida-iaa>=2) AS ida_maior_2,
       SUM(abs(iaa-ida)<2) AS diferenca_menor_2,med(ieg) AS ieg_med
FROM perfis WHERE iaa IS NOT NULL AND ida IS NOT NULL GROUP BY ano,fase;

CREATE TEMP VIEW psicopedagogia AS
WITH limites AS (SELECT ano,q25(ipp) AS corte FROM perfis WHERE ipp IS NOT NULL GROUP BY ano)
SELECT ano,atraso,ian,corte,COUNT(*) AS alunos,COUNT(ipp) AS validos,med(ipp) AS mediana,
       SUM(CASE WHEN ipp<=corte THEN 1 ELSE 0 END) AS ipp_baixo
FROM perfis LEFT JOIN limites USING (ano) GROUP BY ano,atraso,ian,corte;

CREATE TEMP VIEW multidimensional AS
SELECT ano,perfil,COUNT(*) AS alunos,COUNT(inde) AS n_inde,med(inde) AS inde_med,
       med(ips) AS ips_med,med(ipp) AS ipp_med
FROM classificados WHERE ida IS NOT NULL AND ieg IS NOT NULL AND defasagem IS NOT NULL
AND NOT (ano=2025 AND fase=11) GROUP BY ano,perfil;

CREATE TEMP VIEW pedras AS
SELECT ano,pedra,COUNT(*) AS alunos,med(ida) AS ida_med,med(ieg) AS ieg_med,med(inde) AS inde_med
FROM perfis GROUP BY ano,pedra;

CREATE TEMP VIEW transicoes AS
SELECT ano,pedra_anterior,pedra,COUNT(*) AS alunos FROM perfis
WHERE pedra_anterior IS NOT NULL AND pedra IS NOT NULL GROUP BY ano,pedra_anterior,pedra;

CREATE TEMP VIEW prioridade AS
SELECT ano,fase,COUNT(*) AS alunos,COUNT(sinal) AS validos,SUM(sinal) AS sinalizados,
       SUM(CASE WHEN defasagem<=-2 AND sinal=0 THEN 1 ELSE 0 END) AS adicionais
FROM classificados GROUP BY ano,fase;
