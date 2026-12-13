"""06 – Modelos, figuras, tabela e números do trabalho (04_texto/artigo/artigo.tex).

Modelos (mínimos quadrados ordinários, efeitos fixos de UF, erros-padrão agrupados por UF):
  H1/H2  Lula:      Δ % Lula (votos válidos, 2º turno, 2022 -> 2026) ~ corte + ...   todos os municípios
  H3     Prefeitos: reeleito em 2024 (0 ou 100) ~ corte + ...                      prefeitos eleitos em 2020
                                                                                    que podiam concorrer
  H4     o mesmo modelo de H3, estimado separadamente para prefeitos de esquerda e para os demais
Cada um em duas especificações:
  (1) simples        = corte + ponto de partida (Lula em 2022 ou votação do prefeito em 2020)
                       + saídas normais de 2022 (entram na construção do corte) + UF
  (2) com controles  = (1) + cobertura do programa em 2022, log do PIB per capita, log da população
                       e entradas no programa em 2022 (a expansão pré-eleitoral que o pente-fino revisou)
Robustez (citada no texto): acrescentar % de pretos e pardos e % de evangélicos.

Entradas: 01_dados/processados/{base_pentefino, tse_prefeitos_2020_2024, cgu_serie_mensal_nacional}.csv
Saídas:   04_texto/artigo/figuras/fig1_serie_mensal.pdf, fig2_efeitos.pdf
          04_texto/artigo/tabelas/tab1_modelos.tex (apêndice) e 04_texto/artigo/numeros.tex
Uso: python3 02_codigo/06_analise.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PROC = RAIZ / "01_dados/processados"
ART = RAIZ / "04_texto/artigo"
FIG, TAB = ART / "figuras", ART / "tabelas"
for p in (FIG, TAB):
    p.mkdir(parents=True, exist_ok=True)
MESES_2023 = [f"2023{m:02d}" for m in range(1, 13)]

ESQ = {"PT", "PCdoB", "PV", "PSB", "PDT", "PSOL", "REDE"}  # partidos do campo do presidente
CTRL = "cob_2022 + log_pibpc_2021 + log_pop + entr22_100"
CTRL_ROB = CTRL + " + pct_negros + pct_evangelicos"
ROT = {"corte": "Famílias cortadas por 100 eleitores", "pt_2t_2022": "\\% Lula, 2º turno de 2022",
       "voto_pref_t0": "\\% do prefeito em 2020", "churn_2022_100": "Saídas normais em 2022 (por 100 hab.)",
       "cob_2022": "Famílias no programa em 2022 (por 100 hab.)", "log_pibpc_2021": "log PIB per capita",
       "log_pop": "log população", "entr22_100": "Entradas no programa em 2022 (por 100 hab.)"}

# ---------------------------------------------------------------- estilo das figuras
# Paleta Okabe-Ito (segura para daltonismo) e fonte serifada igual à do texto (Charter)
AZUL, VERM, CINZA, PRETO = "#0072B2", "#D55E00", "#7f7f7f", "#1a1a1a"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Charter", "Times New Roman", "DejaVu Serif"],
    "font.size": 8.5, "axes.labelsize": 8.5, "axes.titlesize": 8.5, "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8, "legend.fontsize": 7.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": .6, "xtick.major.width": .6, "ytick.major.width": .6, "lines.linewidth": 1.2,
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": .02, "axes.titlelocation": "left",
    "axes.formatter.use_locale": False,
})
LARG = 6.3  # largura do texto em polegadas
VIRG = FuncFormatter(lambda x, _: (f"{x:g}").replace(".", ",").replace("-", "−"))


def painel(ax, letra):
    ax.text(-0.02, 1.04, f"({letra})", transform=ax.transAxes, fontsize=9, fontweight="bold",
            ha="right", va="bottom")


def salvar(fig, nome):
    fig.savefig(FIG / f"{nome}.pdf")
    plt.close(fig)


def num(x, d=2):
    x = 0.0 if round(x, d) == 0 else x  # evita "-0,00"
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def estrelas(p):
    return "^{***}" if p < .01 else "^{**}" if p < .05 else "^{*}" if p < .1 else ""


def ajusta(formula, d):
    """MQO com erros-padrão agrupados por UF (linhas com dado faltante saem do modelo)."""
    m = smf.ols(formula, d)
    return m.fit(cov_type="cluster", cov_kwds={"groups": d.loc[m.data.row_labels, "uf"].values})


# ---------------------------------------------------------------- dados
def base():
    b = pd.read_csv(PROC / "base_pentefino.csv").dropna(subset=["cod_ibge"]).astype({"cod_ibge": int})
    b["corte"] = 100 * (b.saidas_janela - 2 * b.churn_2022) / b.aptos_2022
    return b


def base_prefeitos(b):
    """Prefeitos eleitos em 2020 que podiam concorrer em 2024, com o corte e os controles do município."""
    p = pd.read_csv(PROC / "tse_prefeitos_2020_2024.csv")
    p = p[p.elegivel]
    p["alinhado"] = np.where(p.partido_t0.isin(ESQ), "esquerda", "outros")
    p["reeleito100"] = 100 * p.reeleito.astype(int)  # probabilidade em pontos percentuais
    return p.merge(b, on="cod_ibge", how="inner").dropna(subset=["corte"])


def modelos(b):
    x = base_prefeitos(b)
    # (chave, rótulo, amostra, resultado, ponto de partida)
    casos = [("lula", "Todos os municípios", b, "d_lula", "pt_2t_2022"),
             ("todos", "Todos os prefeitos", x, "reeleito100", "voto_pref_t0"),
             ("esq", "Prefeitos de esquerda", x[x.alinhado == "esquerda"], "reeleito100", "voto_pref_t0"),
             ("out", "Demais prefeitos", x[x.alinhado == "outros"], "reeleito100", "voto_pref_t0")]
    ms = {}
    for chave, _, d, dep, partida in casos:
        d = d.dropna(subset=[dep, "corte"])
        base_f = f"{dep} ~ corte + {partida} + churn_2022_100"
        ms[(chave, "basico")] = ajusta(f"{base_f} + C(uf)", d)
        ms[(chave, "completo")] = ajusta(f"{base_f} + {CTRL} + C(uf)", d)
        ms[(chave, "robustez")] = ajusta(f"{base_f} + {CTRL_ROB} + C(uf)", d)
    return ms, [(c[0], c[1]) for c in casos], x


# ---------------------------------------------------------------- figura 1: famílias no programa e saídas
def fig1(b):
    s = pd.read_csv(PROC / "cgu_serie_mensal_nacional.csv", dtype={"mes": str})
    meses23 = MESES_2023
    dm = pd.Series({m: b[f"saida_def_{m}"].sum() for m in meses23})
    jan = [m for m in meses23 if dm[m] > 2 * dm.median()]
    rot = {"01": "jan", "02": "fev", "03": "mar", "04": "abr", "05": "mai", "06": "jun", "07": "jul",
           "08": "ago", "09": "set", "10": "out", "11": "nov", "12": "dez"}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(LARG, 2.35), gridspec_kw={"width_ratios": [1.25, 1]})
    x = np.arange(len(s))
    a1.plot(x, s.familias / 1e6, color=AZUL, marker="o", ms=2.6)
    a1.set_xticks(x[::3], [f"{rot[m[4:]]}/{m[2:4]}" for m in s.mes][::3])
    a1.set_ylabel("Famílias (milhões)")
    ie = s.mes.tolist().index("202210")
    a1.axvline(ie, color=CINZA, ls=":", lw=.9)
    a1.annotate("eleição\n(out/22)", (ie, 17.4), xytext=(4, 0), textcoords="offset points", fontsize=7,
                color=CINZA, va="bottom")
    for m in jan:
        i = s.mes.tolist().index(m)
        a1.axvspan(i - .5, i + .5, color=VERM, alpha=.13, lw=0)
    a1.set_ylim(16.8, 21.8)
    a1.grid(axis="y", lw=.3, alpha=.6)
    painel(a1, "a")
    cores = [VERM if m in jan else "#bdbdbd" for m in meses23]
    a2.bar(range(12), dm.values / 1e3, color=cores, width=.75)
    a2.set_xticks(range(12), [rot[m[4:]][0].upper() for m in meses23])
    a2.set_ylabel("Saídas definitivas (mil)")
    a2.set_xlabel("Mês de 2023")
    for i, m in enumerate(meses23):
        if m in jan:
            a2.text(i, dm[m] / 1e3 + 12, f"{dm[m] / 1e3:.0f}", ha="center", fontsize=7, color=VERM)
    a2.grid(axis="y", lw=.3, alpha=.6)
    painel(a2, "b")
    fig.tight_layout(w_pad=2.5)
    salvar(fig, "fig1_serie_mensal")
    return jan


# ---------------------------------------------------------------- figura 2: efeito do corte
def fig_efeitos(ms, casos):
    """Gráfico de coeficientes: efeito do corte e intervalo de 95%, modelo simples e com controles.

    Um grupo por amostra, com os dois modelos nomeados no próprio eixo (sem legenda). Painel (a): Lula; (b): prefeitos.
    """
    rot = dict(casos)
    mods = (("basico", "(1) Simples", "#8c8c8c"), ("completo", "(2) Com controles", PRETO))
    blocos = (("(a) Variação do voto em Lula, 2022–2026", ["lula"]),
              ("(b) Reeleição do prefeito em 2024", ["todos", "esq", "out"]))
    fig, axs = plt.subplots(2, 1, figsize=(LARG, 3.5), gridspec_kw={"height_ratios": [1.15, 3]})
    for ax, (tit, chaves) in zip(axs, blocos):
        lim, ticks, rots, y = 0, [], [], 0
        ax.text(1.03, -.2, "Efeito  [IC 95%]", transform=ax.get_yaxis_transform(), va="center", fontsize=6.6,
                color="#444444", style="italic", clip_on=False)
        for chave in chaves:
            ax.text(-.02, y - .2, rot[chave], transform=ax.get_yaxis_transform(), ha="right", va="center",
                    fontsize=7.4, fontweight="bold")
            y -= .2
            for mod, nome, cor in mods:
                y -= .5
                m = ms[(chave, mod)]
                c, e, p = m.params["corte"], m.bse["corte"], m.pvalues["corte"]
                ax.plot([c - 1.96 * e, c + 1.96 * e], [y, y], color=cor, lw=1.3, solid_capstyle="butt", zorder=2)
                ax.plot(c, y, "o", ms=4.6, color=cor, mec="white", mew=.7, zorder=3)
                txt = f"{num(c, 2)}  [{num(c - 1.96 * e, 2)}; {num(c + 1.96 * e, 2)}]".replace("-", "−")
                ax.text(1.03, y, txt, va="center", fontsize=6.8, color=cor, transform=ax.get_yaxis_transform(),
                        clip_on=False)
                ticks.append(y)
                rots.append(nome)
                lim = max(lim, abs(c) + 1.96 * e)
            y -= .45
        ax.axvline(0, color=CINZA, lw=.7, ls="--", zorder=1)
        ax.set_xlim(-lim * 1.08, lim * 1.08)
        ax.set_ylim(y + .15, .1)
        ax.set_yticks(ticks, rots)
        ax.tick_params(axis="y", length=0, labelsize=7, colors="#444444")
        ax.tick_params(axis="x", labelsize=7)
        ax.xaxis.set_major_formatter(VIRG)
        ax.grid(axis="x", lw=.3, alpha=.6)
        ax.spines["left"].set_visible(False)
        ax.set_title(tit, fontsize=7.8, loc="left", x=-.3)
        ax.set_xlabel("pontos percentuais", fontsize=6.8, color="#444444")
    fig.tight_layout(rect=(0, 0, .79, 1), h_pad=.6)
    salvar(fig, "fig2_efeitos")


# ---------------------------------------------------------------- tabela 1 (apêndice) e números
def tabela(ms, casos):
    """Modelos (1) simples e (2) com controles, com todos os coeficientes (apêndice)."""
    ordem = [(k, mod) for k, _ in casos for mod in ("basico", "completo")]
    mm = [ms[o] for o in ordem]
    linhas = []
    for v, r in ROT.items():
        c = " & ".join(f"${num(m.params[v], 2)}{estrelas(m.pvalues[v])}$" if v in m.params else "" for m in mm)
        e = " & ".join(f"({num(m.bse[v], 2)})" if v in m.params else "" for m in mm)
        linhas += [f"{r} & {c}\\\\", f" & {e}\\\\[1pt]"]
    rod = ["\\midrule", "Efeitos fixos de UF & " + " & ".join(["Sim"] * len(mm)) + "\\\\",
           "Observações & " + " & ".join(num(m.nobs, 0) for m in mm) + "\\\\",
           "R$^2$ & " + " & ".join(num(m.rsquared, 2) for m in mm) + "\\\\"]
    cab = (" & \\multicolumn{2}{c}{Voto em Lula} & \\multicolumn{6}{c}{Reeleição do prefeito}\\\\\n"
           "\\cmidrule(lr){2-3}\\cmidrule(lr){4-9}\n"
           " & \\multicolumn{2}{c}{Todos} & \\multicolumn{2}{c}{Todos} & \\multicolumn{2}{c}{Esquerda}"
           " & \\multicolumn{2}{c}{Demais}\\\\\n"
           "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\\cmidrule(lr){6-7}\\cmidrule(lr){8-9}\n & "
           + " & ".join(["(1)", "(2)"] * 4) + "\\\\")
    (TAB / "tab1_modelos.tex").write_text(
        "\\begin{tabular}{@{}l*{8}{c}@{}}\n\\toprule\n" + cab + "\n\\midrule\n" + "\n".join(linhas)
        + "\n" + "\n".join(rod) + "\n\\bottomrule\n\\end{tabular}\n", encoding="utf-8")


def numeros(b, ms, x):
    """Números citados no texto, gravados como macros LaTeX (\\C...) em numeros.tex."""
    d = b.dropna(subset=["d_lula", "corte"])
    v = {"CorteMediana": num(d.corte.median(), 2),
         "CortePDez": num(d.corte.quantile(.1), 2), "CortePNov": num(d.corte.quantile(.9), 2),
         "DLulaMedia": num(d.d_lula.mean(), 1), "PrefEleg": num(len(x), 0),
         "PrefEsq": num((x.alinhado == "esquerda").sum(), 0), "PrefOut": num((x.alinhado == "outros").sum(), 0),
         "ReelPct": num(x.reeleito100.mean(), 0)}
    for chave, k in {"lula": "Lula", "todos": "Reel", "esq": "ReelEsq", "out": "ReelOut"}.items():
        for mod, suf in (("completo", ""), ("basico", "Bas")):
            m = ms[(chave, mod)]
            c, e = m.params["corte"], m.bse["corte"]
            v[f"Coef{k}{suf}"], v[f"P{k}{suf}"] = num(c, 2), num(m.pvalues["corte"], 2)
            v[f"ICInf{k}{suf}"], v[f"ICSup{k}{suf}"] = num(c - 1.96 * e, 2), num(c + 1.96 * e, 2)
    # o que significa o coeficiente: do município mediano ao do décimo mais atingido (+0,47 família por 100)
    salto = d.corte.quantile(.9) - d.corte.median()
    v["Salto"] = num(salto, 2)
    v["SaltoReelEsq"] = num(abs(ms[("esq", "completo")].params["corte"] * salto), 0)
    for chave, k in {"lula": "Lula", "esq": "ReelEsq"}.items():
        m = ms[(chave, "robustez")]
        v[f"CoefRob{k}"], v[f"PRob{k}"] = num(m.params["corte"], 2), num(m.pvalues["corte"], 2)
    linhas = ["% Gerado por 02_codigo/06_analise.py — não editar à mão"]
    linhas += [f"\\newcommand{{\\C{k}}}{{{s}}}" for k, s in v.items()]
    (ART / "numeros.tex").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return v


def main():
    b = base()
    jan = fig1(b)
    ms, casos, x = modelos(b)
    fig_efeitos(ms, casos)
    tabela(ms, casos)
    v = numeros(b, ms, x)
    print("meses do pente-fino:", jan)
    print(pd.Series(v).to_string())


if __name__ == "__main__":
    main()
