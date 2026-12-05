"""Safe evidence-linked HTML and CSV report generation."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from html import escape
from io import StringIO


@dataclass(frozen=True, slots=True)
class EvidenceMoment:
    moment_id: str
    match_id: str
    period: int
    start_ms: int
    player_id: str
    title: str
    summary: str
    estimate_type: str
    model_version: str
    evidence_ids: tuple[str, ...]
    warnings: tuple[str, ...] = ()


def render_evidence_csv(moments: list[EvidenceMoment]) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["moment_id", "match_id", "period", "start_ms", "player_id", "title", "summary", "estimate_type", "model_version", "evidence_ids", "warnings"])
    for moment in moments:
        writer.writerow([moment.moment_id, moment.match_id, moment.period, moment.start_ms, moment.player_id, moment.title, moment.summary, moment.estimate_type, moment.model_version, "|".join(moment.evidence_ids), "|".join(moment.warnings)])
    return output.getvalue()


def render_evidence_html(
    moments: list[EvidenceMoment],
    *,
    title: str,
    provenance: str,
    report_version: str,
) -> str:
    cards = []
    for moment in moments:
        warnings = "".join(f"<li>{escape(warning)}</li>" for warning in moment.warnings)
        evidence = "".join(f"<code>{escape(reference)}</code>" for reference in moment.evidence_ids)
        cards.append(
            f"""<article><header><span>P{moment.period} · {moment.start_ms / 1000:.1f}s</span><strong>{escape(moment.title)}</strong></header>
            <p>{escape(moment.summary)}</p><dl><dt>Player</dt><dd>{escape(moment.player_id)}</dd><dt>Estimate</dt><dd>{escape(moment.estimate_type)}</dd><dt>Model</dt><dd>{escape(moment.model_version)}</dd></dl>
            <div class=\"evidence\">{evidence}</div>{f'<ul>{warnings}</ul>' if warnings else ''}</article>"""
        )
    return f"""<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width\"><title>{escape(title)}</title>
    <style>body{{font:14px system-ui;margin:0;background:#071019;color:#e9f2f5}}main{{max-width:920px;margin:auto;padding:48px 24px}}h1{{font-size:40px}}.meta{{color:#91a4af}}article{{break-inside:avoid;margin:18px 0;padding:22px;border:1px solid #294252;border-radius:10px;background:#0d1b27}}article header{{display:flex;justify-content:space-between;gap:20px}}article header span{{color:#55d8ff}}dl{{display:grid;grid-template-columns:90px 1fr;gap:6px}}dt{{color:#8296a2}}dd{{margin:0}}code{{display:inline-block;margin:3px;padding:4px 6px;background:#061018;color:#a9dff0}}li{{color:#f3b85b}}@media print{{body{{background:white;color:#111}}article{{background:white;border-color:#bbb}}}}</style></head>
    <body><main><p>OMNIPITCH · EVIDENCE REPORT</p><h1>{escape(title)}</h1><p class=\"meta\">Version {escape(report_version)} · {escape(provenance)}</p>{''.join(cards) if cards else '<p>No eligible evidence moments matched the report filters.</p>'}</main></body></html>"""
