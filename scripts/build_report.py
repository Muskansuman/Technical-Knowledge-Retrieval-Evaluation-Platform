"""Build a self-contained HTML evaluation report from the latest artifacts.

Inputs:  artifacts/evaluation/latest.json, artifacts/reports/analysis.json,
         artifacts/reports/lifecycle_demo.json (optional)
Output:  artifacts/reports/evaluation_report.html
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = html.escape
CONFIGS = ["semantic", "keyword", "hybrid", "hybrid+rewrite", "hybrid+rerank", "hybrid+rewrite+rerank"]

CSS = """
:root{--surface:#ffffff;--text:#191919;--text2:#666666;--grid:#e6e6e6;--s1:#257de0;--s2:#f47230;--card:#f7f7f7}
@media (prefers-color-scheme:dark){:root{--surface:#191919;--text:#efefef;--text2:#9c9c9c;--grid:#333;
--s1:#338ced;--s2:#e76624;--card:#222}}
body{background:var(--surface);color:var(--text);font:14px/1.5 system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.6rem;margin-bottom:.2rem} h2{font-size:1.15rem;margin-top:2.2rem}
.sub{color:var(--text2)} table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;margin:.6rem 0}
th,td{padding:.35rem .5rem;border-bottom:1px solid var(--grid);text-align:right} th:first-child,td:first-child{text-align:left}
th{color:var(--text2);font-weight:600} .tiles{display:flex;gap:1rem;flex-wrap:wrap}
.tile{background:var(--card);border-radius:8px;padding:.8rem 1rem;flex:1 1 200px}
.tile b{display:block;font-size:1.5rem} .tile span{color:var(--text2);font-size:.85rem}
.legend{display:flex;gap:1rem;color:var(--text2);font-size:.85rem} .sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px}
svg text{fill:var(--text);font-size:12px} svg .muted{fill:var(--text2)} .note{color:var(--text2);font-size:.85rem}
svg .hit:hover+.mark,svg .mark:hover{opacity:.75}
"""


def bar_chart(R) -> str:
    """Grouped horizontal bars: test nDCG@5 per configuration, structure vs fixed."""
    w, left, row, bh, gap = 900, 170, 46, 16, 2
    x0, x1 = left, w - 60
    lo, hi = 0.6, 1.0
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    h = row * len(CONFIGS) + 40
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Test nDCG@5 by configuration and chunker">']
    for t in (0.6, 0.7, 0.8, 0.9, 1.0):
        parts.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="8" y2="{h - 28}" stroke="var(--grid)"/>'
                     f'<text class="muted" x="{sx(t)}" y="{h - 12}" text-anchor="middle">{t:.1f}</text>')
    for i, name in enumerate(CONFIGS):
        y = 14 + i * row
        parts.append(f'<text x="{left - 10}" y="{y + bh + 2}" text-anchor="end">{E(name)}</text>')
        for j, (ch, color) in enumerate((("structure", "var(--s1)"), ("fixed", "var(--s2)"))):
            v = R[ch]["configs"][name]["by_split"]["test"]["ndcg@5"]
            yy = y + j * (bh + gap)
            tip = f"{ch} chunking · {name}: nDCG@5 = {v:.3f} (test, n=77)"
            parts.append(f'<g><title>{E(tip)}</title><rect class="mark" x="{x0}" y="{yy}" width="{sx(v) - x0:.1f}" '
                         f'height="{bh}" rx="3" fill="{color}"/>'
                         f'<text x="{sx(v) + 6:.1f}" y="{yy + bh - 3}">{v:.3f}</text></g>')
    parts.append("</svg>")
    return "".join(parts)


def ci_chart(A) -> str:
    """Paired difference in test nDCG@5 vs plain hybrid (structure chunks), with 95% bootstrap CI."""
    rows = [(n, A["vs_hybrid"]["structure"][n]["ndcg@5"]) for n in CONFIGS if n != "hybrid"]
    rows.append(("structure vs fixed (hybrid)", A["structure_vs_fixed"]["hybrid"]["ndcg@5"]))
    w, left, row = 900, 230, 34
    lo, hi = -0.06, 0.26
    x0, x1 = left, w - 30
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    h = row * len(rows) + 44
    p = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Paired nDCG@5 differences with 95% CI">']
    for t in (-0.05, 0, 0.05, 0.1, 0.15, 0.2, 0.25):
        p.append(f'<line x1="{sx(t)}" x2="{sx(t)}" y1="6" y2="{h - 30}" stroke="var(--grid)" '
                 f'stroke-width="{2 if t == 0 else 1}"/><text class="muted" x="{sx(t)}" y="{h - 14}" '
                 f'text-anchor="middle">{t:+.2f}</text>')
    for i, (name, m) in enumerate(rows):
        y = 20 + i * row
        a, b = m["ci95"]
        tip = (f"{name}: mean Δ {m['mean_delta']:+.4f}, 95% CI [{a:+.4f}, {b:+.4f}], "
               f"wins/losses/ties {m['wins']}/{m['losses']}/{m['ties']}")
        p.append(f'<text x="{left - 10}" y="{y + 4}" text-anchor="end">{E(name)}</text>'
                 f'<g><title>{E(tip)}</title><rect x="{sx(a)}" y="{y - 10}" width="{max(sx(b) - sx(a), 1)}" height="20" fill="transparent"/>'
                 f'<line x1="{sx(a):.1f}" x2="{sx(b):.1f}" y1="{y}" y2="{y}" stroke="var(--s1)" stroke-width="2"/>'
                 f'<circle cx="{sx(m["mean_delta"]):.1f}" cy="{y}" r="5" fill="var(--s1)" stroke="var(--surface)" stroke-width="2"/>'
                 f'<text x="{sx(b) + 8:.1f}" y="{y + 4}" class="muted">{m["mean_delta"]:+.3f}'
                 f'{" (significant)" if m["significant"] else ""}</text></g>')
    p.append("</svg>")
    return "".join(p)


def main() -> None:
    run = json.loads((ROOT / "artifacts/evaluation/latest.json").read_text())
    A = json.loads((ROOT / "artifacts/reports/analysis.json").read_text())
    lc_path = ROOT / "artifacts/reports/lifecycle_demo.json"
    lifecycle = json.loads(lc_path.read_text()) if lc_path.exists() else []
    R = run["results"]
    d = R["structure"]["configs"]["hybrid"]
    t = d["by_split"]["test"]
    keys = ["precision@5", "recall@5", "recall@10", "mrr@10", "ndcg@5", "ndcg@10"]
    out = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Retrieval evaluation report</title>"
           f"<style>{CSS}</style></head><body>",
           "<h1>Retrieval evaluation report</h1>",
           f"<p class='sub'>Dataset {E(run['dataset_version'])} · {run['n_queries']['test']} held-out test queries "
           f"({run['n_queries']['dev']} dev) · run {E(run['run_at'])} · embedding backend: "
           f"{E(run['retrieval_config']['embedding']['backend'])} (offline LSA) · reranker: feature-based</p>",
           "<div class='tiles'>"]
    for label, val in [("nDCG@5 (default: hybrid, structure chunks)", f"{t['ndcg@5']:.3f}"),
                       ("Recall@5", f"{t['recall@5']:.3f}"), ("MRR@10", f"{t['mrr@10']:.3f}"),
                       ("p50 / p95 latency", f"{d['latency_ms']['p50']:.1f} / {d['latency_ms']['p95']:.1f} ms")]:
        out.append(f"<div class='tile'><b>{val}</b><span>{E(label)}</span></div>")
    out.append("</div>")
    out.append("<h2>Test nDCG@5 by retrieval configuration and chunking strategy (axis starts at 0.6)</h2>"
               "<div class='legend'><span><i class='sw' style='background:var(--s1)'></i>structure-aware chunks</span>"
               "<span><i class='sw' style='background:var(--s2)'></i>fixed 120-word windows</span></div>")
    out.append(bar_chart(R))
    out.append("<p class='note'>Synthetic 26-document corpus and author-written queries; absolute values are "
               "optimistic. Compare configurations, not absolute scores.</p>")
    out.append("<h2>Paired difference in test nDCG@5 vs plain hybrid (95% bootstrap CI)</h2>")
    out.append(ci_chart(A))
    out.append("<p class='note'>Only the chunking comparison excludes zero. Differences between retrieval "
               "methods on structure chunks are within noise for 77 queries.</p>")
    for ch in ("structure", "fixed"):
        out.append(f"<h2>All metrics, test split - {ch} chunking</h2><table><tr><th>Configuration</th>"
                   + "".join(f"<th>{k}</th>" for k in keys) + "<th>p50 ms</th><th>p95 ms</th></tr>")
        for name in CONFIGS:
            res = R[ch]["configs"][name]
            m = res["by_split"]["test"]
            out.append(f"<tr><td>{E(name)}</td>" + "".join(f"<td>{m[k]:.3f}</td>" for k in keys)
                       + f"<td>{res['latency_ms']['p50']:.2f}</td><td>{res['latency_ms']['p95']:.2f}</td></tr>")
        out.append("</table>")
    out.append("<h2>Dev vs test nDCG@5 (overfitting check, structure chunks)</h2><table><tr><th>Configuration</th>"
               "<th>dev</th><th>test</th><th>test − dev</th></tr>")
    for name, g in A["dev_test_gap"]["structure"].items():
        out.append(f"<tr><td>{E(name)}</td><td>{g['dev_ndcg@5']:.3f}</td><td>{g['test_ndcg@5']:.3f}</td>"
                   f"<td>{g['test_ndcg@5'] - g['dev_ndcg@5']:+.3f}</td></tr>")
    out.append("</table>")
    out.append("<h2>Slices (test, default configuration)</h2><table><tr><th>Slice</th><th>n</th><th>Recall@5</th>"
               "<th>MRR@10</th><th>nDCG@5</th></tr>")
    for f in ("query_form", "difficulty", "category", "has_acronym", "doc_family"):
        for g, m in d["slices"][f].items():
            out.append(f"<tr><td>{E(f)} = {E(g)}</td><td>{m['n']}</td><td>{m['recall@5']:.3f}</td>"
                       f"<td>{m['mrr@10']:.3f}</td><td>{m['ndcg@5']:.3f}</td></tr>")
    out.append("</table>")
    out.append("<h2>Per-stage latency, p50 (ms)</h2><table><tr><th>Configuration</th>"
               + "".join(f"<th>{s}</th>" for s in ("embedding", "vector_search", "keyword_search", "fusion",
                                                    "visibility_filter", "rerank")) + "</tr>")
    for name in CONFIGS:
        st = R["structure"]["configs"][name]["latency_ms"]["stages_p50"]
        out.append(f"<tr><td>{E(name)}</td>" + "".join(
            f"<td>{st[s]:.2f}</td>" if s in st else "<td>–</td>"
            for s in ("embedding", "vector_search", "keyword_search", "fusion", "visibility_filter", "rerank")) + "</tr>")
    out.append("</table>")
    out.append(f"<h2>Test queries not fully solved by the default ({len(A['unsolved_queries'])})</h2>"
               "<table><tr><th>Query</th><th>Difficulty</th><th>MRR@10</th><th>Recall@5</th><th>Ranked first</th></tr>")
    for q in A["unsolved_queries"]:
        out.append(f"<tr><td>{E(q['query'])}</td><td>{q['difficulty']}</td><td>{q['mrr@10']:.2f}</td>"
                   f"<td>{q['recall@5']:.2f}</td><td>{E(q['top3'][0])}</td></tr>")
    out.append("</table>")
    if lifecycle:
        out.append("<h2>Index lifecycle demo</h2><table><tr><th>Step</th><th>Outcome</th><th>Served keepalive</th>"
                   "<th>Generation</th><th>Active chunks</th><th>Healthy</th></tr>")
        for s in lifecycle:
            served = s.get("served") or {}
            oc = s.get("outcome") or s.get("deletion", {}).get("outcome") or ""
            if isinstance(oc, dict):
                oc = ", ".join(oc.values())
            out.append(f"<tr><td>{E(s['step'])}</td><td>{E(str(oc))}</td>"
                       f"<td>{served.get('keepalive_seconds', '')}</td><td>{served.get('generation', '')}</td>"
                       f"<td>{s['index']['active_chunks']}</td><td>{s['index']['healthy']}</td></tr>")
        out.append("</table>")
    env = run["environment"]
    out.append(f"<p class='note'>Environment: Python {E(env['python'])}, {E(env['platform'])}. Latency is in-process "
               "(no HTTP), best of 3 runs per query, 2 vCPU cloud container.</p></body></html>")
    dest = ROOT / "artifacts/reports/evaluation_report.html"
    dest.write_text("\n".join(out))
    print("wrote", dest.relative_to(ROOT))


if __name__ == "__main__":
    main()
