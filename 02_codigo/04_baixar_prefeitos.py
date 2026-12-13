"""04 – Prefeitos eleitos em 2020: podiam concorrer em 2024? Foram reeleitos?

O corte de 2023 foi decidido em Brasília, mas executado pelas prefeituras (CRAS e Cadastro Único).
Este script monta, por município, a situação do prefeito eleito em 2020 na eleição de 2024:
  - prefeito em exercício = eleito na eleição ordinária de 2020 (1º ou 2º turno)
  - elegível = não tinha sido eleito prefeito em 2016 (quem está no 2º mandato não pode concorrer)
  - concorreu = aparece como candidato a prefeito em 2024 (mesmo título eleitoral)
  - reeleito = foi eleito em 2024 (verdadeiro ou falso, entre os elegíveis, tenha ou não concorrido)
  - voto do prefeito em 2020 = % dos votos válidos no 1º turno (ponto de partida dos modelos)
  - partido do prefeito em 2020 (define o campo do presidente: PT, PCdoB, PV, PSB, PDT, PSOL e Rede)
A pessoa é seguida pelo título eleitoral, porque o TSE deixou de divulgar o CPF em 2024.

Fontes: TSE, consulta_cand_AAAA (2016, 2020, 2024) e votacao_candidato_munzona_AAAA (2020, 2024)
Saída: 01_dados/processados/tse_prefeitos_2020_2024.csv
Uso: python3 02_codigo/04_baixar_prefeitos.py
"""
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

import municipios as mb  # módulo auxiliar na mesma pasta

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS, PROC = RAIZ / "01_dados/brutos", RAIZ / "01_dados/processados"
CDN = "https://cdn.tse.jus.br/estatistica/sead/odsele"


def baixar(pasta, ano):
    z = BRUTOS / f"{pasta}_{ano}.zip"
    if not z.exists():
        urllib.request.urlretrieve(f"{CDN}/{pasta}/{pasta}_{ano}.zip", z)
    return z


def ordinaria(d):
    return d[d.NM_TIPO_ELEICAO.str.upper().str.contains("ORDIN")]


def candidatos(ano):
    """Candidatos a prefeito da eleição ordinária, com título eleitoral e resultado."""
    with zipfile.ZipFile(baixar("consulta_cand", ano)) as zf:
        nome = next(n for n in zf.namelist() if n.endswith("BRASIL.csv"))
        d = pd.read_csv(zf.open(nome), sep=";", encoding="latin-1", dtype=str,
                        usecols=["NM_TIPO_ELEICAO", "NR_TURNO", "SG_UF", "SG_UE", "NM_UE", "CD_CARGO", "SQ_CANDIDATO",
                                 "NR_TITULO_ELEITORAL_CANDIDATO", "SG_PARTIDO", "DS_SITUACAO_CANDIDATURA",
                                 "DS_SIT_TOT_TURNO"])
    d = ordinaria(d[d.CD_CARGO == "11"])
    d["eleito"] = d.DS_SIT_TOT_TURNO.eq("ELEITO")
    # uma linha por candidato: se houve 2º turno, vale o resultado final
    d = d.sort_values("NR_TURNO").groupby(["SG_UE", "SQ_CANDIDATO"], as_index=False).last()
    return d.rename(columns={"NR_TITULO_ELEITORAL_CANDIDATO": "titulo"})


def votos_1t(ano):
    """% dos votos válidos de cada candidato a prefeito no 1º turno."""
    with zipfile.ZipFile(baixar("votacao_candidato_munzona", ano)) as zf:
        partes = []
        for n in zf.namelist():
            if not n.endswith(".csv") or "BRASIL" in n:
                continue
            d = pd.read_csv(zf.open(n), sep=";", encoding="latin-1", dtype=str)
            partes.append(d[(d.CD_CARGO == "11") & (d.NR_TURNO == "1")])
    d = ordinaria(pd.concat(partes))
    col = "QT_VOTOS_NOMINAIS_VALIDOS" if "QT_VOTOS_NOMINAIS_VALIDOS" in d else "QT_VOTOS_NOMINAIS"
    d["v"] = pd.to_numeric(d[col], errors="coerce").fillna(0)
    if col == "QT_VOTOS_NOMINAIS":  # 2016: votos de candidaturas indeferidas não são válidos
        d.loc[d.DS_SITUACAO_CANDIDATURA.str.contains("INDEFERIDO|CANCELADO|RENÚNCIA", na=False), "v"] = 0
    v = d.groupby(["SG_UE", "SQ_CANDIDATO", "SG_PARTIDO"], as_index=False).v.sum()
    v["pct"] = 100 * v.v / v.groupby("SG_UE").v.transform("sum")
    return v


def ciclo(t0):
    t1, tm = t0 + 4, t0 - 4
    c0, c1, cm = candidatos(t0), candidatos(t1), candidatos(tm)
    v0, v1 = votos_1t(t0), votos_1t(t1)

    pref = c0[c0.eleito].drop_duplicates("SG_UE")[["SG_UF", "SG_UE", "NM_UE", "SQ_CANDIDATO", "titulo", "SG_PARTIDO"]]
    pref = pref.merge(v0[["SQ_CANDIDATO", "pct"]].rename(columns={"pct": "voto_pref_t0"}), on="SQ_CANDIDATO", how="left")
    pref["elegivel"] = ~pref.titulo.isin(set(cm.loc[cm.eleito, "titulo"]))

    # o mesmo prefeito em t1 (concorrendo no mesmo município)
    c1v = c1.merge(v1[["SQ_CANDIDATO", "pct"]], on="SQ_CANDIDATO", how="left")
    apto = ~c1v.DS_SITUACAO_CANDIDATURA.str.contains("INDEFERIDO|CANCELADO|RENÚNCIA|FALECIDO", na=False)
    em_t1 = c1v[apto].drop_duplicates(["SG_UE", "titulo"])[["SG_UE", "titulo", "eleito", "pct", "SG_PARTIDO"]]
    em_t1.columns = ["SG_UE", "titulo", "reeleito", "voto_pref_t1", "partido_t1"]
    pref = pref.merge(em_t1, on=["SG_UE", "titulo"], how="left")
    pref["concorreu"] = pref.voto_pref_t1.notna() | pref.reeleito.notna()
    pref["reeleito"] = pref.reeleito.astype("boolean").fillna(False).astype(bool)

    pref = pref.rename(columns={"SG_PARTIDO": "partido_t0"}).drop(columns=["SQ_CANDIDATO", "titulo"])
    pref["ciclo"] = f"{t0}-{t1}"
    print(f"{t0}->{t1}: {len(pref)} prefeitos; elegíveis {pref.elegivel.mean():.0%}; "
          f"concorreram (eleg.) {pref[pref.elegivel].concorreu.mean():.0%}; "
          f"reeleitos (eleg.) {pref[pref.elegivel].reeleito.mean():.0%}")
    return pref


def main():
    d = ciclo(2020)
    d = d.rename(columns={"SG_UE": "CD_MUNICIPIO", "NM_UE": "NM_MUNICIPIO"})
    d, falta = mb.parear_tse(d, "prefeitos")
    print("sem código IBGE:", len(falta))
    d.dropna(subset=["cod_ibge"]).astype({"cod_ibge": int}).to_csv(PROC / "tse_prefeitos_2020_2024.csv", index=False)


if __name__ == "__main__":
    main()
