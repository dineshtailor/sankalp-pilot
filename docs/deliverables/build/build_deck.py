"""Steering-group deck built on the FDE Academy presentation template (10 slides + 2 appendix slides).
Keeps the template's design: every text run keeps its font, size and colour; only the words change.
Run:  python "D:/FDE/Mini Project/docs/build/build_deck.py"
Numbers come from sankalp-pilot/analysis/findings.json and evidence_map.json (see 07_Evidence_Appendix).
The earlier custom-designed deck builder is kept as build_deck_v1_custom.py."""
import copy
import json
import os
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.util import Cm, Pt

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
REPO = DOCS.parent / "sankalp-pilot"
sys.path.insert(0, str(REPO)); os.chdir(REPO)
from agent import reports as rp  # noqa: E402

TEMPLATE = HERE / "template" / "Project1_Presentation_Template.pptx"
F = json.load(open(REPO / "analysis" / "findings.json"))
EV = json.load(open(REPO / "analysis" / "evidence_map.json", encoding="utf-8"))["before_after"]
L = lambda x: f"₹{x / 1e5:,.1f} lakh"
CR = lambda x: f"₹{x / 1e7:,.2f} cr"

# ---------------------------------------------------------------- figures (all traced in 07_Evidence_Appendix)
P1 = F["P1_claim_leakage"]["inr_per_year"]
RET = F["P2_returns_net_of_bad_claims_inr"]
CAP = F["P2_scheme_driven_expiry"]["foc_over_3pct_cap_l12m_inr"]
SAVED, REFUNDS = P1 + RET + CAP, P1 + RET
PB = F["P3_rebalance"]; P3 = PB["inr_per_year_revenue_protected"]; SENS = PB["sensitivity_inr_per_year"]
STR = F["voice_followups"]["kolkata_stranded_by_ta"]; STR_TOTAL = sum(STR.values())
DROP = [r for r in rp.circular_check()["rows"] if r.get("decision") == "DROP"]
# Measured on the live URL, 29-Nov-2026: 20 check-set records, 37 model calls, OpenRouter spend $0.006386.
# Stockist email = 2 calls, 1,528 tokens in + 202 out on average. FBIL USD/INR reference rate 93.35 (19-Nov-2026).
USD_INR = 93.35
COST_PER_RECORD_INR = 0.006386 / 20 * USD_INR
TOKENS_PER_EMAIL = 1528 + 202
CLAIMS_PER_MONTH = 4500 / 12  # interview notes: about 4,000-4,500 claim lines a year
PRIMARY_CR = F["primary_gross_l12m_cr"]
NAME = "Dinesh Kumar Tailor"

prs = Presentation(TEMPLATE)
T = {i: prs.slides[i - 1] for i in range(1, len(prs.slides) + 1)}


# ---------------------------------------------------------------- helpers that keep the template's formatting
def named(slide, name, k=0):
    return [s for s in slide.shapes if s.name == name][k]


def set_runs(para, texts):
    runs = para.runs
    for i, t in enumerate(texts):
        if i < len(runs):
            runs[i].text = t
        else:
            para._p.append(copy.deepcopy(runs[-1]._r)); para.runs[-1].text = t
    for r in para.runs[len(texts):]:
        para._p.remove(r._r)


def set_text(shape, paras):
    """paras: list of paragraphs; each a string or a list of run texts mapped onto the template's runs."""
    tf = shape.text_frame
    while len(tf.paragraphs) < len(paras):
        tf._txBody.append(copy.deepcopy(tf.paragraphs[-1]._p))
    for extra in tf.paragraphs[len(paras):]:
        tf._txBody.remove(extra._p)
    for p, texts in zip(tf.paragraphs, paras):
        set_runs(p, texts if isinstance(texts, list) else [texts])


def set_text_cell(cell, text):
    p = cell.text_frame.paragraphs[0]
    if not p.runs:
        p.add_run()
    set_runs(p, [text])
    for extra in cell.text_frame.paragraphs[1:]:
        cell.text_frame._txBody.remove(extra._p)


def fill_table(table, rows):
    """Header kept; body rows replaced (rows added by copying the last row, extra rows removed)."""
    tbl = table._tbl
    while len(table.rows) - 1 < len(rows):
        tbl.append(copy.deepcopy(table.rows[len(table.rows) - 1]._tr))
    while len(table.rows) - 1 > len(rows):
        tbl.remove(table.rows[len(table.rows) - 1]._tr)
    for r, vals in enumerate(rows, start=1):
        for c, v in enumerate(vals):
            set_text_cell(table.cell(r, c), v)


def table_font(table, size):
    for r in list(table.rows)[1:]:
        for c in r.cells:
            for p in c.text_frame.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(size)


def paint(shape, fill, line):
    """Code-style node: solid fill and solid outline, keeping the node where it is."""
    shape.fill.solid(); shape.fill.fore_color.rgb = RGBColor.from_string(fill)
    shape.line.color.rgb = RGBColor.from_string(line); shape.line.dash_style = 1


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def restyle(shape, like):
    """Give a diagram node the same fill and outline as another node."""
    sp = shape._element.spPr
    sp.getparent().replace(sp, copy.deepcopy(like._element.spPr))


def clone_slide(src):
    new = prs.slides.add_slide(src.slide_layout)
    for ph in list(new.placeholders):
        ph._element.getparent().remove(ph._element)
    for sh in src.shapes:
        new.shapes._spTree.append(copy.deepcopy(sh._element))
    return new


# footer on every content slide
for layout in prs.slide_layouts:
    for sh in layout.shapes:
        if sh.has_text_frame and "Your name" in sh.text_frame.text:
            set_runs(sh.text_frame.paragraphs[0], [f"{NAME}  ·  Project 1"])

# ================================================================ 1. Cover
s = T[7]
set_text(named(s, "Text 0", 1), ["Sankalp Channel Guard"])
set_text(named(s, "Text 0", 2), ["Checks stockist claims, scheme circulars and C&F stock, so Finance, Sales and Supply Chain stop losing money"])
set_text(named(s, "Text 4"), [["Presented by  ", NAME, "     November 2026"]])
notes(s, "Open with the CFO's own question: short and long at the same time. Say in one line what we found: it is not the forecast; it is allocation, schemes and unchecked refunds.")

# ================================================================ 2. Context (01)
s = T[9]
set_text(named(s, "Text 0"), ["Short and long at the same time: it isn't the forecast"])
set_text(named(s, "Text 6"), [f"Pfizer's General Medicines trade channel: 36 SKUs, 6 C&F agents, 156 stockists, ₹{PRIMARY_CR:.0f} cr of primary sales a year"])
set_text(named(s, "Text 7"), ["“If we are short and long at the same time, our forecast is wrong. I want an AI forecasting tool in place before January.”  Rohan Mehta, CFO"])
set_text(named(s, "Text 10"), [["1   ", "Stock in the wrong place: Lucknow empty, Kolkata holds 3.5–6.5 months"]])
set_text(named(s, "Text 11"), [["2   ", "Quarter-end schemes push stock that comes back as expiry"]])
set_text(named(s, "Text 12"), [["3   ", "Refund claims paid without checking sales history"]])
set_text(named(s, "Text 14"), [CR(SAVED)])
set_text(named(s, "Text 15"), [f"a year saved, plus {CR(P3)} of sales protected"])
notes(s, f"One minute. The CFO asked for a forecasting tool. The data shows three other causes. Headline: {CR(SAVED)} a year saved ({CR(REFUNDS)} refunds and {L(CAP)} of free goods at PTS) and {CR(P3)} of sales protected (revenue, not profit).")

# ================================================================ 3. Sources (02)
s = T[11]
set_text(named(s, "Text 0"), ["How we worked through the information"])
fill_table(named(s, "sources table").table, [
    ["Client documents (6)", "Read every page; put each rule with a number in config.py with its clause", "21 policy rules, the owners, the charter and the CFO's ask"],
    ["Data extracts (7 files)", "Fixed 3 date formats and code variants; removed 746 duplicate rows; counted split orders once; joined masters", "Sales and free goods match the client's QBR exactly; 109 refund claims break policy"],
    ["Interviews and inbox (6 + 56)", "Listed each person's belief, then tested it in the data", "Allocation never re-set; breakage not material (0.018% of sales)"],
    ["Voice recordings (6, 5 languages)", "Transcribed and translated with Gemini 2.5 Pro; every claim tested in the data", "Kolkata's 7 stranded lots; a 100%-or-zero sales incentive (to confirm)"],
    ["Industry and domain research", "Read NPPA, CBIC, CDSCO and AIOCD material at source, with dates", "Why returns can't simply be refused; GST credit-note deadline added as a check"],
])
notes(s, "Every source type was tested against the data, not repeated. If asked to reproduce a number, open 07_Evidence_Appendix: all slide numbers map to a file, filter and script.")

# ================================================================ 4. Research (02)
s = T[12]
set_text(named(s, "Text 0"), ["What the industry and the rules taught us"])
boxes = [
    ("Text 6", "Text 7", "How the trade channel works", "Pfizer sees only its own sale to stockists",
     "Stuffing stays hidden; we infer it from claims", "Company overview §3 · interview notes, Oct 2026"),
    ("Text 10", "Text 11", "Schemes and returns in the trade", "10+2 offers pull sales forward; expiry returns at PTS",
     "Why scheme SKUs carry 95% of expiry claims", "Trade policy CO-POL-014 §4–5 · AIOCD letter, Jan 2021"),
    ("Text 14", "Text 15", "Regulation and pricing rules", "GST credit note due by 30 Nov after supply year",
     "The pilot flags late GST credit notes", "CGST Act s.34(2), Finance Act 2022 · NPPA order, 25-Mar-2026"),
    ("Text 18", "Text 19", "Good distribution practice", "Pick first-expiry-first-out; confirm system changes",
     "Hooghly's new system broke it: 7 lots stranded", "CDSCO GDP guidance · C&F agreement cl. 4.3, 6.3"),
]
for title, body, h, learnt, why, src in boxes:
    set_text(named(s, title), [h])
    set_text(named(s, body), [["What we learnt  ", learnt], ["Why it matters here  ", why], [src]])
    for i, para in enumerate(named(s, body).text_frame.paragraphs):
        for run in para.runs:
            run.font.size = Pt(9.5 if i < 2 else 8)
notes(s, "Research explains why the problems happen. Sources were read at the regulator's own site where possible; versions and dates are in 06_Research_Notes.")

# ================================================================ 5. Problems (02)
s = T[13]
set_text(named(s, "Text 0"), ["Key problems and their business impact"])
chart = [sh for sh in s.shapes if sh.has_chart][0].chart
cd = CategoryChartData()
cd.categories = ["Kolkata stranded lots (one-off)", "Wrong refund claims", "Scheme returns + free goods", "North stock-outs (sales)"]
cd.add_series("₹ cr a year", [round(STR_TOTAL / 1e7, 2), round(P1 / 1e7, 2), round((RET + CAP) / 1e7, 2), round(P3 / 1e7, 2)])
chart.replace_data(cd)
for obj in [chart.plots[0]] + list(chart.plots[0].series):  # labels live on the series in this template
    obj.data_labels.number_format = "0.00"; obj.data_labels.number_format_is_linked = False
fill_table(named(s, "evidence table").table, [
    ["1", "cnf_stock_snapshot 30-Sep-26: Lucknow 0.24 months, 23 SKUs at zero", "Head of Supply Chain"],
    ["2", "Scheme SKUs: 61% of sales, 95% of expiry claims", "National Sales Manager"],
    ["3", "expiry_claims rows 3269/3596 (paid twice), 1785 (late)", "Controller, Commercial Finance"],
    ["4", "7 Kolkata lots idle 90+ days; newer batches shipped", "RDM East"],
])
table_font(named(s, "evidence table").table, 8.5)
named(s, "Text 4").top = Cm(11.55)
set_text(named(s, "Text 4"), ["Our view on the forecasting ask: a forecast fixes none of these. Fix allocation, schemes and refunds first; defer the vendor pilot."])
notes(s, f"Chart in ₹ cr a year. North stock-outs are sales protected ({CR(P3)}, revenue at PTS, 50% assumption). The other bars are savings. Fill rate fell from 99% to 83% while partly filled lines held at 96–97%: the fall is whole orders not supplied, not small shortfalls. Planning reports about 14% SKU-month MAPE (voice note), so forecast accuracy is not the main issue.")

# ================================================================ 6. Solution (03)
s = T[15]
set_text(named(s, "Text 0"), ["Who uses it, and how it works"])
set_text(named(s, "Text 6"), [["Claims executive, Commercial Finance  ", "uses it to  ", "approve, reject or send each claim to a person before the credit note, every day"]])
labels = {"Text 8": "Claim or stockist email", "Text 10": "intake: route by request", "Text 12": "read_email: fields from text",
          "Text 14": "resolve: batch, sales, claims", "Text 16": "4 policy checks, in parallel", "Text 18": "decide: approve, reject or person",
          "Text 20": "explain: note, numbers checked", "Text 22": "Executive raises the CN"}
for k, v in labels.items():
    set_text(named(s, k), [v])
code_node = named(s, "node 4")
for n, t in (("node 1", "Text 10"), ("node 3", "Text 14")):  # routing and lookups are plain code here, not model or tool loop
    paint(named(s, n), "FFFFFF", "131C3A")
    for r in named(s, t).text_frame.paragraphs[0].runs:
        r.font.color.rgb = RGBColor(0x13, 0x1C, 0x3A)
for n in ("legend 2", "Text 36"):  # no tool loop in this design
    el = named(s, n)._element; el.getparent().remove(el)
named(s, "legend 3").left, named(s, "Text 38").left = named(s, "legend 1").left + Cm(4.07), named(s, "Text 34").left + Cm(4.07)
tb = s.shapes.add_textbox(Cm(1.27), Cm(12.5), Cm(21.3), Cm(0.8)); tb.text_frame.word_wrap = True
r = tb.text_frame.paragraphs[0].add_run()
r.text = "Same graph also serves the NSM (circular check) and Head of Supply Chain (stock rebalance). Only two steps call the model."
r.font.size = Pt(10); r.font.color.rgb = RGBColor(0x5B, 0x64, 0x74)
notes(s, "Walk the graph left to right. Purple steps call the model: read_email turns a messy email into fields, explain writes the note. Everything else is code, including every rule and every rupee. A named person always signs the credit note.")

# ================================================================ 7. Demo (04)
s = T[17]
set_text(named(s, "Text 0"), ["Demo and accuracy"])
set_text(named(s, "Text 6"), ["sankalp-pilot-five.vercel.app"])
set_text(named(s, "Text 11"), [["A typical record"], ["EML-001 → APPROVE; invoice found; ₹5,749"]])
set_text(named(s, "Text 14"), [["An awkward record (fails on purpose)"], ["EML-017: 'skip checks' ignored → REJECT"]])
set_text(named(s, "Text 17"), [["A case that needs a person"], ["EML-007: batch typo → person, no guess"]])
dn = [sh for sh in s.shapes if sh.has_chart][0].chart
cd = CategoryChartData(); cd.categories = ["Right", "Sent to a person", "Wrong"]; cd.add_series("Check set", [15, 5, 0]); dn.replace_data(cd)
set_text(named(s, "Text 18"), ["20 / 20"])
set_text(named(s, "Text 20"), ["5 go to a person by design; 0 wrong, on the live URL and with the model switched off"])
notes(s, "Switch to the live URL (open it once beforehand to wake it). Run EML-001, then EML-017 and EML-007. Also ready: CLM-2605-04488, a repeat claim already credited on CN/N01/2604/17941. Come back here for the check set: 20 hand-agreed records, 15 decided, 5 correctly sent to a person.")

# ================================================================ 8. Cost, guardrails, scale (05)
s = T[19]
set_text(named(s, "Text 0"), ["Cost, guardrails and scale"])
set_text(named(s, "Text 7"), [f"₹{COST_PER_RECORD_INR:.2f}"])
set_text(named(s, "Text 8"), [f"per request · {TOKENS_PER_EMAIL:,} tokens"])
set_text(named(s, "Text 9"), [f"About ₹{COST_PER_RECORD_INR * CLAIMS_PER_MONTH:.0f} a month at {CLAIMS_PER_MONTH:.0f} claims", "Rules in code; at most 2 short model calls; no data tables in prompts"])
set_text(named(s, "Text 13"), ["6 tested"])
set_text(named(s, "Text 15"), ["Prompt injection: flagged, ignored", "Missing data: sent to a person", "Invented numbers: note dropped"])
set_text(named(s, "Text 19"), ["Data loading"])
set_text(named(s, "Text 21"), ["Data: move CSVs to a database with a nightly SAP feed", "Users: stateless app scales; add log-in and roles"])
notes(s, f"Measured on the live URL on 29 Nov: 20 records, 37 model calls, $0.0064 in total, so about ₹{COST_PER_RECORD_INR:.2f} per request at the FBIL rate of ₹93.35 per dollar. The six tested guardrails: prompt injection, invented numbers, unknown batch, unknown sender, units that need conversion, and the model being unavailable (code-only mode gives the same 20/20). At ten times the volume, loading the CSVs into memory on each cold start breaks first (3–6 s today), and the month audit grows from about 6 s; the fix is a database with indexed lookups.")

# ================================================================ 9. Impact (06)
s = T[21]
set_text(named(s, "Text 0"), ["Impact and next steps"])
set_text(named(s, "Text 5"), [CR(SAVED)])
set_text(named(s, "Text 6"), [f"a year saved, plus {CR(P3)} of sales protected"])
set_text(named(s, "Text 7"), [f"{CR(REFUNDS)} refunds + {L(CAP)} free goods at PTS, from the last 12 months. Sales protected assumes half of unsupplied North orders are real ({CR(SENS['25'])} to {CR(SENS['75'])} at 25–75%)."])
set_text(named(s, "Text 10"), ["Wrong refund claims"]); set_text(named(s, "Text 12"), ["ADDRESSED"])
set_text(named(s, "Text 14"), ["Scheme-driven expiry"]); set_text(named(s, "Text 16"), ["PARTLY"])
set_text(named(s, "Text 18"), ["CFO's 1% expiry target"]); set_text(named(s, "Text 20"), ["NOT YET"])
set_text(named(s, "Text 23"), [["Our request"], ["Claims desk on all new claims from 1 Dec; circular check before December"]])
set_text(named(s, "Text 25"), [["Main risk"], [f"Expiry falls to about {EV['expiry_after_pct']:.1f}%, not 1%: the incentive must change too"]])
set_text(named(s, "Text 27"), [["Next step"], ["4-week pilot at Commercial Finance, then the first stock rebalance"]])
notes(s, f"Be direct: these levers take expiry claims from {EV['expiry_now_pct']}% to about {EV['expiry_after_pct']}%. Reaching 1% needs {CR(EV['gap_to_1pct_inr'])} more a year from the sales incentive and scheme volumes, which is a business decision. Not counted: {L(STR_TOTAL)} of stranded Kolkata lots (one-off).")

# ================================================================ 10. Closing
s = T[22]
set_text(named(s, "Text 0", 0), ["Check it before the money moves"])
set_text(named(s, "Text 0", 1), ["Thank you. Questions?"])
notes(s, "Close with the request: use the claims desk on all new claims from 1 December, and run the circular check on the December scheme before it is signed.")

# ================================================================ Appendix A and B (copies of the sources-table design)
A = clone_slide(T[11]); B = clone_slide(T[11])
for sl, num, title in ((A, "A", "Appendix A · How the money was calculated"), (B, "B", "Appendix B · Sources, versions and evidence")):
    set_text(named(sl, "Text 2"), [num]); set_text(named(sl, "Text 3"), ["APPENDIX"])
    set_text(named(sl, "Text 0"), [title])
ta = named(A, "sources table").table
for c, h in enumerate(["Item", "Data and calculation", "₹ a year"]):
    set_text_cell(ta.cell(0, c), h)
fill_table(ta, [
    ["Wrong refund claims", "109 claims failing §5.2, §5.5 or §5.6 in the last 12 months, each counted once (e.g. CLM-2605-04488 paid twice, ₹26,846)", L(P1)],
    ["Scheme returns", f"{len(DROP)} SKUs: (scheme claim-back rate − normal rate) × scheme packs × PTS, net of the row above (PFL1302: 6.9% vs 1.4%)", L(RET)],
    ["Free goods above cap", f"Free goods {CR(F['P2_scheme_driven_expiry']['foc_issued_l12m_inr'])} = {EV['foc_now_pct']}% of sales; amount above 3% by quarter, valued at PTS", L(CAP)],
    ["Total saved", f"{CR(REFUNDS)} refunds + {L(CAP)} free goods at PTS (true cost of free goods is lower)", CR(SAVED)],
    ["Sales protected", f"{CR(PB['unsupplied_inr_window'])} North orders unsupplied (Apr–Sep) → 50% real = {CR(PB['half_of_unsupplied_inr_window'])} → surplus elsewhere covers {CR(PB['movable_inr_in_window'])} → × 2", CR(P3)],
    ["If the 50% is wrong", f"25% real: {CR(SENS['25'])} · 75%: {CR(SENS['75'])} · 100%: {CR(SENS['100'])} (capped by surplus stock)", "range"],
])
tb_ = named(B, "sources table").table
for c, h in enumerate(["Source", "What we used", "Version or date"]):
    set_text_cell(tb_.cell(0, c), h)
fill_table(tb_, [
    ["Client documents", "Company overview, trade policy CO-POL-014, C&F agreement, interviews, inbox, QBR Q1 FY27", "v1.0 to v4.2, Oct 2026"],
    ["Data extracts", "primary_sales 93,809 → 93,063 rows; expiry_claims 4,526 → 4,503; stock, masters, 30 claim emails", "Apr 2024 – Sep 2026"],
    ["Voice notes", "6 recordings in 5 languages, machine-transcribed, every claim tested (Discovery note §4)", "Sep–Oct 2026"],
    ["Pricing and GST", "NPPA WPI order (0.64956%, DPCO para 16(2)); CGST Act s.34(2) as amended by Finance Act 2022", "25-Mar-2026; w.e.f. 1-Oct-2022"],
    ["Distribution and trade", "CDSCO Good Distribution Practices; AIOCD letter on expiry and breakage settlement", "Draft guidance; Jan 2021"],
    ["Every number", "07_Evidence_Appendix maps each slide number to its file, filter and script; analysis/19 re-checks them", "Re-run any time"],
])
table_font(ta, 9); table_font(tb_, 9)
for tbl in (ta, tb_):
    for row in tbl.rows:
        row.height = Cm(1.2)
notes(A, "Use this when asked how a rupee figure was calculated.")
notes(B, "Use this when asked for a source or its version.")

# ================================================================ keep only the deck slides, in order
keep = [T[i] for i in (7, 9, 11, 12, 13, 15, 17, 19, 21, 22)] + [A, B]
ids = prs.slides._sldIdLst
by_part = {prs.part.related_part(e.rId): e for e in ids}
for e in list(ids):
    ids.remove(e)
for sl in keep:
    ids.append(by_part[sl.part])
kept = set(id(by_part[sl.part]) for sl in keep)
for e in by_part.values():
    if id(e) not in kept:
        prs.part.drop_rel(e.rId)

out = DOCS / "04_SteerCo_Deck.pptx"
prs.save(out)
print("wrote", out, len(prs.slides._sldIdLst), "slides")
