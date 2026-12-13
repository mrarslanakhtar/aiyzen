#!/usr/bin/env python3
"""hub_graph_app.py - an Obsidian-like, browser-based LEAD HUB for the graph.

Reads state/lead_graph.json (built by hub_leads.py) and writes state/lead_hub.html:
an interactive Cytoscape graph with kind/owner/cluster filters, search, and a
click-to-inspect panel. This is the self-hosted hub the mapper writes into; the
Obsidian vault remains the note mirror. Serve it locally with --serve.

    python3 hub_graph_app.py --target kraken           # write lead_hub.html
    python3 hub_graph_app.py --target kraken --serve   # write + serve on :8788
"""
import argparse
import json
import os
import sys

TMPL = """<!doctype html><html><head><meta charset="utf-8"><title>Lead Hub - __T__</title>
<script src="https://unpkg.com/cytoscape@3.30.2/dist/cytoscape.min.js"></script>
<style>
 body{margin:0;background:#0f1420;color:#dfe7f3;font:13px system-ui}
 #bar{padding:8px;background:#161d2b;display:flex;gap:12px;flex-wrap:wrap;align-items:center}
 #cy{position:absolute;top:44px;bottom:0;left:0;right:320px}
 #panel{position:absolute;top:44px;bottom:0;right:0;width:320px;background:#161d2b;overflow:auto;padding:8px;font-size:12px}
 .chip{cursor:pointer;border:1px solid #33405a;border-radius:10px;padding:2px 8px}
 input{background:#0f1420;color:#dfe7f3;border:1px solid #33405a;border-radius:6px;padding:4px}
</style></head><body>
<div id="bar">
 <b>Lead Hub __T__</b>
 <input id="q" placeholder="search" oninput="flt()">
 <span id="kinds"></span>
 <label>owner <input id="own" size="12" oninput="flt()"></label>
 <label>cluster <input id="cl" size="4" oninput="flt()"></label>
 <span id="stat"></span>
</div>
<div id="cy"></div><div id="panel">click a node</div>
<script>
const G=__G__;
const col={lead:'#e74c3c',owner:'#7f8c8d',asset:'#2e6da4',target:'#d4ac0d'};
const kinds=[...new Set(G.nodes.map(n=>n.kind))];
document.getElementById('kinds').innerHTML=kinds.map(k=>`<span class="chip" data-k="${k}" onclick="tog('${k}')">${k}</span>`).join(' ');
let off=new Set();
function tog(k){off.has(k)?off.delete(k):off.add(k);flt();}
const cy=cytoscape({container:document.getElementById('cy'),elements:[
 ...G.nodes.map(n=>({data:{id:n.id,label:(n.label||'').slice(0,40),kind:n.kind,cluster:n.cluster,pri:n.priority},style:{'background-color':col[n.kind]||'#95a5a6'}})),
 ...G.edges.map(e=>({data:{id:e.from+'__'+e.to+'__'+(e.rel||''),source:e.from,target:e.to,rel:e.rel}}))
],style:[{selector:'node',style:{label:'data(label)','font-size':8,color:'#dfe7f3','text-valign':'bottom','text-wrap':'ellipsis','text-max-width':90}},
 {selector:'edge',style:{width:1,'line-color':'#33405a','target-arrow-color':'#33405a','target-arrow-shape':'triangle','curve-style':'bezier','arrow-scale':0.6}}],
 layout:{name:'cose-bilkent',animate:false,nodeRepulsion:9000,idealEdgeLength:70}});
function flt(){const q=document.getElementById('q').value.toLowerCase(),own=document.getElementById('own').value.toLowerCase(),cl=document.getElementById('cl').value;
 document.querySelectorAll('.chip').forEach(c=>c.style.opacity=off.has(c.dataset.k)?0.3:1);
 cy.nodes().forEach(n=>{const d=n.data();const okK=!off.has(d.kind);const okQ=!q||(d.label||'').toLowerCase().includes(q)||d.id.toLowerCase().includes(q);
  const okO=!own||((cy.getElementById(d.id).neighborhood ? '' : '')+ (d.id.includes(own)));
  const okC=!cl||String(d.cluster||'')===cl; n.style('display',(okK&&okQ&&okC)?'element':'none');});
 const vis=cy.nodes(':visible').length;document.getElementById('stat').textContent=vis+' nodes';
}
cy.on('tap','node',e=>{const d=e.target.data();document.getElementById('panel').innerHTML=
 '<b>'+d.kind+'</b><br>'+d.id+'<br>cluster '+(d.cluster??'')+' pri '+d.pri+'<br><br>edges:<br>'+
 e.target.connectedEdges().map(x=>x.data('rel')+' -> '+x.target().id()).join('<br>');});
flt();
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--port", type=int, default=8788)
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    g = os.path.join(d, "lead_graph.json")
    if not os.path.isfile(g):
        print(f"no lead_graph.json; run hub_leads.py --graph first", file=sys.stderr)
        return 2
    data = json.load(open(g))
    html = TMPL.replace("__T__", a.target).replace("__G__", json.dumps(data))
    out = os.path.join(d, "lead_hub.html")
    open(out, "w", encoding="utf-8").write(html)
    print(f"hub app: {out} ({len(data.get('nodes', []))} nodes)")
    if a.serve:
        import http.server
        import socketserver
        os.chdir(d)
        print(f"serving http://127.0.0.1:{a.port}/lead_hub.html")
        with socketserver.TCPServer(("127.0.0.1", a.port), http.server.SimpleHTTPRequestHandler) as httpd:
            httpd.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
