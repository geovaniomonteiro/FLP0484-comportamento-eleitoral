#!/bin/sh
# Replicação do trabalho final de Comportamento Eleitoral (FLP0484, DCP/FFLCH/USP, 2026).
#
# Rota rápida (padrão, cerca de 1 minuto): parte das bases em 01_dados/processados/ e refaz os modelos,
#   as figuras, a tabela e o PDF.
# Rota completa (sh rodar.sh completo): baixa de novo todos os dados públicos (TSE, IBGE e CGU) e
#   reconstrói as bases. Precisa de internet e de cerca de 12 GB livres; leva algumas horas.
set -e
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt

if [ "$1" = "completo" ]; then
  python3 02_codigo/01_baixar_tse.py        # TSE: presidente 2022 e 2026, eleitorado 2022
  python3 02_codigo/02_baixar_ibge.py       # IBGE: religião e cor ou raça (Censo 2022), PIB municipal
  python3 02_codigo/03_baixar_programa.py   # CGU: pagamentos mensais 2022-2024 -> entradas e saídas (~6 GB)
  python3 02_codigo/04_baixar_prefeitos.py  # TSE: prefeitos eleitos em 2020 e reeleição em 2024
fi

python3 02_codigo/05_montar_base.py         # base analítica (base_pentefino.csv)
python3 02_codigo/06_analise.py             # modelos, figuras, tabela e números do texto
(cd 04_texto/artigo && latexmk -pdf -interaction=nonstopmode artigo.tex >/dev/null && latexmk -c >/dev/null)
echo "Pronto: 04_texto/artigo/artigo.pdf"
