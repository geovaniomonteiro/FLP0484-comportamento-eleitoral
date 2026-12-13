# FLP0484 Comportamento Eleitoral: trabalho final

**Quem paga pelo corte? O pente-fino do Bolsa Família de 2023, o voto em Lula e a reeleição dos prefeitos**

Geovanio Alves Monteiro, Universidade de São Paulo. Trabalho final da disciplina **Comportamento Eleitoral** (FLP0484, Departamento de Ciência Política, FFLCH/USP), ministrada pelo Prof. Sergio Simoni Junior, 2º semestre de 2026.

Este repositório é o pacote de replicação do trabalho entregue (`04_texto/artigo/artigo.pdf`). Ele contém os dados, o código e o texto, e refaz todas as figuras, a tabela e os números citados. A organização segue o [modelo de README dos Social Science Data Editors](https://social-science-data-editors.github.io/template_README/).

## Visão geral

O trabalho pergunta se os municípios mais atingidos pelo pente-fino do Bolsa Família, em 2023, puniram algum dos dois responsáveis possíveis pelo corte. Um é o presidente, medido pela variação do voto em Lula entre 2022 e 2026. O outro é o prefeito, medido pela reeleição em 2024.

O corte é o número de famílias que saíram do programa nos meses do pente-fino (março e julho de 2023) e não voltaram, a cada 100 eleitores, descontado o ritmo normal de saídas de 2022. Ele é calculado a partir dos arquivos mensais de pagamento da CGU. Os modelos são de mínimos quadrados ordinários com efeitos fixos de estado e erros-padrão agrupados por estado, em duas versões: (1) simples e (2) com controles.

Para replicar, rode `sh rodar.sh`. Leva cerca de 1 minuto.

## Estrutura

```
01_dados/
  processados/   bases usadas no trabalho (uma linha por município)
  referencia/    correspondência entre os códigos de município do TSE e do IBGE
  brutos/        arquivos originais baixados pela rota completa (não versionados)
02_codigo/       scripts 01 a 06, na ordem em que rodam, e o módulo auxiliar municipios.py
04_texto/artigo/ texto (artigo.tex), referências e PDF entregue
rodar.sh         roda tudo e compila o PDF
```

## Disponibilidade dos dados

Todos os dados são públicos e podem ser usados livremente com crédito às fontes. As bases processadas estão em `01_dados/processados/` e bastam para replicar. A rota completa baixa de novo os dados brutos (vários GB) para `01_dados/brutos/`.

| Fonte | Dados | Onde obter | Script |
|---|---|---|---|
| Tribunal Superior Eleitoral (TSE) | Votação para presidente no 2º turno (2022 e 2026) e eleitorado apto (2022); candidaturas e votação para prefeito (2016, 2020 e 2024) | [Portal de Dados Abertos do TSE](https://dadosabertos.tse.jus.br) | 01, 04 |
| Instituto Brasileiro de Geografia e Estatística (IBGE) | Censo 2022: religião (SIDRA 9537) e cor ou raça (SIDRA 9606); PIB dos municípios (SIDRA 5938) | [SIDRA](https://sidra.ibge.gov.br) | 02 |
| Controladoria-Geral da União (CGU) | Pagamentos mensais do Auxílio Brasil e do Bolsa Família, jan./2022 a jun./2024 | [Portal da Transparência](https://portaldatransparencia.gov.br/download-de-dados) | 03 |

**Dados pessoais.** Os arquivos da CGU identificam cada beneficiário pelo Número de Identificação Social (NIS). O script `03` usa o NIS apenas em memória, para acompanhar cada família de um mês para o outro, e grava somente totais por município. Nenhum dado individual é salvo ou distribuído.

## Bases de dados

Os municípios são identificados pelo código IBGE de 7 dígitos (`cod_ibge`).

| Arquivo (`01_dados/`) | Descrição | Gerado por |
|---|---|---|
| `processados/base_pentefino.csv` | Base analítica: voto em Lula, corte, controles (5.571 municípios) | 05 |
| `processados/tse_presidente_mun_2022.csv`, `_2026.csv` | Votos para presidente por município, turno e candidato | 01 |
| `processados/tse_comparecimento_mun_2022.csv` | Eleitores aptos e comparecimento em 2022 | 01 |
| `processados/ibge_religiao_mun_2022.csv` | População de 10 anos ou mais e % de evangélicos | 02 |
| `processados/ibge_cor_raca_mun_2022.csv` | % de pretos e pardos | 02 |
| `processados/ibge_pib_mun.csv` | PIB municipal, 2021 e 2023 | 02 |
| `processados/cgu_fluxos_mun.csv` | Famílias no programa, entradas e saídas definitivas por mês (2022–2023), por município | 03 |
| `processados/cgu_serie_mensal_nacional.csv` | Série nacional de famílias pagas e saídas (Figura 1) | 03 |
| `processados/tse_prefeitos_2020_2024.csv` | Prefeitos eleitos em 2020: partido, votação, se podiam concorrer e se foram reeleitos em 2024 | 04 |
| `processados/ibge_municipios.csv` | Lista de municípios do IBGE (API de Localidades) | `municipios.py` |
| `referencia/municipios_tse_ibge.csv` | Correspondência entre os códigos do TSE e do IBGE | `municipios.py` |

## Requisitos computacionais

- **Python 3.13**, com os pacotes de `requirements.txt` (pandas, numpy, statsmodels, matplotlib). O `rodar.sh` instala-os.
- **LaTeX**: TeX Live 2024 ou posterior, com `latexmk`, `biber`, a classe `abntex2` e `biblatex-apa`.
- **Hardware**: qualquer computador pessoal. A rota rápida leva cerca de 1 minuto. A rota completa precisa de internet e de cerca de 12 GB livres, e leva algumas horas, quase todas no download dos pagamentos da CGU.
- Testado em macOS 26 (Apple Silicon), dezembro de 2026.

## Programas

| Script | O que faz |
|---|---|
| `02_codigo/01_baixar_tse.py` | Baixa a votação para presidente (2022 e 2026) e o eleitorado apto (2022) |
| `02_codigo/02_baixar_ibge.py` | Baixa religião, cor ou raça (Censo 2022) e PIB municipal |
| `02_codigo/03_baixar_programa.py` | Lê os pagamentos mensais da CGU e calcula entradas e saídas por município |
| `02_codigo/04_baixar_prefeitos.py` | Monta a situação dos prefeitos eleitos em 2020 na eleição de 2024 |
| `02_codigo/05_montar_base.py` | Junta as fontes e monta a base analítica |
| `02_codigo/06_analise.py` | Modelos, Figuras 1 e 2, Tabela 1 (apêndice) e números citados no texto |
| `02_codigo/municipios.py` | Módulo auxiliar: pareia os municípios entre TSE, CGU e IBGE |
| `rodar.sh` | Roda tudo na ordem certa e compila o PDF |

Os números citados no texto não são digitados à mão. O script 06 grava-os como macros LaTeX em `04_texto/artigo/numeros.tex`, que o texto lê ao compilar.

## Instruções para replicar

```sh
sh rodar.sh            # rota rápida: parte das bases processadas
sh rodar.sh completo   # rota completa: baixa tudo de novo
```

O PDF fica em `04_texto/artigo/artigo.pdf`. A rota completa usa os arquivos que as fontes oferecem no momento do download. Revisões posteriores do TSE ou da CGU podem mudar alguns números na segunda casa decimal.

## Figuras, tabela e números

| Elemento | Arquivo gerado pelo script 06 |
|---|---|
| Figura 1: famílias no programa e saídas definitivas | `04_texto/artigo/figuras/fig1_serie_mensal.pdf` |
| Figura 2: efeito do corte sobre o voto em Lula e a reeleição dos prefeitos | `04_texto/artigo/figuras/fig2_efeitos.pdf` |
| Tabela 1 (apêndice): modelos completos | `04_texto/artigo/tabelas/tab1_modelos.tex` |
| Números citados no texto | `04_texto/artigo/numeros.tex` |

## Uso de inteligência artificial

Conforme orientação do programa da disciplina, o código de coleta e análise dos dados e as figuras foram escritos com o auxílio do assistente Claude (Anthropic). A pergunta, as escolhas de desenho e a interpretação são do autor.

## Licença

O código está sob a licença MIT (ver `LICENSE`). Os dados derivados em `01_dados/` são redistribuídos sob CC BY 4.0, com crédito ao TSE, ao IBGE e à CGU.

## Referências das fontes de dados

- Controladoria-Geral da União. (2026). *Portal da Transparência: pagamentos do Auxílio Brasil e do Novo Bolsa Família* (arquivos mensais, jan./2022 a jun./2024). https://portaldatransparencia.gov.br/download-de-dados
- Instituto Brasileiro de Geografia e Estatística. (2026). *Censo Demográfico 2022 (tabelas SIDRA 9537 e 9606) e Produto Interno Bruto dos Municípios (tabela 5938)*. https://sidra.ibge.gov.br
- Tribunal Superior Eleitoral. (2026). *Portal de Dados Abertos: resultados das eleições presidenciais de 2022 e 2026 e candidaturas e resultados das eleições municipais (2016–2024)*. https://dadosabertos.tse.jus.br
