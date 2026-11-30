def stations_to_csv(stations):
    cols = ["station_no","md","inc","azi","tvd","north","east","vs","dls","section_type"]
    lines = [",".join(cols)]
    for i, s in enumerate(stations, 1):
        lines.append(",".join(str(s.get(c, i if c=="station_no" else "")) for c in cols))
    return "\n".join(lines) + "\n"


def summary_md(well_name, cands):
    lines = [f"# {well_name} — Design Summary", ""]
    for i, c in enumerate(cands, 1):
        lines += [f"## Candidate {i}",
                  f"- KOP: {c.get('kop',0):.0f} m",
                  f"- BUR: {c.get('bur',0)} deg/30m",
                  f"- TD: {c.get('td',0):.0f} m",
                  f"- HD to Heel: {c.get('hd',0):.0f} m",
                  f"- Max DLS: {c.get('max_dls',0)} deg/30m", ""]
    return "\n".join(lines)


def report_html(well_name, cands):
    rows = "".join(
        f"<tr><td>{i}</td><td>{c.get('kop',0):.0f}</td><td>{c.get('bur',0)}</td>"
        f"<td>{c.get('td',0):.0f}</td><td>{c.get('hd',0):.0f}</td><td>{c.get('max_dls',0)}</td></tr>"
        for i, c in enumerate(cands, 1))
    return ("<!doctype html><meta charset='utf-8'><title>" + well_name +
            "</title><style>body{font-family:system-ui;background:#FAF7F2;color:#231F1C;padding:24px}"
            "table{border-collapse:collapse;background:#fff}td,th{border:1px solid #E6DDD0;padding:8px 12px}"
            "th{background:#F3EDE2}</style><h1>" + well_name + " — Design Summary</h1>"
            "<table><tr><th>Rank</th><th>KOP</th><th>BUR</th><th>TD</th><th>HD</th><th>Max DLS</th></tr>"
            + rows + "</table><div id='c' style='height:500px'></div><script>"
            + _plotly_js() + "</script><script>Plotly.newPlot('c',"
            + __import__("json").dumps(_traces(cands))
            + ",{scene:{xaxis:{title:'North'},yaxis:{title:'East'},zaxis:{title:'-TVD'}}});</script>")


def _plotly_js():
    from pathlib import Path
    return (Path(__file__).resolve().parent.parent.parent
            / "frontend/vendor/plotly.min.js").read_text()


def _traces(cands):
    return [{"x": [s["north"] for s in c.get("stations", [])],
             "y": [s["east"] for s in c.get("stations", [])],
             "z": [-s["tvd"] for s in c.get("stations", [])],
             "mode": "lines", "type": "scatter3d", "name": "Cand %d" % i}
            for i, c in enumerate(cands, 1)]


def summary_md_rank(well_name, c):
    p = c.get("summary_parameters", c)
    lines = [f"# {well_name} — Candidate {c.get('rank',1)}", "",
             f"**Strategy:** {c.get('strategy_label','')}", "",
             f"- KOP: {p.get('kop',0):.0f} m", f"- EOB: {p.get('eob',0):.0f} m",
             f"- BUR: {p.get('bur',0)} deg/30m", f"- Hold Inc: {p.get('hold_inclination',0):.1f} deg",
             f"- HD to Heel: {p.get('hd_to_heel',0):.0f} m",
             f"- TD: {p.get('td',0):.0f} m", f"- Final TVD: {p.get('final_tvd',0):.1f} m",
             f"- Max DLS: {p.get('max_dls',0):.2f} deg/30m",
             f"- Cumulative DL: {p.get('cumulative_dl',0):.1f} deg",
             f"- Tortuosity: {p.get('tortuosity_index',0):.4f}",
             f"- Fitness: {p.get('fitness_score',0):.4f}", ""]
    return "\n".join(lines)
