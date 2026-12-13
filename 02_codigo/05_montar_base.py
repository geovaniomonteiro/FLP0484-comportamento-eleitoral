"""05 – Monta a base analítica do trabalho: uma linha por município (código IBGE).

Junta o voto em Lula (TSE), o eleitorado apto, os dados do Censo e do PIB (IBGE) e os fluxos do programa
(CGU), e calcula a medida do corte e os controles usados nos modelos.

Medida do corte (por 100 eleitores aptos em 2022), calculada no script 06:
  corte = 100 * (saídas definitivas nos meses do pente-fino − 2 × saídas mensais normais de 2022) / aptos 2022
Os meses do pente-fino são os de 2023 em que as saídas definitivas superam o dobro da mediana mensal do ano
(março e julho de 2023).

Entradas: 01_dados/processados/{ibge_municipios, tse_presidente_mun_2022, tse_presidente_mun_2026,
          tse_comparecimento_mun_2022, ibge_religiao_mun_2022, ibge_cor_raca_mun_2022, ibge_pib_mun,
          cgu_fluxos_mun}.csv
Saída:    01_dados/processados/base_pentefino.csv
Uso: python3 02_codigo/05_montar_base.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

import municipios as mb  # módulo auxiliar na mesma pasta

RAIZ = Path(__file__).resolve().parent.parent
PROC = RAIZ / "01_dados/processados"
MESES_2023 = [f"2023{m:02d}" for m in range(1, 13)]
K = ["SG_UF", "CD_MUNICIPIO", "NM_MUNICIPIO"]


def janela_pentefino(f) -> list[str]:
    """Meses de 2023 em que as saídas definitivas superam 2x a mediana mensal de 2023."""
    s = pd.Series({m: f[f"saida_def_{m}"].sum() for m in MESES_2023})
    return [m for m in MESES_2023 if s[m] > 2 * s.median()]


def tse_mun(df, fonte):
    df, falta = mb.parear_tse(df.assign(CD_MUNICIPIO=df.CD_MUNICIPIO.astype(int)), fonte)
    if len(falta):
        print(f"{fonte}: {len(falta)} municípios sem código IBGE")
    return df.dropna(subset=["cod_ibge"]).astype({"cod_ibge": int})


def lula_2t(ano):
    """% de Lula (PT) nos votos válidos do 2º turno, por município (sem exterior e voto em trânsito)."""
    p = pd.read_csv(PROC / f"tse_presidente_mun_{ano}.csv")
    p = p[(p.NR_TURNO == 2) & ~p.SG_UF.isin(["ZZ", "VT"])]
    tot = p.groupby(K).QT_VOTOS_NOMINAIS.sum()
    pt = p[p.SG_PARTIDO == "PT"].groupby(K).QT_VOTOS_NOMINAIS.sum()
    s = (100 * pt / tot).rename(f"pt_2t_{ano}").reset_index()
    return tse_mun(s, f"TSE presidente {ano}")[["cod_ibge", f"pt_2t_{ano}"]]


def main():
    b = mb.municipios_ibge()[["cod_ibge", "uf", "municipio"]]
    for ano in (2022, 2026):
        b = b.merge(lula_2t(ano), on="cod_ibge", how="left")

    c = pd.read_csv(PROC / "tse_comparecimento_mun_2022.csv")
    c = c[(c.NR_TURNO == 2) & (c.SG_UF != "ZZ")].groupby(K, as_index=False).QT_APTOS.sum()
    c = tse_mun(c.rename(columns={"QT_APTOS": "aptos_2022"}), "TSE eleitorado 2022")
    b = b.merge(c[["cod_ibge", "aptos_2022"]], on="cod_ibge", how="left")

    r = pd.read_csv(PROC / "ibge_religiao_mun_2022.csv")
    b = b.merge(r[["cod_ibge", "pop10", "pct_evangelicos"]], on="cod_ibge", how="left")
    r = pd.read_csv(PROC / "ibge_cor_raca_mun_2022.csv")
    b = b.merge(r[["cod_ibge", "pct_negros"]], on="cod_ibge", how="left")
    b = b.merge(pd.read_csv(PROC / "ibge_pib_mun.csv")[["cod_ibge", "pib_2021"]], on="cod_ibge", how="left")

    f = pd.read_csv(PROC / "cgu_fluxos_mun.csv")
    jan = janela_pentefino(f)
    f, falta = mb.parear(f, "uf", "municipio", mb.municipios_ibge(), "CGU")
    if len(falta):
        print(f"CGU: {len(falta)} municípios sem código IBGE")
    cols = ["fam_202212", "churn_2022", "entrantes_2022"] + [f"saida_def_{m}" for m in MESES_2023]
    f = f.dropna(subset=["cod_ibge"]).groupby("cod_ibge", as_index=False)[cols].sum()
    b = b.merge(f, on="cod_ibge", how="left")

    pop = b.pop10 / 100
    b["saidas_janela"] = b[[f"saida_def_{m}" for m in jan]].sum(1)
    b["d_lula"] = b.pt_2t_2026 - b.pt_2t_2022           # variável dependente (pontos percentuais)
    b["churn_2022_100"] = b.churn_2022 / pop             # saídas normais em 2022, por 100 hab.
    b["cob_2022"] = b.fam_202212 / pop                   # famílias no programa em dez./2022, por 100 hab.
    b["entr22_100"] = b.entrantes_2022 / pop             # entradas de jan.–out./2022, por 100 hab.
    b["log_pop"] = np.log(b.pop10)
    b["log_pibpc_2021"] = np.log(1000 * b.pib_2021 / b.pop10)
    b.to_csv(PROC / "base_pentefino.csv", index=False)
    print("janela do pente-fino:", jan, "| base:", b.shape)


if __name__ == "__main__":
    main()
