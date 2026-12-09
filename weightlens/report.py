"""Self-contained HTML report (no external assets, works offline)."""
import html


def render_html(result: dict, synthetic: bool = False) -> str:
    esc = html.escape
    c = result["concentration"]
    sev_color = {"high": "#c0392b", "medium": "#d4850a", "low": "#2e7d32"}
    rows = "".join(
        f'<tr><td style="color:{sev_color[f["severity"]]};font-weight:700">'
        f'{esc(f["severity"].upper())}</td><td>{esc(f["code"])}</td>'
        f'<td>{esc(f["message"])}</td></tr>'
        for f in result["findings"]) or \
        '<tr><td colspan="3">No findings.</td></tr>'
    pairs = "".join(
        f'<tr><td>{p["a"]}</td><td>{p["b"]}</td><td>{p["cosine"]}</td>'
        f'<td>{p["jaccard_top10"]}</td></tr>'
        for p in result["similar_pairs"]) or \
        '<tr><td colspan="4">No similar pairs above threshold.</td></tr>'
    banner = ('<p class="warn">SYNTHETIC demo data — not real chain data.</p>'
              if synthetic else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>WeightLens audit — subnet {esc(str(result.get('netuid')))}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;
padding:0 1rem;color:#1a1a1a}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #ccc;padding:.45rem .6rem;text-align:left;font-size:.92rem}}
.score{{font-size:2.6rem;font-weight:800}}.warn{{background:#fff3cd;padding:.6rem}}
.cards{{display:flex;gap:1rem;flex-wrap:wrap}}.card{{border:1px solid #ddd;
border-radius:8px;padding:.8rem 1rem;min-width:150px}}</style></head><body>
<h1>WeightLens — incentive audit</h1>{banner}
<p>Subnet (netuid): <b>{esc(str(result.get('netuid')))}</b> ·
Block: <b>{esc(str(result.get('block')))}</b> ·
Validators checked: <b>{result['validators_checked']}</b></p>
<p class="score">{result['risk_score']}/100</p>
<p><b>Verdict:</b> {esc(result['verdict'])}</p>
<div class="cards">
<div class="card">Incentive Gini<br><b>{c['incentive_gini']}</b></div>
<div class="card">Incentive HHI<br><b>{c['incentive_hhi']}</b></div>
<div class="card">Top-5 incentive share<br><b>{c['incentive_top5_share']:.1%}</b></div>
<div class="card">Earning neurons<br><b>{c['earning_neurons']}/{c['total_neurons']}</b></div>
</div>
<h2>Findings</h2>
<table><tr><th>Severity</th><th>Code</th><th>Explanation</th></tr>{rows}</table>
<h2>Similar validator pairs (cosine &ge; 0.90)</h2>
<table><tr><th>Validator A</th><th>Validator B</th><th>Cosine</th>
<th>Jaccard top-10</th></tr>{pairs}</table>
<p><i>{esc(result['note'])}</i></p>
</body></html>"""
