# Auditoria de Fretes e Performance Logística

Montei esse projeto para automatizar a conferência de CT-e contra tabela de frete contratada. No dia a dia de transportes, conferir frete peso, pedágio e GRIS nota por nota em planilha acaba deixando passar cobrança a maior ou divergência de peso faturado.

A ideia aqui foi criar uma base simulada parecida com uma operação rodoviária real (CIF/FOB), cruzar os arquivos em Python, gravar tudo num modelo dimensional (Star Schema) em SQLite e deixar as tabelas prontas para puxar no Power BI.

<img width="2025" height="1230" alt="dashboard_preview" src="https://github.com/user-attachments/assets/f200a43b-07aa-4657-a35f-cf0976aaecb9" />

## O que o pipeline faz

- Gera 1.500 embarques fictícios (`nf_faturamento.csv`, `cte_cobrancas.csv`, `tabela_fretes.csv` e `entregas_ocorrencias.csv`) com alguns erros propositais de cobrança, peso divergente e atrasos.
- Recalcula o frete esperado de cada viagem (`frete_peso_base + pedagio_tabelado + valor_nf * gris_pct`) e classifica o CT-e em: `OK`, `COBRANCA_A_MAIOR`, `COBRANCA_A_MENOR` ou `PESO_DIVERGENTE` (com tolerância de R$ 1,00 e 2% de peso).
- Calcula indicadores operacionais: dias de atraso, entrega no prazo, OTIF, custo por km e custo por tonelada.
- Carrega 1 tabela fato (`fato_fretes`) e 4 dimensões (`dim_calendario`, `dim_transportadoras`, `dim_clientes`, `dim_rotas`) no banco `data/dw_fretes.db` e exporta os CSVs finais em `data/gold/`.

## Como rodar

Requer Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate  # no Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/gerar_dados.py
python src/etl_auditoria.py
```

Para rodar os testes:

```bash
pytest -v
```

## SQL e Power BI

- `sql/schema_star.sql`: criação das tabelas do modelo dimensional (usei SQLite para facilitar rodar local sem subir servidor, mas o modelo sobe fácil em PostgreSQL).
- `sql/queries_auditoria.sql`: consultas de valor recuperável, OTIF por transportadora, rotas mais caras e percentual de frete sobre faturamento.
- `powerbi/medidas_dax.md`: relacionamentos e medidas DAX que usei de base para montar o painel no Power BI conectando nos arquivos de `data/gold/`.
