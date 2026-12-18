from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
GOLD_DIR = BASE_DIR / "data" / "gold"
DB_PATH = BASE_DIR / "data" / "dw_fretes.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema_star.sql"
DOCS_DIR = BASE_DIR / "docs"

# tolerância para evitar falso positivo por centavos ou diferença pequena de balança
TOLERANCIA_VALOR = 1.00
TOLERANCIA_PESO_PCT = 0.02

MESES_PT = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}
DIAS_PT = {
    0: "Seg", 1: "Ter", 2: "Qua", 3: "Qui", 4: "Sex", 5: "Sáb", 6: "Dom",
}


def classificar_auditoria(row: pd.Series) -> str:
    diff_valor = row["divergencia_valor"]
    diff_peso_pct = abs(row["peso_cte_kg"] - row["peso_nf_kg"]) / max(row["peso_nf_kg"], 1.0)

    if diff_peso_pct > TOLERANCIA_PESO_PCT and diff_valor > TOLERANCIA_VALOR:
        return "PESO_DIVERGENTE"
    if diff_valor > TOLERANCIA_VALOR:
        return "COBRANCA_A_MAIOR"
    if diff_valor < -TOLERANCIA_VALOR:
        return "COBRANCA_A_MENOR"
    return "OK"


def executar_transformacao(raw_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    df_tarifas = pd.read_csv(raw_dir / "tabela_fretes.csv")
    df_nf = pd.read_csv(raw_dir / "nf_faturamento.csv")
    df_cte = pd.read_csv(raw_dir / "cte_cobrancas.csv")
    df_ent = pd.read_csv(raw_dir / "entregas_ocorrencias.csv")

    df = (
        df_cte.merge(df_nf, on="nf_numero", how="inner")
        .merge(df_tarifas, on=["rota_id", "veiculo_tipo"], how="left")
        .merge(df_ent, on="cte_numero", how="left")
    )

    df["frete_contratado"] = (
        df["frete_peso_base"]
        + df["pedagio_tabelado"]
        + (df["valor_nf"] * df["gris_pct"])
    ).round(2)

    df["divergencia_valor"] = (df["frete_cobrado_cte"] - df["frete_contratado"]).round(2)
    df["status_auditoria"] = df.apply(classificar_auditoria, axis=1)

    dt_prev = pd.to_datetime(df["data_previsao"])
    dt_ent = pd.to_datetime(df["data_entrega"])
    df["dias_atraso"] = (dt_ent - dt_prev).dt.days.clip(lower=0).astype(int)
    df["entregue_no_prazo"] = (dt_ent <= dt_prev).astype(int)
    df["entrega_sem_avaria"] = (df["ocorrencia_avaria"] == 0).astype(int)
    df["otif"] = ((df["entregue_no_prazo"] == 1) & (df["entrega_sem_avaria"] == 1)).astype(int)

    df["custo_por_km"] = (df["frete_cobrado_cte"] / df["distancia_km"]).round(2)
    df["custo_por_ton"] = (df["frete_cobrado_cte"] / (df["peso_nf_kg"] / 1000.0)).round(2)

    datas = pd.to_datetime(df["data_emissao"].unique())
    dim_calendario = pd.DataFrame({"dt": sorted(datas)})
    dim_calendario["data_id"] = dim_calendario["dt"].dt.strftime("%Y-%m-%d")
    dim_calendario["ano"] = dim_calendario["dt"].dt.year
    dim_calendario["mes"] = dim_calendario["dt"].dt.month
    dim_calendario["nome_mes"] = dim_calendario["mes"].map(MESES_PT)
    dim_calendario["trimestre"] = dim_calendario["dt"].dt.quarter
    dim_calendario["dia_semana"] = dim_calendario["dt"].dt.dayofweek.map(DIAS_PT)
    dim_calendario = dim_calendario.drop(columns=["dt"])

    dim_transportadoras = (
        df[["transportadora_id", "nome_transportadora", "modalidade", "uf_matriz"]]
        .drop_duplicates()
        .sort_values("transportadora_id")
    )

    dim_clientes = (
        df[["cliente_id", "nome_cliente", "segmento", "tipo_frete"]]
        .rename(columns={"tipo_frete": "tipo_frete_padrao"})
        .drop_duplicates()
        .sort_values("cliente_id")
    )

    dim_rotas = (
        df[["rota_id", "origem_cidade", "origem_uf", "destino_cidade", "destino_uf", "distancia_km", "regiao_destino"]]
        .drop_duplicates()
        .sort_values("rota_id")
    )

    fato_cols = [
        "cte_numero", "nf_numero", "data_emissao", "data_previsao", "data_entrega",
        "transportadora_id", "cliente_id", "rota_id", "tipo_frete", "veiculo_tipo",
        "peso_nf_kg", "peso_cte_kg", "valor_nf", "frete_contratado", "frete_cobrado_cte",
        "divergencia_valor", "status_auditoria", "dias_atraso", "entregue_no_prazo",
        "entrega_sem_avaria", "otif", "custo_por_km", "custo_por_ton",
    ]
    fato_fretes = df[fato_cols].copy()

    return {
        "dim_calendario": dim_calendario,
        "dim_transportadoras": dim_transportadoras,
        "dim_clientes": dim_clientes,
        "dim_rotas": dim_rotas,
        "fato_fretes": fato_fretes,
    }


def carregar_dw(tabelas: dict[str, pd.DataFrame], db_path: Path = DB_PATH, gold_dir: Path = GOLD_DIR) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    gold_dir.mkdir(parents=True, exist_ok=True)

    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        for nome, df in tabelas.items():
            df.to_sql(nome, conn, if_exists="append", index=False)
            df.to_csv(gold_dir / f"{nome}.csv", index=False)

    print(f"DW atualizado em {db_path} e CSVs exportados para {gold_dir}")


def gerar_visual_executivo(tabelas: dict[str, pd.DataFrame], output_path: Path = DOCS_DIR / "dashboard_preview.png") -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fato = tabelas["fato_fretes"]
    transp = tabelas["dim_transportadoras"]
    cal = tabelas["dim_calendario"]

    df_full = fato.merge(transp, on="transportadora_id").merge(cal, left_on="data_emissao", right_on="data_id")

    plt.style.use("default")
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2), facecolor="#F8FAFC")
    fig.suptitle("Auditoria de Fretes e SLA — Visão Geral", fontsize=15, fontweight="bold", color="#0F172A", y=0.97)

    total_cobrado = fato["frete_cobrado_cte"].sum()
    recuperavel = fato.loc[fato["divergencia_valor"] > 0, "divergencia_valor"].sum()
    otif_geral = fato["otif"].mean() * 100
    taxa_div = (fato["status_auditoria"] != "OK").mean() * 100
    fig.text(
        0.5, 0.915,
        f"Frete auditado: R$ {total_cobrado:,.2f}  |  Recuperável: R$ {recuperavel:,.2f}  |  "
        f"OTIF: {otif_geral:.1f}%  |  Divergências: {taxa_div:.1f}%",
        ha="center", fontsize=10, color="#1D4ED8", fontweight="bold",
    )

    for ax in axes.flat:
        ax.set_facecolor("#FFFFFF")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_color("#CBD5E1")
        ax.grid(axis="x", linestyle="--", alpha=0.35, color="#94A3B8")
        ax.tick_params(colors="#334155", labelsize=9)

    ax1 = axes[0, 0]
    rec_t = (
        df_full[df_full["divergencia_valor"] > 0]
        .groupby("nome_transportadora")["divergencia_valor"]
        .sum()
        .sort_values()
    )
    bars = ax1.barh(rec_t.index, rec_t.values, color="#DC2626", height=0.58)
    ax1.set_title("Cobrança a Maior por Transportadora (R$)", fontsize=11, color="#0F172A", pad=8)
    ax1.xaxis.set_major_formatter(mtick.StrMethodFormatter("R$ {x:,.0f}"))
    for b in bars:
        ax1.text(b.get_width() + 500, b.get_y() + b.get_height() / 2, f"R$ {b.get_width():,.0f}",
                 va="center", fontsize=8.5, color="#1E293B")
    ax1.set_xlim(0, rec_t.max() * 1.25)

    ax2 = axes[0, 1]
    otif_t = (df_full.groupby("nome_transportadora")["otif"].mean() * 100).sort_values()
    colors_otif = ["#DC2626" if v < 80 else "#15803D" if v >= 87 else "#D97706" for v in otif_t.values]
    bars2 = ax2.barh(otif_t.index, otif_t.values, color=colors_otif, height=0.58)
    ax2.axvline(85, color="#1D4ED8", linestyle="--", linewidth=1.2, label="Meta 85%")
    ax2.set_title("OTIF por Transportadora (%)", fontsize=11, color="#0F172A", pad=8)
    ax2.set_xlim(0, 106)
    for b in bars2:
        ax2.text(b.get_width() + 1.2, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}%",
                 va="center", fontsize=8.5, color="#1E293B")
    ax2.legend(loc="lower right", frameon=False, fontsize=8.5)

    ax3 = axes[1, 0]
    ax3.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax3.grid(axis="x", visible=False)
    mensal = df_full.groupby(["mes", "nome_mes"]).agg(
        cobrado=("frete_cobrado_cte", "sum"),
        recuperavel=("divergencia_valor", lambda s: s[s > 0].sum()),
    ).reset_index().sort_values("mes")
    ax3.plot(mensal["nome_mes"], mensal["cobrado"] / 1000, marker="o", color="#1D4ED8", linewidth=2.2)
    ax3_twin = ax3.twinx()
    ax3_twin.bar(mensal["nome_mes"], mensal["recuperavel"] / 1000, alpha=0.30, color="#DC2626", width=0.5)
    ax3_twin.spines["top"].set_visible(False)
    ax3_twin.spines["right"].set_color("#CBD5E1")
    ax3_twin.tick_params(colors="#B91C1C", labelsize=8.5)
    ax3.set_title("Frete Mensal vs Valor Recuperável", fontsize=11, color="#0F172A", pad=8)
    ax3.set_ylabel("Frete total (R$ mil)", color="#1D4ED8", fontsize=9)
    ax3_twin.set_ylabel("Recuperável (R$ mil)", color="#B91C1C", fontsize=9)

    ax4 = axes[1, 1]
    ax4.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax4.grid(axis="x", visible=False)
    st = fato["status_auditoria"].value_counts()
    palette = {"OK": "#15803D", "COBRANCA_A_MAIOR": "#DC2626", "PESO_DIVERGENTE": "#D97706", "COBRANCA_A_MENOR": "#2563EB"}
    bars4 = ax4.bar(st.index, st.values, color=[palette.get(k, "#64748B") for k in st.index], width=0.52)
    ax4.set_title("Distribuição por Status de Auditoria", fontsize=11, color="#0F172A", pad=8)
    ax4.tick_params(axis="x", labelsize=8)
    for b in bars4:
        pct = 100 * b.get_height() / len(fato)
        ax4.text(b.get_x() + b.get_width() / 2, b.get_height() + 18, f"{int(b.get_height())}\n({pct:.1f}%)",
                 ha="center", va="bottom", fontsize=8.5, color="#1E293B")
    ax4.set_ylim(0, st.max() * 1.22)

    plt.tight_layout(rect=[0, 0, 1, 0.89])
    plt.savefig(output_path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Gráfico salvo em {output_path}")


def main() -> None:
    if not (RAW_DIR / "cte_cobrancas.csv").exists():
        from gerar_dados import gerar_dados_brutos
        gerar_dados_brutos()
    tabelas = executar_transformacao()
    carregar_dw(tabelas)
    gerar_visual_executivo(tabelas)

    fato = tabelas["fato_fretes"]
    print(f"CT-es auditados : {len(fato)}")
    print(f"Frete cobrado   : R$ {fato['frete_cobrado_cte'].sum():,.2f}")
    print(f"Valor a maior   : R$ {fato.loc[fato['divergencia_valor'] > 0, 'divergencia_valor'].sum():,.2f}")
    print(f"OTIF médio      : {fato['otif'].mean() * 100:.2f}%")


if __name__ == "__main__":
    main()
