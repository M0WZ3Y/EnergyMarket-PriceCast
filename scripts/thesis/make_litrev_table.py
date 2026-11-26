"""Table 2-1 (tab:gap) rebuilt from LITREV.docx: its 15 headers and 13 rows, split into two
landscape longtables (cols 1-8, then study + cols 9-15). Writes tables/lit_review_comparison.tex."""
import json
import re
import sys
from pathlib import Path

import yaml

rows = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = Path("thesis/latex/Latex template 2018/tables/lit_review_comparison.tex")
# Regime threshold: configs/evaluation.yaml is its single source (tests/test_regressions_hygiene.py).
# The docx states it too; the FIX match below asserts that the two agree.
_EVAL = Path(__file__).resolve().parents[2] / "configs" / "evaluation.yaml"
THR = f'{float(yaml.safe_load(_EVAL.read_text(encoding="utf-8"))["regime"]["stress_threshold_eur_mwh"]):.4f}'

head, body = rows[0], rows[1:]
assert len(head) == 15 and len(body) == 13 and all(len(r) == 15 for r in body)

# --- study column: names, citations, years (Persian digits, as in the old table) -----------
STUDY = [
    r"\lr{Nogales et al.} \cite{nogales_forecasting_2002} (۲۰۰۲) و \lr{Conejo et al.} \cite{conejo_day-ahead_2005} (۲۰۰۵)",
    r"\lr{Ziel \& Weron} \cite{ziel_weron_2018} (۲۰۱۸)",
    r"\lr{Lago et al.} \cite{lago_forecasting_2018} (۲۰۱۸)",
    r"\lr{Ugurlu et al.} \cite{ugurlu_electricity_2018} (۲۰۱۸)",
    r"\lr{Zhang et al.} \cite{zhang_deep_2020} (۲۰۲۰)",
    r"\lr{Lago et al.} \cite{lago_forecasting_2021} (۲۰۲۱)",
    r"\lr{Poggi et al.} \cite{poggi_electricity_2023} (۲۰۲۳)",
    r"\lr{Trebbien} \cite{trebbien_explainable_2023} (۲۰۲۳)",
    r"\lr{Mubarak et al.} \cite{mubarak_day-ahead_2024} و \lr{Pourdaryaei et al.} \cite{pourdaryaei_new_2024} (۲۰۲۴)",
    r"\lr{Llorente \& Portela} \cite{llorente_transformer_2024} (۲۰۲۴)",
    r"\lr{Nitsch et al.} \cite{nitsch_applying_2024} (۲۰۲۴)",
    r"\lr{Ghelasi \& Ziel} \cite{ghelasi_day-ahead_2025} (۲۰۲۵)",
    r"\textbf{پژوهش حاضر}",
]
for r, s in zip(body, STUDY):  # sanity: the docx row is the study we think it is
    name = re.search(r"\\lr\{([A-Za-z]+)", s).group(1) if s.startswith(r"\lr") else "پژوهش حاضر"
    assert r[0].startswith(name), (name, r[0])

# --- exact per-cell replacements: math, numbers, references, artefacts ---------------------
FIX = {
    (2, 3): [("($L1$)", r"($L_1$)")],
    (2, 5): [("$L1$", "$L_1$")],
    (2, 6): [("$λ$", r"$\lambda$")],
    (2, 12): [("پرُبُعد", "پربعد")],
    (3, 12): [("مدل در EPF", r"مدل در پیش‌بینی قیمت برق")],
    # the paper prints DNN Ensemble 3.413 and LEAR Ensemble 3.955; 3.4135/3.6091 are this thesis's
    # recomputation from the shipped forecasts (lago_comparison.csv, 4-5-2), not "reported" values
    (6, 11): [("(۳/۴۱۳۵ در آلمان) و LEAR Ensemble (۳/۶۰۹۱)", r"(\fnum{3.413} در آلمان) و LEAR Ensemble")],
    (4, 2): [("(RNN, LSTM, GRU)", r"(\lr{RNN}، \lr{LSTM} و \lr{GRU})")],
    (6, 4): [("$D-1,2,3,7$", r"$d{-}1$، $d{-}2$، $d{-}3$ و $d{-}7$")],
    (6, 5): [("$L1$", "$L_1$")],
    (6, 8): [("(1_exog)", r"(\lr{exog\_1})"), ("(2_exog)", r"(\lr{exog\_2})")],
    (4, 3): [("Markov-Switching", "Markov Switching")],
    (7, 3): [("($S12$)", r"($S_{12}$)"), ("ARIMA/SARIMA", "ARIMA و SARIMA")],
    (7, 13): [("فقدان آزمون DM 2", "فقدان آزمون DM")],
    (8, 14): [("جدول د-۲", r"\cref{tab:app-shap-selection}")],
    (9, 3): [("[20]", r"\cite{mubarak_day-ahead_2024}"), ("[29]", r"\cite{pourdaryaei_new_2024}")],
    (9, 5): [("۱بعدی", "یک‌بعدی")],
    (9, 9): [("[20]", r"\cite{mubarak_day-ahead_2024}")],
    (10, 3): [("(Encoder-Decoder/Self-Attention)", r"(رمزگذار-رمزگشا و خودتوجهی)")],
    (8, 3): [("(GBT/LightGBM)", r"(\lr{GBT} و \lr{LightGBM})")],
    (11, 10): [("($R2$)", r"($R^2$)")],
    (12, 9): [("۲۰۲۱+", "۲۰۲۱ به بعد")],
    (13, 3): [("SARIMAX(1,1,1)(1,0,1)_7", r"SARIMAX $(1,1,1)$ $(1,0,1)_{7}$")],
    (13, 5): [("($wm≥0,wm=1$)", r"($w_m \ge 0$، $\sum_m w_m = 1$)"),
              (f"آستانه رژیم $τ={THR}$", r"آستانه رژیم $\tau$ برابر \fnum{" + THR + "}")],
    (13, 6): [("زیان $L1$", "زیان $L_1$")],
    (13, 8): [("(1_exog)", r"(\lr{exog\_1})"), ("(2_exog)", r"(\lr{exog\_2})")],
    (13, 11): [("(۳/۵۵۶۹)", r"(\fnum{3.5569})"), ("(۲/۶۴۸۴)", r"(\fnum{2.6484})"),
               ("بهبود ۲/۹۹٪", r"بهبود \phEffStrPct{} درصد")],
    (13, 13): [("(۳/۴۱۳۵)", r"(\fnum{3.4135})")],
}
GLOBAL = [("سالaه", "ساله"), ("درصدي", "درصدی"), ("‌ ", " "), ("–", " تا ")]


def wrap_latin(s: str) -> str:
    """\\lr{} around Latin runs outside math, \\cite, \\lr, \\fnum and \\cref groups."""
    parts = re.split(r"(\$[^$]*\$|\\(?:cite|lr|fnum|cref|phEffStrPct)\{[^}]*\}(?:\{\})?)", s)
    out = []
    for i, p in enumerate(parts):
        if i % 2:
            out.append(p)
            continue
        def rep(m):
            run = m.group(0)
            lead = len(run) - len(run.lstrip(" ("))
            core = run[lead:].rstrip(" (")
            tail = run[lead + len(core):]
            while core.endswith(")") and core.count(")") > core.count("("):
                core, tail = core[:-1], ")" + tail
            core = core.replace("&", r"\&").replace("_", r"\_")
            return run[:lead] + r"\lr{" + core + "}" + tail
        out.append(re.sub(r"[( ]*[A-Za-z][A-Za-z0-9 .,/+\-()&_’']*", rep, p))
    return "".join(out)


cells = []
for i, r in enumerate(body, start=1):
    row = [STUDY[i - 1]]
    for j in range(1, 15):
        c = r[j].strip()
        for a, b in GLOBAL:
            c = c.replace(a, b)
        for a, b in FIX.get((i, j), []):
            assert a in c, (i, j, a, c)
            c = c.replace(a, b)
        c = re.sub(r"\s*\d\s*\.\s*$", ".", c)          # chatbot footnote artefact " 1 ." -> "."
        c = re.sub(r"\[cite:[^\]]*\]", "", c)
        assert not re.search(r"\[\d+\]|\[cite|[۰-۹]/[۰-۹]|\d\.\d", c.replace(r"\fnum{", "").replace(THR, "").replace("3.413", "").replace("3.5569", "").replace("2.6484", "")), (i, j, c)
        row.append(wrap_latin(c))
    cells.append(row)

H = [h.replace("Case Study", r"\lr{Case Study}") for h in head]
H[0] = "مطالعه (نویسندگان و سال)"


PARTS = [  # portrait: text width 15.5cm; study column + 5, 5, 4 columns
    (range(1, 6), "2.45cm", r"\caption{مقایسه مطالعات شاخص با پژوهش حاضر بر پایه آنچه در منابع گزارش شده است "
     "(بخش نخست: مسئله، هدف، مدل، ورودی‌ها و قیود).}\n" + r"\label{tab:gap}\\"),
    (range(6, 11), "2.45cm", r"\caption[]{مقایسه مطالعات شاخص با پژوهش حاضر (بخش دوم: روش حل، "
     r"عدم قطعیت، منابع انرژی، بازار و معیارهای ارزیابی).}\\"),
    (range(11, 15), "3.05cm", r"\caption[]{مقایسه مطالعات شاخص با پژوهش حاضر (بخش سوم: نتایج، "
     r"نوآوری، محدودیت و تمایز با پایان‌نامه حاضر).}\\"),
]


def part(cols, w, cap) -> str:
    W = "2.2cm"
    pb = lambda width, t: r"\parbox[t]{" + width + r"}{\raggedright " + t + r"\strut}"
    spec = "l" * (len(cols) + 1)
    hdr = " & ".join([pb(W, r"\textbf{" + H[0] + "}")] + [pb(w, r"\textbf{" + H[c] + "}") for c in cols]) + r" \\"
    lines = ["\\begin{longtable}{" + spec + "}", cap, "\\toprule", hdr, "\\midrule", "\\endfirsthead",
             "\\toprule", hdr, "\\midrule", "\\endhead", "\\bottomrule", "\\endlastfoot",
             "\\midrule \\multicolumn{" + str(len(cols) + 1) + "}{l}{ادامه در صفحه بعد} \\\\", "\\endfoot"]
    for k, row in enumerate(cells):
        if k == len(cells) - 1:
            lines.append("\\midrule")
        sep = "" if k >= len(cells) - 2 else "\\addlinespace[3pt]"
        lines.append(" & ".join([pb(W, row[0])] + [pb(w, row[c]) for c in cols]) + " \\\\" + sep)
    lines.append("\\end{longtable}")
    return "\n".join(lines)


tex = ("% Generated by scripts/thesis/make_litrev_table.py from LITREV.docx (author's table, 2026-11-10).\n"
       "% Portrait (author, 2026-11-10): three longtables share one number (2-1); parts 2-3 are\n"
       "% continuations with \\caption[] (no LoT entry).\n"
       "% Decimals come from frozen sources: 3.5569/2.6484 results_canonical.csv, 3.4135 and 3.413 (paper)\n"
       f"% lago_comparison.csv, {THR} configs/evaluation.yaml, \\phEffStrPct posthoc_numbers.tex.\n"
       "\\begin{spacing}{1}\n\\footnotesize\n\\setlength{\\tabcolsep}{2pt}\n\\renewcommand{\\arraystretch}{1.08}\n"
       + "\n\\addtocounter{table}{-1}\n".join(part(*p) for p in PARTS)
       + "\n\\end{spacing}\n")
OUT.write_text(tex, encoding="utf-8")
print("wrote", OUT, len(tex))
