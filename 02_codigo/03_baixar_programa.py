"""03 – Série mensal de entradas e saídas do Auxílio Brasil / Bolsa Família (2022–2024), por município.

Pergunta que este script responde: QUANDO e ONDE as famílias saíram do programa na revisão cadastral
("pente-fino") de 2023, separando o corte da rotatividade normal e das famílias que voltaram depois.

Fonte: CGU – Portal da Transparência, arquivos mensais de pagamento (1 linha por família/parcela).
  Auxílio Brasil: jan/2022, jul/2022 a fev/2023 · Novo Bolsa Família: mar/2023 a dez/2023 e jun/2024.
Família = NIS do responsável familiar. O NIS fica só em memória; as saídas gravadas são totais.

Medidas por município (código SIAFI):
  fam_AAAAMM, valor_AAAAMM   famílias pagas e valor total pago no mês (dez/2022 e dez/2023)
  saida_def_AAAAMM           famílias de dez/2022 cujo ÚLTIMO mês no programa foi o anterior a AAAAMM e que
                             continuavam fora em dez/2023 e jun/2024 (saída definitiva, por mês de saída)
  saidas_temp_2023           famílias de dez/2022 que ficaram fora em algum mês de 2023 e voltaram até dez/2023
  churn_2022                 média mensal de saídas brutas jul→dez/2022 (rotatividade antes do pente-fino)
  entrantes_2022             famílias pagas em out/2022 e ausentes em jan/2022 (expansão pré-eleitoral)
  entradas_2023              famílias pagas em dez/2023 e ausentes em dez/2022
Série nacional: famílias, saídas e entradas brutas de cada mês (cgu_serie_mensal_nacional.csv).

Saídas: 01_dados/processados/cgu_fluxos_mun.csv e cgu_serie_mensal_nacional.csv
Uso: python3 02_codigo/03_baixar_programa.py
"""
import io
import time
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "01_dados/brutos"
PROC = RAIZ / "01_dados/processados"
PORTAL = "https://portaldatransparencia.gov.br/download-de-dados/{prog}/{mes}"
SERIE = ["202207", "202208", "202209", "202210", "202211", "202212", "202301", "202302", "202303", "202304",
         "202305", "202306", "202307", "202308", "202309", "202310", "202311", "202312"]
EXTRA = ["202201", "202406"]
MESES_2023 = SERIE[SERIE.index("202301"):]
NOMES = []  # (SIAFI, UF, nome do município), para parear com o IBGE


def programa(mes: str) -> str:
    return "auxilio-brasil" if mes <= "202302" else "novo-bolsa-familia"


def baixar(mes: str) -> Path:
    """Baixa o zip do mês pelo link oficial do Portal, se ainda não estiver em brutos/."""
    ok = [z for z in BRUTOS.glob(f"{mes}_*.zip") if zipfile.is_zipfile(z)]
    if ok:
        return ok[0]
    for tentativa in range(3):
        with urllib.request.urlopen(PORTAL.format(prog=programa(mes), mes=mes), timeout=900) as r:
            destino = BRUTOS / Path(r.geturl()).name
            print("baixando", r.geturl(), flush=True)
            with open(destino.with_suffix(".part"), "wb") as f:
                while bloco := r.read(1 << 20):
                    f.write(bloco)
        if zipfile.is_zipfile(destino.with_suffix(".part")):
            destino.with_suffix(".part").rename(destino)
            return destino
        destino.with_suffix(".part").unlink()  # o Portal às vezes devolve uma página de verificação
        time.sleep(60)
    raise SystemExit(f"{mes}: o servidor não devolveu um .zip. Baixe pelo site e ponha em 01_dados/brutos/.")


def ler_mes(mes: str) -> pd.DataFrame:
    """Uma linha por família (NIS) no mês: município SIAFI de pagamento e valor total recebido."""
    partes = []
    with zipfile.ZipFile(baixar(mes)) as zf, zf.open(zf.namelist()[0]) as f:
        texto = io.TextIOWrapper(f, "latin-1")
        cab = [c.strip('"').strip().upper() for c in texto.readline().strip().split(";")]
        col = {k: next(i for i, c in enumerate(cab) if k in c) for k in ["SIAFI", "NIS", "VALOR", "NOME MUN"]}
        col["UF"] = cab.index("UF")
        for b in pd.read_csv(texto, sep=";", header=None, dtype=str, chunksize=2_000_000,
                             usecols=list(col.values())):
            b = b.rename(columns={v: k for k, v in col.items()})
            b["NIS"] = pd.to_numeric(b.NIS, errors="coerce")
            b["SIAFI"] = pd.to_numeric(b.SIAFI, errors="coerce")  # "0643" (2022) = "643" (2023)
            b["VALOR"] = pd.to_numeric(b.VALOR.str.replace(".", "", regex=False)
                                       .str.replace(",", ".", regex=False), errors="coerce")
            b = b.dropna(subset=["NIS", "SIAFI"])
            NOMES.append(b[["SIAFI", "UF", "NOME MUN"]].drop_duplicates("SIAFI"))
            partes.append(b[["NIS", "SIAFI", "VALOR"]])
    d = pd.concat(partes).groupby("NIS", as_index=False).agg(SIAFI=("SIAFI", "first"), VALOR=("VALOR", "sum"))
    d = d.astype({"NIS": "int64", "SIAFI": "int32"}).sort_values("NIS", ignore_index=True)
    print(mes, f"{len(d):,} famílias", flush=True)
    return d


def presente(base: np.ndarray, outro: np.ndarray) -> np.ndarray:
    """Para cada NIS de base (ordenado), se ele está em outro (ordenado)."""
    i = np.searchsorted(outro, base)
    i[i == len(outro)] = 0
    return outro[i] == base


def main():
    BRUTOS.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    jan22, jun24 = ler_mes("202201"), ler_mes("202406")
    out, nac = {}, []
    anterior, dez22, ausente_em = None, None, {}
    for mes in SERIE:
        d = ler_mes(mes)
        linha = {"mes": mes, "familias": len(d)}
        if anterior is not None:
            sai = anterior[~presente(anterior.NIS.values, d.NIS.values)]
            entra = d[~presente(d.NIS.values, anterior.NIS.values)]
            linha |= {"saidas": len(sai), "entradas": len(entra)}
            if mes <= "202212":  # rotatividade antes do pente-fino (5 transições jul→dez/2022)
                out.setdefault("churn_2022", []).append(sai.groupby("SIAFI").size())
        nac.append(linha)
        if mes == "202210":
            out["entrantes_2022"] = d[~presente(d.NIS.values, jan22.NIS.values)].groupby("SIAFI").size()
        if mes == "202212":
            dez22 = d
            out["fam_202212"] = d.groupby("SIAFI").size()
            out["valor_202212"] = d.groupby("SIAFI").VALOR.sum()
        if mes in MESES_2023:
            ausente_em[mes] = ~presente(dez22.NIS.values, d.NIS.values)
        if mes == "202312":
            out["fam_202312"] = d.groupby("SIAFI").size()
            out["valor_202312"] = d.groupby("SIAFI").VALOR.sum()
            out["entradas_2023"] = d[~presente(d.NIS.values, dez22.NIS.values)].groupby("SIAFI").size()
        anterior = d

    # Destino de cada família de dez/2022 ao longo de 2023
    A = np.column_stack([ausente_em[m] for m in MESES_2023])        # n_familias x 12 (True = fora no mês)
    fora_dez23 = A[:, -1] & ~presente(dez22.NIS.values, jun24.NIS.values)
    # mês de saída definitiva = primeiro mês a partir do qual ficou fora até dez/2023
    sempre_fora_desde = np.flip(np.cumprod(np.flip(A, 1), 1), 1).astype(bool)
    mes_saida = np.where(fora_dez23, sempre_fora_desde.argmax(1), -1)
    for k, m in enumerate(MESES_2023):
        out[f"saida_def_{m}"] = dez22[mes_saida == k].groupby("SIAFI").size()
    out["saidas_temp_2023"] = dez22[A.any(1) & ~A[:, -1]].groupby("SIAFI").size()

    f = pd.DataFrame({k: (pd.concat(v, axis=1).sum(1) / len(v) if isinstance(v, list) else v)
                      for k, v in out.items()}).fillna(0)
    f.index.name = "cod_siafi"
    nomes = pd.concat(NOMES).drop_duplicates("SIAFI", keep="last").set_index("SIAFI")
    f = nomes.rename(columns={"UF": "uf", "NOME MUN": "municipio"}).join(f, how="right")
    f.index.name = "cod_siafi"
    f.reset_index().to_csv(PROC / "cgu_fluxos_mun.csv", index=False, float_format="%.2f")
    s = pd.DataFrame(nac)
    s.to_csv(PROC / "cgu_serie_mensal_nacional.csv", index=False)
    print(s.to_string(index=False))
    print("saídas definitivas por mês:", {m: int(f[f'saida_def_{m}'].sum()) for m in MESES_2023})


if __name__ == "__main__":
    main()
