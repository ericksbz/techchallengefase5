# PEDE no Databricks

## Como executar

1. Copie a pasta `databricks`, o módulo `analise_pede.py` e a pasta `resultados_pede` para a mesma pasta de projeto no Workspace, preservando a estrutura do repositório. Os três arquivos numerados são notebooks no formato source. O módulo Python e os CSVs são arquivos comuns.
2. Coloque o XLSX original em um Volume de acesso restrito. Use compute de notebooks com Unity Catalog, Databricks Runtime 15.4 LTS ou superior, pandas, NumPy e openpyxl. Se faltar o leitor de Excel, execute `%pip install openpyxl` e reinicie o Python antes da ingestão.
3. Execute `01_ingestao`. Preencha `arquivo` com o caminho completo em `/Volumes/...` e `tabela` com um nome dedicado, por exemplo `estudos.pede.alunos_pede`. O catálogo e o esquema devem existir. O notebook verifica o hash e a chave aluno-edição antes de gravar. Cada reexecução substitui o conteúdo da tabela indicada.
4. Execute `03_conferencia` na pasta dos notebooks com o mesmo nome de tabela. Ele chama `02_consultas` na própria sessão. O widget `referencias` aponta para os CSVs agregados da análise local. A tabela final de conferência mostra quantas linhas divergiram em cada consulta. Uma divergência interrompe a execução e a saída identifica os grupos afetados.

## Como consultar uma pergunta

Após executar o notebook 03, acrescente uma célula SQL à mesma sessão. Por exemplo, para investigar a pergunta 11:

```sql
SELECT fase, com_atraso, sinalizados, adicionais, dados_insuficientes
FROM revisao_complementar
WHERE ano = 2025
ORDER BY adicionais DESC, fase;
```

| Pergunta | Resultados disponíveis |
| --- | --- |
| 1. Defasagem | `adequacao` |
| 2. Evolução do IDA | `ida_anual`, `ida_fase`, `composicao_ida`, `componentes`, `fase5_2025`, `disciplinas_2025` e o DataFrame Python `bootstrap` |
| 3. Engajamento | `associacoes`, `engajamento`, `engajamento_dentro_fase` |
| 4. Autoavaliação | `iaa_anual`, `autoavaliacao`, `associacoes` |
| 5. IPS | `ips_por_faixa`, `associacoes` |
| 6. IPP | `psicopedagogia` |
| 7. Ponto de virada | `pv_registro`, `associacoes`, `sensibilidade_ipv` |
| 8. INDE | `multidimensional`, `associacoes` |
| 9. Acompanhamento | `prioridade`, `sensibilidade_regra`, `vinculo` |
| 10. Pedras | `pedras`, `transicoes`, `movimento_pedras` |
| 11. Revisão complementar | `revisao_complementar` |

Em `associacoes`, filtre por `par` e por `fase = 'Todas'` para obter a correlação anual. Em `ida_fase`, a fase −1 representa o total anual e 0 representa ALFA. O notebook preserva a ordem da planilha para repetir as 2.000 reamostragens de IDA com a semente 42. A conferência usa igualdade para contagens inteiras e tolerância absoluta de meia unidade da quinta casa decimal para medidas exportadas.
