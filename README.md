# Datathon FIAP · Passos Mágicos · PEDE 2022–2025

Como evoluíram a aprendizagem e a defasagem dos alunos da Passos Mágicos? Esta análise responde às 11 perguntas da Fase 5 com 4.092 registros aluno-edição. O Power BI reúne 15 páginas: uma visão executiva, três páginas de síntese e uma página de detalhe para cada pergunta. O relatório HTML detalha os cálculos, as limitações e as tabelas que sustentam cada resposta.

## Baixar e abrir a entrega

1. Na página inicial do repositório no GitHub, clique em **Code → Download ZIP**. Extraia o ZIP inteiro em uma pasta curta, como `C:\PEDE`.
2. **Para ler no navegador**, abra [resultados_pede/relatorio.html](resultados_pede/relatorio.html) na pasta extraída. Use o índice para ir diretamente à pergunta desejada. Os links abaixo das análises abrem os CSVs correspondentes.
3. **Para explorar no Power BI**, instale o [Power BI Desktop para Windows](https://www.microsoft.com/pt-br/download/details.aspx?id=58494). Dentro de [powerbi/](powerbi/), abra **PEDE 2022-2025.pbip**. Mantenha as pastas de mesmo nome terminadas em `.Report` e `.SemanticModel` ao lado do arquivo. O primeiro contém as páginas e os gráficos, e o segundo contém os dados agregados.
4. Se os gráficos abrirem vazios na primeira utilização, clique em **Página Inicial → Atualizar** para carregar as tabelas do modelo. Os valores das 11 perguntas estão incorporados ao projeto. A consulta ao painel dispensa o XLSX, o Python e o Databricks. [Documentação do formato PBIP](https://learn.microsoft.com/pt-br/power-bi/developer/projects/projects-overview)

## Como interpretar o painel

Comece pela **Visão executiva**. Os seis cartões resumem 2025, incluindo 281 alunos sinalizados pela regra principal e 139 pela revisão complementar. No menu **Explorar as 11 perguntas**, use **Ctrl + clique** em um botão no Power BI Desktop para abrir a pergunta. Cada página numerada de 01 a 11 contém a resposta, um gráfico, uma tabela e uma nota de interpretação. Para voltar ao menu, use **Ctrl + clique** em **← Visão executiva**. As três abas de síntese também podem ser selecionadas pelo nome no rodapé. Cada gráfico usa o recorte indicado no título e no texto ao lado. As contagens anuais descrevem os alunos avaliados em cada edição. Uma pessoa pode aparecer em mais de um ano.

| Aba | Perguntas | O que observar |
| --- | --- | --- |
| **Aprendizagem** | 1–4 | Compare a contagem de alunos com pelo menos duas fases de atraso e a mediana do desempenho acadêmico (IDA) por ano. Em 2025, 296 de 1.062 alunos tinham esse atraso e o IDA mediano foi 6,15. O gráfico 3 mede a associação entre engajamento (IEG) e IDA. O gráfico 4 mostra que 648 alunos avaliaram seu desempenho (IAA) pelo menos dois pontos acima do IDA. |
| **Indicadores** | 5–8 | Na edição de 2025, leia o IDA por faixa do indicador psicossocial (IPS), a contagem com indicador psicopedagógico (IPP) baixo por situação de atraso e as correlações com o indicador de ponto de virada (IPV). O gráfico 8 compara o índice de desenvolvimento educacional (INDE) entre perfis de IDA e IEG. Ambos participam da composição do INDE. |
| **Acompanhamento** | 9–11 | A regra principal sinaliza atraso de pelo menos uma fase com IDA ou IEG no quartil inferior da edição. Em 2025 foram 281 casos. O gráfico 10 compara as pedras anterior e atual dos 754 alunos com ambas registradas. O gráfico 11 mostra, por fase, os 139 casos adicionais com atraso de pelo menos duas fases e notas acima dos dois cortes. A equipe teria 420 alunos para revisão pedagógica. |

**Exemplo de conferência.** Na aba *Acompanhamento*, a fase 7 tem 28 revisões adicionais e a fase 5 tem 26. Para conferir o total de 139, abra [prioridade.csv](resultados_pede/prioridade.csv), filtre `ano = 2025` e some a coluna `adicionais` de todas as fases. A coluna `sinalizados` registra os casos da regra principal.

Os gráficos de correlação usam o coeficiente de Spearman, de −1 a +1. Um valor positivo indica que posições mais altas em um indicador tendem a acompanhar posições mais altas no outro. A mediana do IDA considera as notas disponíveis. Para avaliar a cobertura, consulte [ida_anual.csv](resultados_pede/ida_anual.csv).

## Reproduzir a análise com Python

Use Python 3.11 ou 3.12. Para recalcular os resultados, obtenha a planilha original **fiap_dtat_BASE DE DADOS PEDE - DATATHON.xlsx** no material da atividade ou solicite-a ao responsável pela entrega. Ela contém registros individuais e é distribuída separadamente. Preserve as abas **PEDE2022**, **PEDE2023**, **PEDE2024** e **PEDE2025** e seus cabeçalhos.

Abra o PowerShell na pasta que contém este README. Os comandos abaixo usam Python 3.11 e gravam o resultado em `local/reproducao/` para que seja possível compará-lo à entrega.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$planilha = "C:\dados\fiap_dtat_BASE DE DADOS PEDE - DATATHON.xlsx"
.\.venv\Scripts\python.exe analise_pede.py "$planilha" "local/reproducao"
Start-Process ".\local\reproducao\relatorio.html"
```

Substitua o caminho em `$planilha` pelo local do arquivo. Em macOS ou Linux, crie o ambiente com `python3 -m venv .venv`, use `.venv/bin/python` nos comandos de instalação e análise e abra o HTML no navegador. O SQLite é fornecido pelo Python.

O script lê as quatro abas, executa as consultas em memória, verifica os totais de referência e exporta HTML e CSVs agregados. Sem o argumento de saída, grava em `resultados_pede/`. Os CSVs usam ponto e vírgula como separador e vírgula decimal. Uma execução com a base original deve produzir 860, 1.014, 1.156 e 1.062 registros por edição, respectivamente. Reexecutar a análise atualiza os arquivos de saída. O painel conserva os agregados incorporados na entrega.

**Conferências opcionais.** Com o mesmo ambiente e a variável `$planilha` definida, execute:

```powershell
.\.venv\Scripts\python.exe conferir_ida.py "$planilha"
.\.venv\Scripts\python.exe conferir_regra_25.py "$planilha"
```

A primeira conferência imprime a distribuição de IDA por ano e fase. A segunda mostra contagens de atraso e verifica as regras de acompanhamento. Caso os totais divirjam, compare o resultado de `Get-FileHash -Algorithm SHA256 -LiteralPath $planilha` com o hash da base usada na entrega, `5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4`.

## Arquivos da entrega

| Local | Conteúdo |
| --- | --- |
| [docs/](docs/) | Enunciado original do Datathon. |
| [powerbi/](powerbi/) | Projeto Power BI com as 15 páginas e o modelo semântico de 22 tabelas. |
| [resultados_pede/](resultados_pede/) | Relatório HTML e tabelas agregadas prontas para consulta. |
| [analise_pede.py](analise_pede.py) e [relatorio_pede.py](relatorio_pede.py) | Processamento da planilha e geração do relatório. |
| [sql/](sql/) e [referencias/](referencias/) | Consultas SQLite usadas pelos scripts e distribuições de referência das perguntas 1 e 2. |
| [databricks/](databricks/README.md) | Alternativa com notebooks de ingestão e conferência. Para visualizar o painel nessa plataforma, importe o arquivo `.lvdash.json` em **Dashboards**, selecione um SQL warehouse e execute o painel. As consultas do dashboard trazem os valores agregados da entrega. |
