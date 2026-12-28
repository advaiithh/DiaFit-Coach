"""One printable page to take to an appointment."""
from datetime import date
from html import escape
from . import cgm, journal


def build(entries, sensor, show):
    e, r = escape, journal.track_record(entries)
    rows = "".join(f"<tr><td>{e(str(x['date']))}</td><td>{e(str(x['activity'] or ''))}</td><td>{show(float(x['glucose_mg_dl']))}</td>"
                   f"<td>{e(str(x['outcome']))}</td><td>{show(float(x['lowest_mg_dl'])) if x['lowest_mg_dl'] is not None else ''}</td><td>{e(str(x['note'] or ''))}</td></tr>"
                   for x in entries)
    body = f"<h2>Activities</h2><p>{len(entries)} saved. {r['happened']} of {r['known']} with a known result were followed by a low.</p>" \
           f"<table><tr><th>Date<th>Activity<th>Start<th>Result<th>Lowest entered<th>Note</tr>{rows}</table>" if entries else ""
    if sensor is not None:
        k = cgm.summary(sensor)
        s = k["share"]
        body += (f"<h2>Sensor data</h2><p>{sensor['time'].min():%d %b %Y} to {sensor['time'].max():%d %b %Y}, {k['readings']:,} readings.</p><table>"
                 f"<tr><th>Average glucose<td>{show(k['mean'])}<tr><th>Below {show(70)}<td>{s['Below 70']:.1%}<tr><th>{show(70)} to {show(180)}<td>{s['70 to 180']:.1%}"
                 f"<tr><th>Above {show(180)}<td>{s['Above 180']:.1%}<tr><th>Times below {show(70)}<td>{k['low_episodes']}</table>")
    return f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>DiaFit Coach report</title><style>
body{{font:16px/1.5 system-ui,sans-serif;color:#14304a;max-width:820px;margin:32px auto;padding:0 20px}}table{{border-collapse:collapse;width:100%}}
th,td{{text-align:left;padding:7px 9px;border-bottom:1px solid #c5d3df;vertical-align:top}}@media print{{button{{display:none}}}}button{{font:inherit;padding:10px 18px}}</style>
<h1>Activity and glucose report</h1><p>Made on {date.today():%d %B %Y}. <button onclick="print()">Print or save as PDF</button></p>{body}
<p><small>Entered by the person or read from their sensor file, and not checked. Made with DiaFit Coach, a student research demo that is not a medical device.</small></p></html>""".encode()
