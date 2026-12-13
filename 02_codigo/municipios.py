"""Pareamento de municípios entre as fontes (módulo auxiliar, usado pelos scripts 04 e 05).

  - TSE -> IBGE pelo código TSE, com a tabela pública betafcc/Municipios-Brasileiros-TSE
    (commit fixado em CROSSWALK_URL; cópia guardada em 01_dados/referencia/).
  - CGU (código SIAFI) -> IBGE por UF + nome normalizado (só letras, sem acento), com a lista oficial
    da API de Localidades do IBGE (cópia em 01_dados/processados/ibge_municipios.csv) e a tabela
    ALIASES de grafias divergentes.
"""
import json
import re
import unicodedata
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
REF = RAIZ / "01_dados/referencia"
CROSSWALK_URL = ("https://raw.githubusercontent.com/betafcc/Municipios-Brasileiros-TSE/"
                 "fe2694220eb7280a3df01e985641f34078989aa8/municipios_brasileiros_tse.csv")
PROC = RAIZ / "01_dados/processados"

# Grafias que diferem entre TSE/CGU e IBGE (UF, nome na fonte -> nome IBGE), normalizados.
ALIASES = {
    ("SP", "EMBU"): "EMBU DAS ARTES",
    ("SP", "MOJI MIRIM"): "MOGI MIRIM",
    ("SP", "SAO LUIS DO PARAITINGA"): "SAO LUIZ DO PARAITINGA",
    ("SP", "FLORINIA"): "FLORINEA",
    ("RN", "AUGUSTO SEVERO"): "CAMPO GRANDE",
    ("RN", "PRESIDENTE JUSCELINO"): "SERRA CAIADA",
    ("RN", "BOA SAUDE"): "JANUARIO CICCO",
    ("PB", "SANTAREM"): "JOCA CLAUDINO",
    ("PB", "SAO DOMINGOS DE POMBAL"): "SAO DOMINGOS",
    ("PB", "QUIXABA"): "QUIXABA",
    ("TO", "SAO VALERIO DA NATIVIDADE"): "SAO VALERIO",
    ("TO", "COUTO DE MAGALHAES"): "COUTO MAGALHAES",
    ("BA", "SANTA TERESINHA"): "SANTA TEREZINHA",
    ("MT", "POXOREO"): "POXOREU",
    ("PE", "BELEM DE SAO FRANCISCO"): "BELEM DO SAO FRANCISCO",
    ("PE", "IGUARACI"): "IGUARACY",
    ("PA", "ELDORADO DOS CARAJAS"): "ELDORADO DO CARAJAS",
    ("MG", "SAO THOME DAS LETRAS"): "SAO TOME DAS LETRAS",
    ("MG", "BRASOPOLIS"): "BRAZOPOLIS",
    ("MG", "DONA EUSEBIA"): "DONA EUZEBIA",
    ("MG", "PASSA VINTE"): "PASSA-VINTE",
    ("RJ", "PARATI"): "PARATY",
    ("RJ", "TRAJANO DE MORAIS"): "TRAJANO DE MORAES",
    ("AM", "BOCA DO ACRE"): "BOCA DO ACRE",
    ("RS", "SANTANA DO LIVRAMENTO"): "SANT'ANA DO LIVRAMENTO",
    ("SC", "PRESIDENTE CASTELO BRANCO"): "PRESIDENTE CASTELLO BRANCO",
    ("SC", "GRAO PARA"): "GRAO-PARA",
    ("SE", "AMPARO DE SAO FRANCISCO"): "AMPARO DO SAO FRANCISCO",
    # grafias dos arquivos de pagamento da CGU
    ("MA", "GOVERNADOR EDISON LOBAO"): "RIBEIRAOZINHO DO MARANHAO",
    ("RR", "SAO LUIZ"): "SAO LUIZ DO ANAUA",
    ("TO", "FORTALEZA DO TABOCAO"): "TABOCAO",
    ("PA", "SANTA ISABEL DO PARA"): "SANTA IZABEL DO PARA",
    ("CE", "ITAPAGE"): "ITAPAJE",
    ("RN", "ACU"): "ASSU",
    ("RN", "ARES"): "AREZ",
    ("RN", "CAMPO GRANDE (EX-AUGUSTO SEVERO)"): "CAMPO GRANDE",
    ("RN", "SERRA CAIADA (EX-PRESIDENTE JUSCELINO)"): "SERRA CAIADA",
    ("PB", "SERIDO"): "SAO VICENTE DO SERIDO",
    ("PE", "LAGOA DO ITAENGA"): "LAGOA DE ITAENGA",
    ("PE", "DISTRITO ESTADUAL DE FERNANDO DE NORONHA"): "FERNANDO DE NORONHA",
    ("BA", "MUQUEM DE SAO FRANCISCO"): "MUQUEM DO SAO FRANCISCO",
    ("SE", "GRACHO CARDOSO"): "GRACCHO CARDOSO",
    ("MG", "BARAO DE MONTE ALTO"): "BARAO DO MONTE ALTO",
    ("MT", "SANTO ANTONIO DO LEVERGER"): "SANTO ANTONIO DE LEVERGER",
}
# Municípios criados depois da tabela de correspondência (código TSE -> IBGE)
TSE_NOVOS = {73709: 5101837}  # Boa Esperança do Norte (MT), instalado em 2025


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z]", "", s)  # só letras: ignora espaços, hífens e apóstrofos


def municipios_ibge() -> pd.DataFrame:
    cache = PROC / "ibge_municipios.csv"
    if not cache.exists():
        url = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
        d = json.load(urllib.request.urlopen(url, timeout=120))
        rows = []
        for m in d:
            uf = (m.get("microrregiao") or {}).get("mesorregiao", {}).get("UF", {}).get("sigla") \
                or m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"]
            rows.append({"cod_ibge": m["id"], "uf": uf, "municipio": m["nome"]})
        pd.DataFrame(rows).to_csv(cache, index=False)
    ib = pd.read_csv(cache)
    ib["chave"] = ib.uf + "|" + ib.municipio.map(norm)
    return ib


def tse_ibge() -> dict:
    REF.mkdir(parents=True, exist_ok=True)
    arq = REF / "municipios_tse_ibge.csv"
    if not arq.exists():
        urllib.request.urlretrieve(CROSSWALK_URL, arq)
    t = pd.read_csv(arq)
    return {**dict(zip(t.codigo_tse.astype(int), t.codigo_ibge.astype(int))), **TSE_NOVOS}


TSE_IBGE = None


def parear_tse(df, fonte):
    global TSE_IBGE
    TSE_IBGE = TSE_IBGE or tse_ibge()
    df = df.assign(cod_ibge=df.CD_MUNICIPIO.astype(int).map(TSE_IBGE))
    falta = df[df.cod_ibge.isna()][["SG_UF", "NM_MUNICIPIO"]].drop_duplicates().assign(fonte=fonte)
    return df, falta


ALIASES = {(u, norm(a)): norm(b) for (u, a), b in ALIASES.items()}


def parear(df, col_uf, col_nome, ib, fonte):
    nomes = df[col_nome].map(norm)
    nomes = [ALIASES.get((u, n), n) for u, n in zip(df[col_uf], nomes)]
    df = df.assign(chave=[f"{u}|{n}" for u, n in zip(df[col_uf], nomes)])
    out = df.merge(ib[["chave", "cod_ibge"]], on="chave", how="left")
    falta = out[out.cod_ibge.isna()][[col_uf, col_nome]].drop_duplicates().assign(fonte=fonte)
    return out.drop(columns="chave"), falta
