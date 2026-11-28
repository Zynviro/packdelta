import html
import json
import unicodedata
from dataclasses import asdict

from .model import Report

NOTE = ("Metadata review only: runtime crashes, Mixin conflicts and full bundled-mod resolution are not checked. "
        "A finding no longer reported is not proof of a fix. Config contents are never included.")


def visible(value: object) -> str:
    text = str(value)
    return "".join(f"\\u{ord(char):04x}" if unicodedata.category(char).startswith("C") else char for char in text)


def current_findings(report: Report) -> list[dict]:
    return [finding for finding in report.findings if finding["status"] != "no-longer-reported"]


def counts(report: Report) -> dict[str, int]:
    current = current_findings(report)
    return {level: sum(item["severity"] == level for item in current) for level in ("error", "warning", "unknown", "note")}


def render_json(report: Report) -> str:
    return json.dumps({**asdict(report), "summary": counts(report), "notice": NOTE}, indent=2, ensure_ascii=True) + "\n"


def render_text(report: Report) -> str:
    summary = counts(report)
    lines = [f"PackDelta {report.packdelta_version} | {report.side} review",
             f"{len(report.mods)} mod changes | {len(report.configs)} config changes",
             "New instance: " + ", ".join(f"{count} {level}" for level, count in summary.items()), ""]
    for label, snapshot in (("Before", report.old), ("After", report.new)):
        runtime = ", ".join(f"{key}={value}" for key, value in sorted(snapshot.runtime.items())) or "not supplied"
        lines.append(f"{label} runtime: {visible(runtime)}")
    lines.extend(["", "MOD CHANGES"])
    for change in report.mods:
        lines.extend([f"[{change.kind}] {visible(change.subject)}",
                      f"  before: {visible(change.before) or '(absent)'}",
                      f"  after:  {visible(change.after) or '(absent)'}"])
        lines.extend(f"  {visible(detail)}" for detail in change.details)
    if not report.mods:
        lines.append("No observed mod changes.")
    lines.extend(["", "CONFIG CHANGES"])
    lines.extend(f"[{change.kind}] {visible(change.subject)}" for change in report.configs)
    if not report.configs:
        lines.append("No observed config changes.")
    lines.extend(["", "FINDINGS"])
    for finding in report.findings:
        lines.append(f"[{finding['severity'].upper()} / {finding['status']}] {visible(finding['subject'])}: {visible(finding['message'])}")
        if finding["evidence"]:
            lines.append(f"  {visible(finding['evidence'])}")
    if not report.findings:
        lines.append("No findings from supported checks.")
    lines.extend(["", NOTE])
    return "\n".join(lines) + "\n"


def render_html(report: Report) -> str:
    def escape(value: object) -> str:
        return html.escape(visible(value), quote=True)

    summary = counts(report)
    cards = "".join(f'<div class="metric {level}"><strong>{count}</strong><span>{level}</span></div>' for level, count in summary.items())
    rows = []
    for change in report.mods:
        details = "".join(f"<li>{escape(detail)}</li>" for detail in change.details)
        rows.append(f"<tr><td><span class='tag'>{escape(change.kind)}</span><b>{escape(change.subject)}</b></td>"
                    f"<td>{escape(change.before) or '&mdash;'}</td><td>{escape(change.after) or '&mdash;'}<ul>{details}</ul></td></tr>")
    mod_rows = "".join(rows) or "<tr><td colspan='3'>No observed mod changes.</td></tr>"
    config_rows = "".join(f"<li><span class='tag'>{escape(change.kind)}</span>{escape(change.subject)}</li>" for change in report.configs) or "<li>No observed config changes.</li>"
    findings = []
    for finding in report.findings:
        findings.append(f"<article class='finding {escape(finding['severity'])}'><div class='eyebrow'>{escape(finding['severity'])} / {escape(finding['status'])}</div>"
                        f"<h3>{escape(finding['subject'])}</h3><p>{escape(finding['message'])}</p><code>{escape(finding['evidence'])}</code></article>")
    finding_html = "".join(findings) or "<p>No findings from supported checks.</p>"
    runtime = "".join(f"<p><b>{label}</b> {escape(', '.join(f'{k}={v}' for k, v in sorted(snapshot.runtime.items())) or 'Runtime versions not supplied')}</p>" for label, snapshot in (("Before", report.old), ("After", report.new)))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>PackDelta — Fabric instance review</title>
<style>
:root {{color-scheme:dark; font-family:system-ui,sans-serif; color:#e7edf4; background:#10161e}}
* {{box-sizing:border-box}} body {{margin:0}} main {{max-width:1180px;margin:auto;padding:48px 24px 64px}}
header {{border-bottom:1px solid #354251;padding-bottom:28px}} .eyebrow {{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:#adc0d4}}
h1 {{font-size:clamp(36px,6vw,64px);letter-spacing:-.05em;margin:12px 0}} h2 {{font-size:22px;margin:36px 0 18px}}
h3 {{margin:8px 0;font-size:18px}} p {{line-height:1.6;color:#b8c7d8}} .accent {{color:#99e1b0}}
.metrics {{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:28px 0}}
.metric {{background:#19232e;border:1px solid #354251;border-top:3px solid;padding:20px;border-radius:8px}}
.metric strong {{display:block;font-size:36px;color:#fff}} .metric span {{text-transform:uppercase;font-size:12px;letter-spacing:.1em}}
.error {{border-color:#f28b82}} .warning {{border-color:#edc16e}} .unknown {{border-color:#8ab4f8}} .note {{border-color:#93a5b7}}
.table-wrap {{overflow:auto;border:1px solid #354251;border-radius:8px}} table {{border-collapse:collapse;width:100%;min-width:620px;table-layout:fixed}}
th,td {{padding:18px;text-align:left;vertical-align:top;border-bottom:1px solid #354251;overflow-wrap:anywhere;font-size:14px}}
th {{background:#19232e;color:#adc0d4;font-weight:500}} td b {{display:block;margin-top:10px}} ul {{padding-left:20px;line-height:1.65}}
.tag {{display:inline-block;background:#273645;color:#c7d7e8;padding:3px 7px;border-radius:4px;font-size:11px;margin:0 8px 4px 0}}
.finding {{padding:20px;background:#19232e;border-left:3px solid;margin:12px 0;border-radius:0 8px 8px 0;overflow-wrap:anywhere}}
.finding.error {{border-left-color:#f28b82}} .finding.warning {{border-left-color:#edc16e}} .finding.unknown {{border-left-color:#8ab4f8}}
.finding.note {{border-left-color:#93a5b7}}
code {{font-family:ui-monospace,monospace;font-size:12px;color:#c7d7e8}} footer {{margin-top:40px;padding-top:20px;border-top:1px solid #354251}}
@media(max-width:600px) {{main {{padding:24px 16px}} .metrics {{grid-template-columns:repeat(2,1fr);gap:8px}} .metric {{padding:14px}}}}
@media print {{:root {{color-scheme:light;color:#111;background:white}} p,code,.eyebrow {{color:#333}} .metric,th,.finding {{background:#f4f4f4}} .metric strong {{color:#111}}}}
</style></head><body><main>
<header><div class="eyebrow">PACKDELTA / {escape(report.packdelta_version)} / {escape(report.side)}</div>
<h1>Know what <span class="accent">changed.</span></h1><p>{len(report.mods)} mod changes · {len(report.configs)} config changes. Findings below describe the new instance.</p></header>
<section class="metrics" aria-label="Current findings">{cards}</section>
<section aria-label="Target runtime">{runtime}</section>
<h2>Mod changes</h2><div class="table-wrap"><table><thead><tr><th>Mod</th><th>Before</th><th>After / evidence</th></tr></thead><tbody>{mod_rows}</tbody></table></div>
<h2>Config changes</h2><ul>{config_rows}</ul>
<h2>Findings</h2>{finding_html}
<footer><p>{escape(NOTE)}</p><p>Generated locally. No scripts, external assets, or network requests.</p></footer>
</main></body></html>
"""
