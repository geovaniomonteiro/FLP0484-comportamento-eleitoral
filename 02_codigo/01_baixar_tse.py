"""01 – Resultados do 2º turno para presidente (2022 e 2026) e eleitorado apto (2022), do TSE.

Fonte: Portal de Dados Abertos do TSE, https://dadosabertos.tse.jus.br/
       (arquivos votacao_candidato_munzona_AAAA e detalhe_votacao_munzona_AAAA)

Saídas em 01_dados/processados/:
  tse_presidente_mun_{2022,2026}.csv  votos por município, turno e candidato
  tse_comparecimento_mun_2022.csv     eleitores aptos e comparecimento por município e turno

Uso: python3 02_codigo/01_baixar_tse.py
Os .zip brutos ficam em 01_dados/brutos/ e não são baixados de novo se já existirem.
"""
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "01_dados/brutos"
PROC = RAIZ / "01_dados/processados"
CDN = "https://cdn.tse.jus.br/estatistica/sead/odsele"


def baixar(nome_zip: str, pasta: str) -> Path:
    destino = BRUTOS / nome_zip
    if not destino.exists():
        print("baixando", nome_zip, flush=True)
        tmp = destino.with_suffix(".part")
        urllib.request.urlretrieve(f"{CDN}/{pasta}/{nome_zip}", tmp)
        tmp.rename(destino)
    return destino


def ler_csv_brasil(z: Path, filtro, colunas):
    """Lê o CSV nacional (_BRASIL.csv, ou concatena as UFs) aplicando o filtro em blocos."""
    with zipfile.ZipFile(z) as zf:
        nomes = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        br = [n for n in nomes if "BRASIL" in n.upper()]
        alvos = br or nomes
        partes = []
        for n in alvos:
            with zf.open(n) as f:
                for bloco in pd.read_csv(io.TextIOWrapper(f, "latin-1"), sep=";", dtype=str,
                                         chunksize=500_000):
                    bloco = bloco[filtro(bloco)]
                    partes.append(bloco[[c for c in colunas if c in bloco.columns]])
    return pd.concat(partes, ignore_index=True)


def votos_presidente(ano: int):
    z = baixar(f"votacao_candidato_munzona_{ano}.zip", "votacao_candidato_munzona")
    cols = ["ANO_ELEICAO", "NR_TURNO", "CD_CARGO", "SG_UF", "CD_MUNICIPIO", "NM_MUNICIPIO",
            "NR_ZONA", "NR_CANDIDATO", "NM_URNA_CANDIDATO", "SG_PARTIDO", "QT_VOTOS_NOMINAIS"]
    df = ler_csv_brasil(z, lambda b: b["CD_CARGO"] == "1", cols)
    df["QT_VOTOS_NOMINAIS"] = pd.to_numeric(df["QT_VOTOS_NOMINAIS"])
    chave = ["ANO_ELEICAO", "NR_TURNO", "CD_CARGO", "SG_UF", "CD_MUNICIPIO", "NM_MUNICIPIO",
             "NR_CANDIDATO", "NM_URNA_CANDIDATO", "SG_PARTIDO"]
    df.groupby(chave, as_index=False)["QT_VOTOS_NOMINAIS"].sum() \
      .to_csv(PROC / f"tse_presidente_mun_{ano}.csv", index=False)  # soma as zonas


def comparecimento(ano: int):
    z = baixar(f"detalhe_votacao_munzona_{ano}.zip", "detalhe_votacao_munzona")
    cols = ["ANO_ELEICAO", "NR_TURNO", "CD_CARGO", "SG_UF", "CD_MUNICIPIO", "NM_MUNICIPIO", "NR_ZONA",
            "QT_APTOS", "QT_COMPARECIMENTO", "QT_ABSTENCOES", "QT_VOTOS_BRANCOS", "QT_VOTOS_NULOS",
            "QT_VOTOS_VALIDOS"]
    df = ler_csv_brasil(z, lambda b: b["CD_CARGO"] == "1", cols)
    num = [c for c in cols if c.startswith("QT_") and c in df.columns]
    df[num] = df[num].apply(pd.to_numeric)
    df.groupby(["ANO_ELEICAO", "NR_TURNO", "SG_UF", "CD_MUNICIPIO", "NM_MUNICIPIO"], as_index=False)[num].sum() \
      .to_csv(PROC / f"tse_comparecimento_mun_{ano}.csv", index=False)


if __name__ == "__main__":
    BRUTOS.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    for ano in (2022, 2026):
        votos_presidente(ano)
        print("ok presidente", ano, flush=True)
    comparecimento(2022)
    print("ok eleitorado 2022", flush=True)
