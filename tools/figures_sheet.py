#!/usr/bin/env python3
"""Maakt een contactsheet (HTML) met alle houdingen van alle figuren, om ze visueel te controleren."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import figures_gen as g

def svg(f, deco):
    s = '<svg viewBox="30 -32 250 172" width="150" height="103" style="background:#07080F;border-radius:8px">'
    s += '<line x1="35" y1="122" x2="275" y2="122" stroke="#555" stroke-width="2"/>'
    for x1, y1, x2, y2 in deco:
        s += f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#555" stroke-width="2"/>'
    for i, pts in enumerate(f["lines"]):
        op = 0.45 if i < 2 else 1
        s += f'<polyline points="{pts}" fill="none" stroke="#F2F4FA" stroke-opacity="{op}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    s += f'<circle cx="{f["head"][0]}" cy="{f["head"][1]}" r="8" fill="#F2F4FA"/>'
    return s + '</svg>'

data, problems = g.build()
keys = sys.argv[1:] or list(data)
rows = []
for k in keys:
    v = data[k]
    rows.append(f'<div style="display:flex;gap:6px;align-items:center;margin:4px 0"><div style="width:130px;color:#ccc;font:12px sans-serif">{k}</div>' + ''.join(svg(f, v["deco"]) for f in v["frames"]) + '</div>')
open('/tmp/sheet.html', 'w').write('<html><body style="background:#222;margin:8px">' + ''.join(rows) + '</body></html>')
print(len(keys), 'figuren;', len(problems), 'waarschuwingen')
