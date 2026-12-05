"""Relatório local autocontido, com links relativos para as tabelas de auditoria."""
from html import escape
import pandas as pd


def relatorio(destino, t, cor, prioridade, arquivo, digest):
    def fmt(x):
        return f"{x:.2f}".replace(".", ",")

    def tabela(df):
        return '<div class="scroll">'+df.to_html(index=False,border=0,na_rep="—",float_format=fmt)+'</div>'

    def link(nome, titulo):
        return f'<a href="{nome}.csv">{escape(titulo)}</a>'

    def pares(*nomes):
        matriz = cor[cor.par.isin(nomes)]
        linhas = []
        for _, registro in matriz.iterrows():
            celulas = [f'<th scope="row">{escape(registro["par"])}</th>']
            for ano in matriz.columns[1:]:
                valor = registro[ano]
                if pd.isna(valor):
                    celulas.append('<td>—</td>')
                else:
                    celulas.append(f'<td style="background:rgba(43,151,119,{abs(valor)*.50:.3f})">{fmt(valor)}</td>')
            linhas.append('<tr>'+''.join(celulas)+'</tr>')
        cab = ''.join(f'<th>{ano}</th>' for ano in matriz.columns[1:])
        return '<div class="scroll"><table><thead><tr><th>Associação de Spearman</th>'+cab+'</tr></thead><tbody>'+''.join(linhas)+'</tbody></table></div>'

    def sec(n,titulo,texto,evidencia):
        return f'<section id="q{n}"><small>PERGUNTA {n}</small><h2>{titulo}</h2><p>{texto}</p>{evidencia}</section>'

    anual = t["ida_anual"]
    fig = ['<figure><figcaption>Distribuição do IDA por edição</figcaption><p>Faixa central de 50% das notas válidas e mediana indicada pelo ponto.</p>']
    for r in anual.itertuples():
        fig.append(f'<div class="chart"><b>{r.ano}</b><div class="axis"><i style="left:{10*r.q1}%;width:{10*(r.q3-r.q1)}%"></i><em style="left:{10*r.mediana}%"></em></div><b>{fmt(r.mediana)}</b></div>')
    fig.append('<div class="scale"><span>0</span><span>5</span><span>10</span></div></figure>')
    compar = t["comparacoes_ida"]
    compar = compar[compar.ano==2025].copy()
    compar["grupo"] = compar.grupo.map(lambda g: {"ALFA":"ALFA → ALFA + 1","1":"1 → 2","2":"2 → 3",
        "3":"3 → 4","4":"4 → 5","5":"5 → 6 + 7","6":"6 → 8 + 9","7":"7 exceto 7E → 10",
        "Casa":"7E → Casa Mágica"}.get(str(g),g))
    blocos = [sec(1,"Onde se concentra a defasagem?",
        "O grupo com duas ou mais fases de atraso reuniu 191, 144, 93 e 296 alunos, respectivamente. O IAN foi 10 para alunos em dia ou adiantados, 5 para uma ou duas fases de atraso e 2,5 para três ou mais. Na fase 5 de 2025, 60 de 107 alunos estavam duas ou mais fases atrás.",
        link("adequacao","Contagens por ano, fase, grau de atraso e IAN"))]
    blocos.append(sec(2,"O desempenho melhorou ou caiu?",
        "O IDA subiu em 2023, permaneceu próximo em 2024 e caiu em 2025. As três variações anuais não sustentam uma tendência contínua. Em 2024 a mediana variou apenas −0,05 enquanto o quartil inferior caiu de 5,70 para 4,92. A dispersão aumentou entre as notas válidas.",
        ''.join(fig)+tabela(anual)+
        '<h3>Quanto as notas ausentes poderiam mudar a leitura?</h3><p>Os limites da tabela substituem todas as ausências por zero ou por dez. Mesmo no extremo inferior de 2024, a mediana seria 6,50, acima de 6,15 em 2025. A alta de 2022 para 2023 também permanece em ambos os extremos. Em 2023–2024, a direção depende das notas ausentes.</p>'+
        '<h3>Comparação das etapas equivalentes de 2024 e 2025</h3><p>A nota técnica emparelha etapas pedagógicas. As fases desdobradas foram reunidas antes do cálculo da mediana. O grupo Casa mudou a origem das notas. Fases 8 e 9 de 2024 correspondem a 12 e 13, sem registros em 2025. O total anual inclui toda a edição. Os dois últimos campos são os percentis 2,5 e 97,5 da variação em 2.000 reamostragens independentes por grupo, com semente 42. Expressam sensibilidade à composição observada. A dependência entre edições é desconhecida e os intervalos por fase são exploratórios, sem ajuste para múltiplas comparações.</p>'+
        tabela(compar[["grupo","n_antes","n_depois","med_antes","med_depois","delta","p025","p975"]])+
        '<p>A maior queda entre etapas regulares equivalentes foi de 1,50 ponto, da fase 1 de 2024 para a fase 2 de 2025. As antigas fases 1 e 2 e a antiga ALFA tiveram intervalos inteiramente abaixo de zero. A antiga fase 5, comparada às novas fases 6 e 7 juntas, ficou praticamente estável. A variação de −0,37 entre a antiga fase 4 e a nova fase 5 tem intervalo que inclui zero.</p>'+
        '<h3>Efeito da composição das fases</h3><p>Nas etapas regulares compartilhadas, reponderamos as notas de cada edição para reproduzir as proporções de alunos com IDA válido de 2024. A mediana padronizada é o primeiro valor que acumula 50% do peso. Essa conta verifica se a direção persiste ao fixar a composição por etapa.</p>'+
        tabela(t["composicao_ida"])+
        '<p>Com a composição de 2024 fixa, a mediana passou de 6,75 para 5,93. A redistribuição dos alunos entre as etapas, sozinha, é insuficiente para explicar a queda. Até 2024, a fase 1 teve duas altas consecutivas (+0,10 e +0,35); a etapa equivalente em 2025 caiu 1,50. A fase 2 teve alta de 1,30 em 2023 e duas quedas seguintes, de 0,30 e 0,85, usando a nova fase 3 em 2025. São sequências descritivas com apenas quatro edições.</p>'+
        link("ida_fase","Distribuição, cobertura e quartis de todas as fases por rótulo original")+
        '<h3>Quem precisa de revisão na fase 5 de 2025?</h3><p>Os 60 alunos duas ou mais fases atrás tinham IDA mediano de 4,82. Entre eles, 34 atenderam à regra de acompanhamento e outros 26 entram pela revisão complementar. Abaixo, cada mediana foi calculada sobre os próprios alunos do grupo.</p>'+
        tabela(t["fase5_2025"])+
        '<h3>Quais notas sustentam o IDA?</h3><p>A documentação descreve matemática, português e inglês nas etapas regulares. Comparamos o IDA registrado à média das disciplinas disponíveis. Inglês tem cobertura parcial. A tabela informa quantos registros ficaram a até 0,05 ponto da média disponível. A análise principal usa o IDA informado. Na Casa Mágica, a fonte é o boletim escolar completo.</p>'+
        tabela(t["disciplinas_2025"])+'<p>Nos 1.032 alunos regulares de 2025, 556 tinham duas disciplinas válidas e 476 tinham três. A média das disponíveis reproduz o IDA com diferença de até 0,05 em todos. Preencher a terceira nota ausente com zero distorceria o resultado.</p>'+link("componentes","Medianas por disciplina, ano e fase")+' · '+link("comparacoes_ida","Todas as comparações entre edições")))
    blocos.append(sec(3,"Engajamento acompanha aprendizagem e ponto de virada?",
        "Sim, em todas as edições. A associação de Spearman entre IEG e IDA variou de 0,45 a 0,60 e entre IEG e IPV de 0,48 a 0,59. O grupo superior de engajamento tem melhores resultados típicos. A equipe pode investigar obstáculos à participação quando o engajamento e o desempenho estão baixos juntos.",
        pares("IEG × IDA","IEG × IPV")+tabela(t["engajamento"])+
        '<h3>A relação permanece dentro das fases?</h3><p>Ordenamos cada indicador dentro da fase, transformamos os postos em percentuais e subtraímos a média dos postos da fase. A correlação dos postos centrados resume a associação interna aos grupos, com contribuição proporcional à quantidade de pares. Em 2024, 188 dos 289 alunos na faixa inferior de IEG tinham IDA disponível. Essa cobertura reduzida importa para interpretar a diferença entre faixas.</p>'+tabela(t["engajamento_dentro_fase"])))
    blocos.append(sec(4,"Quando a percepção do aluno diverge do resultado observado?",
        "A associação entre IAA e IDA é fraca nas quatro edições. Em 2025, 648 de 1.062 alunos deram uma autoavaliação pelo menos dois pontos superior ao IDA, e 13 apresentaram a diferença inversa. Dois pontos é um limiar descritivo escolhido pelo grupo. A diferença pode orientar uma conversa sobre exemplos concretos de aprendizagem e expectativas.",
        pares("IAA × IDA","IAA × IEG")+tabela(t["iaa_anual"])+link("autoavaliacao","Diferenças por fase")))
    blocos.append(sec(5,"O que o IPS acrescenta à avaliação?",
        "As associações anuais de IPS com IDA e IEG foram pequenas, sobretudo em 2024. Em 2025, os grupos inferior e superior de IPS tiveram medianas de IDA de 5,63 e 6,57. O IPS ajuda a contextualizar dificuldades observadas. A base sustenta comparações contemporâneas; atribuir uma mudança individual a um fator psicossocial exigiria observações vinculadas e ordenadas no tempo.",
        pares("IPS × IDA","IPS × IEG")+tabela(t["ips_por_faixa"])))
    blocos.append(sec(6,"IPP e defasagem apontam os mesmos alunos?",
        "A concordância é parcial. Em 2025, 109 dos 296 alunos com duas ou mais fases de atraso ficaram no quartil inferior do IPP (até 7,0, empates incluídos). Os outros 187 estavam acima desse corte. Também houve 65 alunos em dia com IPP baixo entre 350 em dia. O primeiro grupo combina dois sinais; o último indica uma necessidade que o critério de atraso isolado deixaria passar. Em 2022 a coluna IPP está ausente. Na Casa Mágica de 2025 utiliza-se ITP.",
        tabela(t["psicopedagogia"][t["psicopedagogia"].ano>=2023])))
    blocos.append(sec(7,"Quais indicadores acompanham o ponto de virada?",
        "Em 2022, o IDA teve a maior associação entre os indicadores comparados (0,62). Nas três edições com IPP, ele teve a maior associação com IPV, chegando a 0,83 em 2025. O registro de atingimento existe apenas em 2022. Os 113 registros positivos tinham IDA mediano de 7,90 e IEG de 9,20, frente a 6,00 e 8,10 nos outros 747. Isso caracteriza perfis contemporâneos. O alcance futuro do ponto de virada exigiria um desfecho posterior.",
        pares("IDA × IPV","IEG × IPV","IPS × IPV","IPP × IPV","IAA × IPV")+tabela(t["pv_registro"])+link("sensibilidade_ipv","Sensibilidade ao uso de IPV numérico acima de 10")))
    blocos.append(sec(8,"Quais combinações acompanham o INDE?",
        "IDA e IEG apresentam associações positivas recorrentes com o INDE. Em 2025, nas fases regulares, alunos acima dos dois cortes tiveram INDE mediano de 8,00. Quando ambos ficaram no quarto inferior, a mediana foi 5,89. Os grupos com apenas IDA baixo ou apenas IEG baixo tiveram INDE próximo (6,76 e 6,86) e apontam para ações distintas. Parte dessa associação decorre da própria composição do índice. Na Casa Mágica o IDA pesa 50%, ITP e OE substituem IPP e IPV, e o IAN fica fora do cálculo. O comparativo de 2025 abaixo exclui essa etapa.",
        pares("IDA × INDE","IEG × INDE","IPS × INDE","IPP × INDE")+tabela(t["multidimensional"])))
    blocos.append(sec(9,"A quem oferecer acompanhamento adicional?",
        "Usar defasagem de ao menos uma fase e IDA ou IEG igual ou abaixo do quartil inferior da edição, entre alunos classificáveis. Monitorar separadamente os dados insuficientes. O corte define capacidade potencial de revisão. Em 2025, variar o quantil de 20% para 30% elevou o volume de 229 para 326. Para predição, permanece pendente validar uma chave longitudinal estável e um desfecho em período posterior. Treinar com o próprio sinal calculado no mesmo ano apenas reproduziria a regra.",
        tabela(prioridade)+tabela(t["sensibilidade_regra"])+
        '<h3>O mesmo RA identifica a mesma pessoa nas edições seguintes?</h3><p>Entre 2024 e 2025, 582 dos 621 códigos repetidos têm anos de nascimento incompatíveis. Mesmo quando o ano coincide, essa concordância isolada não confirma identidade. Usar RA para unir essas edições e treinar um modelo introduziria trajetórias incorretas.</p>'+tabela(t["vinculo"])))
    blocos.append(sec(10,"As pedras indicam progressão?",
        "Foi possível comparar a pedra anterior e a atual registradas na mesma linha, sem vincular RAs entre arquivos anuais. Em 2025, entre 754 pares completos, 119 subiram, 388 permaneceram e 247 desceram. Nas quatro edições, permanência foi o movimento mais frequente. Não há progressão uniforme. A distribuição considera apenas histórias com duas pedras válidas e depende da composição das turmas e da avaliação. Atribuição de efeito ao programa exigiria ainda um grupo comparável e medidas anteriores ao atendimento.",
        tabela(t["movimento_pedras"])+tabela(t["pedras"])+link("transicoes","Matriz de origem e destino por edição")))
    blocos.append(sec(11,"Qual necessidade a regra deixa de captar?",
        "Entre alunos com duas ou mais fases de atraso, 97, 57, 46 e 139 ficaram acima dos dois cortes de IDA e IEG. A ALFA liderou em volume entre 2022 e 2024. Em 2025, as fases 7 e 5 reuniram 54 dos 139 casos, deixando 85 nas demais fases. Incluir revisão complementar em todas as fases e distribuir o tempo da equipe pelo volume da edição. Registrar responsável, decisão pedagógica e data de revisão. Acompanhar a proporção revisada e quantos alunos receberam uma ação acordada.",
        link("prioridade","Volume principal e complementar por ano e fase")))
    fonte = escape(arquivo.name)
    metodo = '<section><h2>Método e reprodução</h2><p>Unidade de análise: um RA por edição. Foram conferidos 4.092 registros aluno-ano e a unicidade da chave dentro de cada edição. Notas numéricas de 0 a 10, zero incluído. Erros de célula e ausências são excluídos apenas da medida que depende deles. Spearman usa postos médios em empates e pares válidos. As colunas n identificam a base efetiva. Correlações em grupos pequenos são instáveis. Quartis interpolados, com empates preservados; por isso os grupos extremos podem exceder 25%. Resultados entre edições descrevem populações observadas.</p>'
    metodo += tabela(t["qualidade"])+f'<p>Fonte: {fonte}. Nota metodológica PEDE 2025, correspondência de fases e metodologia da Casa Mágica. SHA-256 da planilha: <code>{digest}</code>.</p><p>Na pasta do projeto, execute <code>python analise_pede.py "caminho/planilha.xlsx"</code> com numpy, pandas e openpyxl. As consultas usam SQLite local e agregações registradas pelo script. Os arquivos CSV usam ponto e vírgula e vírgula decimal. Os testes interrompem a execução se divergirem os totais anuais, as medianas, a correspondência IAN–atraso, os 78 casos de 2025 ou os totais da regra principal e complementar.</p>'+link("associacoes","Pares válidos e correlações por ano e fase")+'</section>'
    estilos = """body{margin:auto;max-width:1040px;padding:32px 5%;font:16px/1.55 'Segoe UI',sans-serif;color:#192d38;background:#f6f7f4}header,section{background:white;padding:26px 34px;margin:16px 0;border:1px solid #d6deda;border-radius:8px}h1{font: bold 36px Georgia}h2{font: bold 26px Georgia;margin:5px 0}small,a{color:#096156}a{overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:right;padding:5px 8px;border-bottom:1px solid #dde5e1}th{background:#e9f2ee}td:first-child,th:first-child{text-align:left}.scroll{overflow:auto;margin:12px 0 20px}figure{background:#eef5f2;margin:18px 0;padding:18px}figcaption{font-weight:bold}.chart{display:grid;grid-template-columns:48px 1fr 48px;align-items:center;gap:8px}.axis{height:2px;background:#b7c9c2;position:relative}.axis i,.axis em{position:absolute;top:50%;transform:translateY(-50%)}.axis i{height:8px;background:#58998a}.axis em{width:10px;height:10px;border-radius:50%;background:#123f35}.scale{display:flex;justify-content:space-between;margin:4px 56px;font-size:12px}code{overflow-wrap:anywhere}nav a{margin-right:12px}@media print{body{background:white;padding:0}section{border:0;padding:10px}tr,figure{break-inside:avoid}nav{display:none}}"""
    nav = ' '.join(f'<a href="#q{i}">{i}</a>' for i in range(1,12))
    pagina = f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Passos Mágicos | Análise PEDE</title><style>{estilos}</style><main><header><small>PASSOS MÁGICOS · PEDE 2022–2025</small><h1>Desempenho, defasagem e prioridades de acompanhamento</h1><p>Em 2025, 281 alunos atenderam à regra de priorização e 139 adicionais tinham duas ou mais fases de atraso. Os grupos somam 420 revisões potenciais, com motivos distintos para acompanhamento.</p><nav aria-label="Perguntas">{nav}</nav></header>'+''.join(blocos)+metodo+'</main></html>'
    (destino/"relatorio.html").write_text(pagina,encoding="utf-8")
