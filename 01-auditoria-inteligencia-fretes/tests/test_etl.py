from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from gerar_dados import gerar_dados_brutos
from etl_auditoria import executar_transformacao, carregar_dw


def test_pipeline_auditoria_completo(tmp_path):
    raw_dir = tmp_path / "raw"
    gold_dir = tmp_path / "gold"
    db_path = tmp_path / "dw_test.db"

    gerar_dados_brutos(output_dir=raw_dir, n_embarques=100)
    tabelas = executar_transformacao(raw_dir=raw_dir)
    carregar_dw(tabelas, db_path=db_path, gold_dir=gold_dir)

    fato = tabelas["fato_fretes"]
    assert len(fato) == 100
    assert db_path.exists()
    assert (gold_dir / "fato_fretes.csv").exists()
    assert set(fato["status_auditoria"].unique()).issubset(
        {"OK", "COBRANCA_A_MAIOR", "COBRANCA_A_MENOR", "PESO_DIVERGENTE"}
    )
    assert ((fato["otif"] == 0) | (fato["otif"] == 1)).all()
    assert (fato["custo_por_km"] > 0).all()
