"""Self-contained HTML contamination report."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any


def write_html(result: dict[str, Any], path: str | Path, *, title: str = "Benchmark Firewall") -> Path:
    summary = result["summary"]
    verdict = result["verdict"]
    accent = "#fb7185" if verdict == "FAIL" else "#34d399"
    cards = [
        ("Verdict", verdict),
        ("Contamination", _percent(summary["contamination_rate"])),
        ("Exact / near / fragment", f"{summary['counts']['exact']} / {summary['counts']['near']} / {summary['counts']['fragment']}"),
        ("Raw accuracy", _percent(summary["raw_accuracy"])),
        ("Clean accuracy", _percent(summary["clean_accuracy"])),
        ("Optimism gap", _signed_percent(summary["optimism_gap"])),
    ]
    card_html = "".join(f'<div class="card"><span>{escape(label)}</span><strong>{escape(value)}</strong></div>' for label, value in cards)
    group_rows = "".join(
        f"<tr><td>{escape(item['group'])}</td><td>{item['records']}</td><td>{item['contaminated']}</td>"
        f"<td>{_percent(item['contamination_rate'])}</td><td>{_percent(item['raw_accuracy'])}</td>"
        f"<td>{_percent(item['clean_accuracy'])}</td><td>{_signed_percent(item['optimism_gap'])}</td></tr>"
        for item in result["groups"]
    )
    record_rows = "".join(_record_row(item) for item in result["records"])
    calibration = result["calibration"]
    calibration_html = "No known-contamination labels were supplied."
    if calibration:
        calibration_html = (
            f"Labeled: {calibration['labeled_records']} &nbsp; Precision: {_percent(calibration['precision'])} &nbsp; "
            f"Recall: {_percent(calibration['recall'])} &nbsp; F1: {_percent(calibration['f1'])} &nbsp; "
            f"TP/FP/FN/TN: {calibration['tp']}/{calibration['fp']}/{calibration['fn']}/{calibration['tn']}"
        )
    low, high = summary["contamination_ci"]
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>
:root{{--bg:#100b1c;--panel:#1b142c;--line:#44305f;--text:#f5edff;--muted:#b6a2ce;--accent:{accent};--exact:#fb7185;--near:#fb923c;--fragment:#facc15;--clean:#34d399}}*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(circle at 85% 0,#44236e 0,transparent 42%),var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}}main{{max-width:1320px;margin:auto;padding:48px 24px 80px}}h1{{font-size:38px;margin:4px 0}}.sub{{color:var(--muted);margin:0 0 26px}}.tag{{display:inline-block;border:1px solid var(--accent);color:var(--accent);border-radius:999px;padding:3px 10px;font-weight:800}}.cards{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}.card,.panel{{background:rgba(27,20,44,.94);border:1px solid var(--line);border-radius:16px}}.card{{padding:16px}}.card span{{display:block;color:var(--muted)}}.card strong{{font-size:23px;color:var(--accent)}}.panel{{padding:20px;margin-top:18px;overflow:auto}}h2{{font-size:20px;margin:0 0 13px}}table{{width:100%;border-collapse:collapse}}th,td{{padding:10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}th{{color:#d8b4fe}}.pill{{display:inline-block;border-radius:999px;padding:3px 8px;color:#100b1c;font-size:11px;font-weight:900}}.exact{{background:var(--exact)}}.near{{background:var(--near)}}.fragment{{background:var(--fragment)}}.clean{{background:var(--clean)}}code{{color:#e9d5ff}}footer{{color:var(--muted);margin-top:22px}}@media(max-width:900px){{.cards{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><main><span class="tag">offline evaluation integrity</span><h1>{escape(title)}</h1><p class="sub">Exact, near-duplicate, and fragment overlap between training/retrieval corpora and evaluation sets.</p><section class="cards">{card_html}</section>
<section class="panel"><h2>Statistical context</h2><p>{summary['contaminated_records']} of {summary['evaluation_records']} evaluation records flagged. {_percent(result['policy']['confidence'])} Wilson interval: {_percent(low)} to {_percent(high)}.</p><p>{calibration_html}</p><p><code>Corpus {escape(result['manifest']['corpus_fingerprint'])}</code><br><code>Evaluation {escape(result['manifest']['evaluation_fingerprint'])}</code></p></section>
<section class="panel"><h2>Groups</h2><table><thead><tr><th>Group</th><th>Records</th><th>Flagged</th><th>Rate</th><th>Raw acc.</th><th>Clean acc.</th><th>Gap</th></tr></thead><tbody>{group_rows}</tbody></table></section>
<section class="panel"><h2>Evaluation records</h2><table><thead><tr><th>Class</th><th>Eval ID</th><th>Group</th><th>Passed</th><th>Corpus match</th><th>Source</th><th>Similarity</th></tr></thead><tbody>{record_rows}</tbody></table></section>
<footer>Generated locally by Benchmark Firewall. Dataset text is not embedded in this report or uploaded.</footer></main></body></html>"""
    destination = Path(path)
    destination.write_text(html, encoding="utf-8")
    return destination


def _record_row(item: dict[str, Any]) -> str:
    match = item["matches"][0] if item["matches"] else None
    score = f"{match['score']:.3f}" if match else "-"
    return (
        f'<tr><td><span class="pill {escape(item["classification"])}">{escape(item["classification"].upper())}</span></td>'
        f'<td>{escape(item["eval_id"])}</td><td>{escape(item["group"])}</td><td>{"yes" if item["passed"] else "no"}</td>'
        f'<td>{escape(match["corpus_id"]) if match else "-"}</td><td>{escape(match["corpus_source"]) if match else "-"}</td>'
        f'<td>{score}</td></tr>'
    )


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1%}"


def _signed_percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:+.1%}"
