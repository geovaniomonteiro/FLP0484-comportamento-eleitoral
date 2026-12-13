"""02 – Dados municipais do IBGE: religião e cor ou raça (Censo 2022) e PIB (2021).

Fontes (API de agregados do IBGE, https://servicodados.ibge.gov.br/api/docs/agregados):
  SIDRA 9537 – pessoas de 10 anos ou mais por religião (Censo 2022)
  SIDRA 9606 – população residente por cor ou raça (Censo 2022)
  SIDRA 5938 – Produto Interno Bruto dos Municípios, variável 37 (PIB a preços correntes)

Saídas em 01_dados/processados/:
  ibge_religiao_mun_2022.csv  cod_ibge, pop10, pct_evangelicos, pct_catolicos, pct_sem_religiao
  ibge_cor_raca_mun_2022.csv  cod_ibge, pop_total, pretos, pardos, pct_negros
  ibge_pib_mun.csv            cod_ibge, pib_2021, pib_2023 (mil R$)

Uso: python3 02_codigo/02_baixar_ibge.py
"""
import json
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PROC = RAIZ / "01_dados/processados"


def religiao():
    cats = {"95278": "pop10", "95277": "evangelicos", "95263": "catolicos", "2836": "sem_religiao"}
    url = ("https://servicodados.ibge.gov.br/api/v3/agregados/9537/periodos/2022/variaveis/140"
           f"?localidades=N6[all]&classificacao=133[{','.join(cats)}]|2[6794]|58[95253]")
    dados = json.load(urllib.request.urlopen(url, timeout=300))
    linhas = {}
    for bloco in dados[0]["resultados"]:
        cat = next(c for c in bloco["classificacoes"] if c["id"] == "133")["categoria"]
        nome = cats[next(iter(cat))]
        for s in bloco["series"]:
            v = s["serie"]["2022"]
            linhas.setdefault(s["localidade"]["id"], {})[nome] = pd.to_numeric(v, errors="coerce")
    df = pd.DataFrame.from_dict(linhas, orient="index").rename_axis("cod_ibge").reset_index()
    for c in ["evangelicos", "catolicos", "sem_religiao"]:
        df[f"pct_{c}"] = 100 * df[c] / df["pop10"]
    df.to_csv(PROC / "ibge_religiao_mun_2022.csv", index=False)
    print("religião:", len(df), "municípios")


def cor_raca():
    """Censo 2022, tabela 9606: % de pretos e pardos na população residente (controle de Corrêa, 2015)."""
    cats = {"95251": "pop_total", "2777": "pretos", "2779": "pardos"}
    url = ("https://servicodados.ibge.gov.br/api/v3/agregados/9606/periodos/2022/variaveis/93"
           f"?localidades=N6[all]&classificacao=86[{','.join(cats)}]|2[6794]|287[100362]")
    dados = json.load(urllib.request.urlopen(url, timeout=300))
    linhas = {}
    for bloco in dados[0]["resultados"]:
        cat = next(c for c in bloco["classificacoes"] if c["id"] == "86")["categoria"]
        nome = cats[next(iter(cat))]
        for s in bloco["series"]:
            linhas.setdefault(s["localidade"]["id"], {})[nome] = pd.to_numeric(s["serie"]["2022"], errors="coerce")
    df = pd.DataFrame.from_dict(linhas, orient="index").rename_axis("cod_ibge").reset_index()
    df["pct_negros"] = 100 * (df.pretos + df.pardos) / df.pop_total
    df.to_csv(PROC / "ibge_cor_raca_mun_2022.csv", index=False)
    print("cor ou raça:", len(df), "municípios")


def pib():
    url = ("https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/2021|2023/variaveis/37"
           "?localidades=N6[all]")
    d = json.load(urllib.request.urlopen(url, timeout=300))
    linhas = {}
    for s in d[0]["resultados"][0]["series"]:
        cod = int(s["localidade"]["id"])
        for ano, v in s["serie"].items():
            linhas.setdefault(cod, {})[f"pib_{ano}"] = pd.to_numeric(v, errors="coerce")  # mil R$
    df = pd.DataFrame.from_dict(linhas, orient="index").rename_axis("cod_ibge").reset_index()
    df.to_csv(PROC / "ibge_pib_mun.csv", index=False)
    print("PIB:", len(df), "municípios")


if __name__ == "__main__":
    PROC.mkdir(parents=True, exist_ok=True)
    religiao()
    cor_raca()
    pib()
