# Medidas DAX e Relacionamentos (Power BI)

Os arquivos para importar no Power BI ficam em `data/gold/` depois de rodar `src/etl_auditoria.py`:
- `fato_fretes.csv`
- `dim_calendario.csv`
- `dim_transportadoras.csv`
- `dim_clientes.csv`
- `dim_rotas.csv`

Relacionamentos (1:N):
- `dim_calendario[data_id]` -> `fato_fretes[data_emissao]`
- `dim_transportadoras[transportadora_id]` -> `fato_fretes[transportadora_id]`
- `dim_clientes[cliente_id]` -> `fato_fretes[cliente_id]`
- `dim_rotas[rota_id]` -> `fato_fretes[rota_id]`

## Medidas

```dax
Frete Cobrado Total = SUM(fato_fretes[frete_cobrado_cte])

Frete Contratado Total = SUM(fato_fretes[frete_contratado])

Valor Recuperavel =
CALCULATE(
    SUM(fato_fretes[divergencia_valor]),
    fato_fretes[divergencia_valor] > 0
)

Taxa Divergencia % =
DIVIDE(
    CALCULATE(COUNTROWS(fato_fretes), fato_fretes[status_auditoria] <> "OK"),
    COUNTROWS(fato_fretes),
    0
)

OTIF % = AVERAGE(fato_fretes[otif])

Frete sobre Faturamento % =
DIVIDE([Frete Cobrado Total], SUM(fato_fretes[valor_nf]), 0)

Custo Medio por KM =
DIVIDE([Frete Cobrado Total], SUMX(fato_fretes, RELATED(dim_rotas[distancia_km])), 0)
```
