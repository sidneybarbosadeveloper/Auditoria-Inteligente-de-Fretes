from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 42
N_EMBARQUES = 1500

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

TRANSPORTADORAS = [
    (1, "TransNordeste Express", "Lotação", "BA"),
    (2, "Rodoviário Atlântico", "Lotação", "SP"),
    (3, "Rápido Cerrado Cargas", "Fracionado", "MG"),
    (4, "SulBrasil Logística", "Lotação", "PR"),
    (5, "ViaLeste Transportes", "Fracionado", "RJ"),
    (6, "Expresso São Francisco", "Lotação", "PE"),
]

CLIENTES = [
    (101, "Construtora Horizonte", "Construção Civil", "CIF"),
    (102, "Indústria Química Delta", "Químico", "CIF"),
    (103, "Distribuidora Alfa Sul", "Atacado", "FOB"),
    (104, "Materiais Prime Ltda", "Construção Civil", "CIF"),
    (105, "AgroFertil Norte", "Agronegócio", "FOB"),
    (106, "Metalúrgica Brava", "Industrial", "CIF"),
    (107, "Rede Super Obra", "Varejo", "CIF"),
    (108, "Cerâmica Imperial", "Construção Civil", "FOB"),
]

ROTAS = [
    (1, "Camaçari", "BA", "Salvador", "BA", 52, "Nordeste", 1),
    (2, "Camaçari", "BA", "Feira de Santana", "BA", 115, "Nordeste", 1),
    (3, "Camaçari", "BA", "Aracaju", "SE", 310, "Nordeste", 2),
    (4, "Camaçari", "BA", "Recife", "PE", 785, "Nordeste", 3),
    (5, "Camaçari", "BA", "Fortaleza", "CE", 1180, "Nordeste", 4),
    (6, "Camaçari", "BA", "Belo Horizonte", "MG", 1380, "Sudeste", 5),
    (7, "Camaçari", "BA", "São Paulo", "SP", 1960, "Sudeste", 6),
    (8, "Camaçari", "BA", "Curitiba", "PR", 2380, "Sul", 7),
    (9, "São Paulo", "SP", "Rio de Janeiro", "RJ", 435, "Sudeste", 2),
    (10, "São Paulo", "SP", "Goiânia", "GO", 925, "Centro-Oeste", 3),
    (11, "Belo Horizonte", "MG", "Vitória", "ES", 525, "Sudeste", 2),
    (12, "Curitiba", "PR", "Porto Alegre", "RS", 710, "Sul", 3),
]

VEICULOS = {
    "Toco": {"capacidade_kg": 6000, "tarifa_km": 4.80, "gris_pct": 0.0025},
    "Truck": {"capacidade_kg": 14000, "tarifa_km": 6.40, "gris_pct": 0.0025},
    "Carreta 5 Eixos": {"capacidade_kg": 27000, "tarifa_km": 8.90, "gris_pct": 0.0030},
    "Carreta LS": {"capacidade_kg": 32000, "tarifa_km": 10.20, "gris_pct": 0.0030},
}


def gerar_dados_brutos(output_dir: Path = RAW_DIR, n_embarques: int = N_EMBARQUES) -> None:
    rng = np.random.default_rng(SEED)
    output_dir.mkdir(parents=True, exist_ok=True)

    tarifas_rows = []
    for rota in ROTAS:
        rota_id, orig_c, orig_uf, dest_c, dest_uf, dist_km, regiao, prazo_dias = rota
        for veiculo, specs in VEICULOS.items():
            pedagio = round((dist_km / 120) * (18.5 if "Carreta" in veiculo else 11.0), 2)
            frete_base = round(max(dist_km * specs["tarifa_km"], 450.0), 2)
            tarifas_rows.append({
                "rota_id": rota_id,
                "origem_cidade": orig_c,
                "origem_uf": orig_uf,
                "destino_cidade": dest_c,
                "destino_uf": dest_uf,
                "distancia_km": dist_km,
                "regiao_destino": regiao,
                "prazo_contratado_dias": prazo_dias,
                "veiculo_tipo": veiculo,
                "frete_peso_base": frete_base,
                "pedagio_tabelado": pedagio,
                "gris_pct": specs["gris_pct"],
            })
    df_tarifas = pd.DataFrame(tarifas_rows)
    df_tarifas.to_csv(output_dir / "tabela_fretes.csv", index=False)

    data_inicio = datetime(2025, 1, 1)
    nf_rows, cte_rows, entrega_rows = [], [], []
    veiculos_nomes = list(VEICULOS.keys())

    for i in range(1, n_embarques + 1):
        nf_num = f"NF-{100000 + i}"
        cte_num = f"CTE-{500000 + i}"
        dt_emissao = data_inicio + timedelta(days=int(rng.integers(0, 365)))

        transp = TRANSPORTADORAS[int(rng.integers(0, len(TRANSPORTADORAS)))]
        cli = CLIENTES[int(rng.integers(0, len(CLIENTES)))]
        rota = ROTAS[int(rng.integers(0, len(ROTAS)))]
        veic = veiculos_nomes[int(rng.choice(len(veiculos_nomes), p=[0.20, 0.35, 0.30, 0.15]))]

        cap = VEICULOS[veic]["capacidade_kg"]
        peso_nf = round(float(rng.uniform(cap * 0.45, cap * 0.98)), 1)
        valor_nf = round(float(peso_nf * rng.uniform(6.5, 18.0)), 2)

        tarifa_row = df_tarifas[(df_tarifas["rota_id"] == rota[0]) & (df_tarifas["veiculo_tipo"] == veic)].iloc[0]
        frete_esperado = round(
            tarifa_row["frete_peso_base"]
            + tarifa_row["pedagio_tabelado"]
            + (valor_nf * tarifa_row["gris_pct"]),
            2,
        )

        # simula desvios de faturamento para testar a auditoria
        cenario = rng.choice(["OK", "A_MAIOR", "A_MENOR", "PESO_DIVERGENTE"], p=[0.74, 0.15, 0.05, 0.06])
        peso_cte = peso_nf
        frete_cobrado = frete_esperado

        if cenario == "A_MAIOR":
            fator = rng.uniform(1.06, 1.24) if transp[0] in (2, 5) else rng.uniform(1.04, 1.15)
            frete_cobrado = round(frete_esperado * float(fator), 2)
        elif cenario == "A_MENOR":
            frete_cobrado = round(frete_esperado * float(rng.uniform(0.88, 0.96)), 2)
        elif cenario == "PESO_DIVERGENTE":
            peso_cte = round(peso_nf * float(rng.uniform(1.08, 1.22)), 1)
            frete_cobrado = round(frete_esperado * float(rng.uniform(1.05, 1.14)), 2)

        prazo_dias = int(rota[7])
        dt_prevista = dt_emissao + timedelta(days=prazo_dias)
        prob_atraso = 0.22 if transp[0] in (3, 5) else 0.11
        if rng.random() < prob_atraso:
            atraso = int(rng.choice([1, 2, 3, 4, 5], p=[0.40, 0.30, 0.15, 0.10, 0.05]))
        else:
            atraso = int(rng.choice([-1, 0], p=[0.25, 0.75]))
        dt_entrega = dt_prevista + timedelta(days=atraso)

        avaria = 1 if rng.random() < 0.03 else 0

        nf_rows.append({
            "nf_numero": nf_num,
            "data_emissao": dt_emissao.strftime("%Y-%m-%d"),
            "cliente_id": cli[0],
            "nome_cliente": cli[1],
            "segmento": cli[2],
            "tipo_frete": cli[3],
            "rota_id": rota[0],
            "veiculo_tipo": veic,
            "peso_nf_kg": peso_nf,
            "valor_nf": valor_nf,
        })

        cte_rows.append({
            "cte_numero": cte_num,
            "nf_numero": nf_num,
            "transportadora_id": transp[0],
            "nome_transportadora": transp[1],
            "modalidade": transp[2],
            "uf_matriz": transp[3],
            "peso_cte_kg": peso_cte,
            "frete_cobrado_cte": frete_cobrado,
        })

        entrega_rows.append({
            "cte_numero": cte_num,
            "data_previsao": dt_prevista.strftime("%Y-%m-%d"),
            "data_entrega": dt_entrega.strftime("%Y-%m-%d"),
            "ocorrencia_avaria": avaria,
        })

    pd.DataFrame(nf_rows).to_csv(output_dir / "nf_faturamento.csv", index=False)
    pd.DataFrame(cte_rows).to_csv(output_dir / "cte_cobrancas.csv", index=False)
    pd.DataFrame(entrega_rows).to_csv(output_dir / "entregas_ocorrencias.csv", index=False)
    print(f"Base gerada: {n_embarques} embarques salvos em {output_dir}")


if __name__ == "__main__":
    gerar_dados_brutos()
