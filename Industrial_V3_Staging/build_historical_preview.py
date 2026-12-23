import csv,html,json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
rows=list(csv.DictReader((p/'reference/Native_Operational_Trace.csv').open()))
s=json.loads((p/'reference/reference_summary.json').read_text())
def chart(seq,keys,colors,label,scale):
    w,h=640,160
    t0=float(seq[0]['wall_seconds']);t1=float(seq[-1]['wall_seconds']);den=max(.001,t1-t0)
    parts=[f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">']
    for frac in (0,.25,.5,.75,1):
        y=15+(h-38)*(1-frac);parts.append(f'<line x1="35" x2="{w-10}" y1="{y}" y2="{y}" stroke="#d1e1dc"/><text x="3" y="{y+4}" font-size="10">{scale*frac:g}</text>')
    for key,color in zip(keys,colors):
        points=' '.join(f'{35+(w-47)*(float(r["wall_seconds"])-t0)/den:.1f},{15+(h-38)*(1-float(r[key])/scale):.1f}' for r in seq)
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.3"/>')
    parts.append(f'<text x="35" y="{h-4}" font-size="10">0 s</text><text x="{w-60}" y="{h-4}" font-size="10">{t1-t0:.2f} s</text></svg>')
    return ''.join(parts)
cards=[]
for item in s['runs']:
    i=item['recipe'];seq=[r for r in rows if int(r['recipe'])==i]
    cards.append(f'<article><header><h2>Recipe {i} · {20*i} L</h2><span>Observed COMPLETE</span></header><section class="stats"><div><b>{item["last_observed_total_units"]}</b>Units</div><div><b>{item["last_model_energy_kWh"]:.4f}</b>Model kWh</div><div><b>{item["last_model_mass_error_L"]:.3f}</b>Mass error L</div><div><b>{item["samples"]}</b>Samples</div></section><h3>Reactor and holding volume <small>Teal / blue · litres</small></h3>'+chart(seq,['reactor_L','holding_L'],['#00876e','#4169a4'],'Reactor and holding volumes',20*i)+'<h3>Temperature <small>°C</small></h3>'+chart(seq,['temp_C'],['#c27b29'],'Temperature',40)+'<h3>Filled units</h3>'+chart(seq,['filled_units'],['#00876e'],'Filled units',40*i)+f'<p>Observed wall interval {item["observed_wall_interval_sec"]:.3f} s during accelerated native simulation; not plant throughput.</p></article>')
out='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SEIYTRON | Historical native PLC evidence</title><style>body{margin:0;background:#f2f6f4;color:#183b38;font:14px system-ui}main{max-width:1100px;margin:auto;padding:30px}h1{font-size:34px;margin:.4em 0}h2{margin:0}h3{font-size:14px;margin:0}small{font-weight:400;color:#59716c}article{background:#fff;border:1px solid #c9ded5;border-radius:12px;margin:18px 0;padding:20px}header{display:flex;justify-content:space-between;gap:.75em;flex-wrap:wrap;align-items:center}header span{background:#d8efe3;padding:7px 12px;border-radius:20px;font-weight:700}.notice{display:block;background:#fff1d6;padding:13px;border-radius:8px;color:#795318;font-weight:600}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:20px 0}.stats div{background:#eff7f2;padding:12px;border-radius:7px}.stats b{display:block;font-size:21px}svg{width:100%;height:auto}footer{overflow-wrap:anywhere;font-size:12px}@media(max-width:600px){main{padding:12px}.stats{grid-template-columns:repeat(2,1fr)}h1{font-size:25px}}</style><main><p>SEIYTRON · OPERATIONS RESEARCH</p><h1>Native PLC evidence review</h1><div class="notice">HISTORICAL TRACE · NOT LIVE · software simulation only</div><p>209 recorded samples from the earlier native CODESYS operational test. Charts are derived from these actual stored observations; no new runs were performed. One run per recipe is descriptive, not statistical or QA evidence.</p>'''+''.join(cards)+f'<footer>Source: saved Runtime_HMI_Trace.csv · SHA-256 {s["sha256"]}</footer></main></html>'
(p/'Historical_Trace_Preview.html').write_text(out,encoding='utf-8')
