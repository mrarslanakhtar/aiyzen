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
import base64
import json
import os
import sys
import urllib.request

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
 layout:{name:'cose',animate:false,nodeRepulsion:9000,idealEdgeLength:70,randomize:true}});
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


TMPL3D = """<!doctype html><html><head><meta charset="utf-8"><title>Lead Hub 3D - __T__</title>
<style>
 html,body{margin:0;height:100%;background:#05070d;color:#dfe7f3;font:13px system-ui;overflow:hidden}
 #bar{position:absolute;z-index:9;top:0;left:0;right:0;padding:9px 12px;background:rgba(8,12,20,.75);backdrop-filter:blur(6px);display:flex;gap:10px;flex-wrap:wrap;align-items:center;border-bottom:1px solid #1b2740}
 #bar b{color:#7fd1ff;letter-spacing:.5px}
 .chip{cursor:pointer;border:1px solid #2a3a58;border-radius:12px;padding:2px 9px;background:#0b1220}
 .chip.off{opacity:.35}
 input{background:#0b1220;color:#dfe7f3;border:1px solid #2a3a58;border-radius:8px;padding:4px 8px}
 #panel{position:absolute;z-index:9;right:10px;bottom:10px;width:300px;max-height:46%;overflow:auto;background:rgba(8,12,20,.85);border:1px solid #1b2740;border-radius:10px;padding:10px;font-size:12px;display:none}
 #legend{position:absolute;z-index:9;left:10px;bottom:10px;font-size:11px;color:#8ea3c4;background:rgba(8,12,20,.7);padding:8px 10px;border-radius:8px;line-height:1.6}
 .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}
</style>
<script src="https://unpkg.com/3d-force-graph@1.73.4/dist/3d-force-graph.min.js"></script>
</head><body>
<div id="bar"><b>AIYZEN-HUB · 3D</b><input id="q" placeholder="search / focus" oninput="hi()"/><span id="kinds"></span><label><input type="checkbox" id="rot" checked onchange="tog()"/>rotate</label><span id="stat"></span></div>
<div id="legend"><span class="dot" style="background:#ff5d5d"></span>lead &nbsp;<span class="dot" style="background:#b06bff"></span>auth &nbsp;<span class="dot" style="background:#3d8bff"></span>asset &nbsp;<span class="dot" style="background:#8b97a8"></span>owner &nbsp;<span class="dot" style="background:#ffd23d"></span>target<br>hover = name · click = focus · drag = move · scroll = zoom</div>
<div id="panel"></div>
<script>
const G=__G__;
const col={lead:'#ff5d5d',owner:'#8b97a8',asset:'#3d8bff','auth-surface':'#b06bff','data-class':'#ff9d3d',endpoint:'#31c48d',api:'#31c48d',app:'#3d8bff',cloud:'#3d8bff',finding:'#ff5d5d',target:'#ffd23d'};
const kindOf=id=>{const n=G.nodes.find(x=>x.id===id);return n?n.kind:'asset';};
const data={nodes:G.nodes.map(n=>({id:n.id,name:n.label||n.id,kind:n.kind,pri:n.priority||0})),
 links:G.edges.map(e=>({source:e.from,target:e.to,rel:e.rel}))};
const FG=ForceGraph3D()(document.body).graphData(data)
 .backgroundColor('#05070d')
 .nodeVal(n=>1+Math.min(8,(n.pri||10)/12))
 .nodeColor(n=>col[n.kind]||'#5a6b82')
 .nodeOpacity(.95).nodeResolution(12)
 .linkColor(()=> 'rgba(120,160,220,.28)').linkWidth(.4)
 .linkDirectionalParticles(1).linkDirectionalParticleWidth(.7).linkDirectionalParticleSpeed(.004)
 .nodeLabel(n=>`${n.kind}: ${n.name}`)
 .onNodeClick(n=>{const d=Math.hypot(n.x,n.y,n.z)||1,k=90/d;FG.cameraPosition({x:n.x*k,y:n.y*k,z:n.z*k},{x:n.x,y:n.y,z:n.z});
   document.getElementById('panel').style.display='block';
   document.getElementById('panel').innerHTML=`<b>${n.kind}</b><br>${n.name}<br><br>priority ${n.pri}<br>`+G.edges.filter(e=>e.from===n.id||e.to===n.id).map(e=>e.rel+' → '+(e.from===n.id?e.to:e.from)).join('<br>');});
let off=new Set();
document.getElementById('kinds').innerHTML=[...new Set(G.nodes.map(n=>n.kind))].map(k=>`<span class="chip" data-k="${k}">${k}</span>`).join(' ');
document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>{const k=c.dataset.k;off.has(k)?off.delete(k):off.add(k);c.classList.toggle('off');apply();});
function apply(){FG.nodeVisibility(n=>!off.has(n.kind));FG.linkVisibility(l=>!off.has(l.source.kind||kindOf(l.source))&&!off.has(l.target.kind||kindOf(l.target)));}
function hi(){const q=document.getElementById('q').value.toLowerCase();FG.nodeVisibility(n=>!off.has(n.kind)&&(!q||n.name.toLowerCase().includes(q)));}
function tog(){FG.controls().autoRotate=document.getElementById('rot').checked;FG.controls().autoRotateSpeed=.6;}
tog();FG.controls().enableDamping=true;FG.controls().dampingFactor=.08;
document.getElementById('stat').textContent=G.nodes.length+' nodes / '+G.edges.length+' edges';
</script></body></html>"""

TMPL3DN = """<!doctype html><html><head><meta charset="utf-8"><title>AIYZEN-HUB · Neo4j 3D</title>
<style>html,body{margin:0;height:100%;background:#05070d;color:#dfe7f3;font:13px system-ui}#bar{position:absolute;z-index:9;top:0;left:0;right:0;padding:8px 12px;background:rgba(8,12,20,.8);border-bottom:1px solid #1b2740}#bar b{color:#7fd1ff}#stat{color:#8ea3c4;margin-left:10px}</style>
<script src="https://unpkg.com/3d-force-graph@1.73.4/dist/3d-force-graph.min.js"></script></head><body>
<div id="bar"><b>AIYZEN-HUB · Neo4j 3D</b> <a style="color:#7fd1ff" href="index.html">index</a><span id="stat">loading…</span></div>
<script>
const col={Lead:'#ff5d5d',Host:'#3d8bff',Endpoint:'#31c48d',AuthSurface:'#b06bff',DataClass:'#ff9d3d',Owner:'#8b97a8',Target:'#ffd23d',Finding:'#ff5d5d'};
async function load(){
 const q='MATCH (n)-[r]->(m) RETURN n,r,m LIMIT 2500';
 const res=await fetch('/neo4j',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({query:q})});
 const j=await res.json();
 if(j.error){document.getElementById('stat').textContent='Neo4j error: '+j.error;return;}
 const cols=j.results[0].columns, rows=j.results[0].data;
 const nodes={},links=[]; let i=0;
 for(const row of rows){const v=row.row; const n=v[cols.indexOf('n')],m=v[cols.indexOf('m')];
   for(const x of [n,m]){if(x&&!nodes[x.elementId]){nodes[x.elementId]={id:x.elementId,name:(x.properties&&(x.properties.label||x.properties.name||x.properties.id))||x.labels[0],kind:(x.labels[0]||'Host')};}}
   links.push({source:n.elementId,target:m.elementId,rel:(v[cols.indexOf('r')]&&v[cols.indexOf('r')].type)||''});}
 const G=ForceGraph3D()(document.body).graphData({nodes:Object.values(nodes),links})
   .backgroundColor('#05070d').nodeOpacity(.95).nodeResolution(12)
   .nodeColor(n=>col[n.kind]||'#5a6b82').nodeLabel(n=>n.kind+': '+n.name)
   .nodeVal(3).linkColor(()=> 'rgba(120,160,220,.3)').linkWidth(.4)
   .linkDirectionalParticles(1).linkDirectionalParticleWidth(.7).linkDirectionalParticleSpeed(.004)
   .onNodeClick(n=>{const d=Math.hypot(n.x,n.y,n.z)||1,k=90/d;G.cameraPosition({x:n.x*k,y:n.y*k,z:n.z*k},{x:n.x,y:n.y,z:n.z});});
 G.controls().autoRotate=true;G.controls().autoRotateSpeed=.6;
 document.getElementById('stat').textContent=Object.keys(nodes).length+' nodes / '+links.length+' edges (Neo4j)';
}
load();
</script></body></html>"""

TMPLKG = """<!doctype html><html><head><meta charset="utf-8"><title>AIYZEN-HUB · Knowledge Graph</title>
<style>
 :root{--bg:#0a0a0c;--ink:#e8e6e3;--muted:#8a8a92}
 html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);font:13px/1.4 system-ui;overflow:hidden}
 canvas{display:block;cursor:grab}canvas.drag{cursor:grabbing}
 #top{position:fixed;top:0;left:0;right:0;display:flex;justify-content:center;padding:14px;z-index:5;pointer-events:none}
 #search{pointer-events:auto;width:min(520px,80vw);background:#15151a;border:1px solid #26262e;border-radius:9px;display:flex;align-items:center;gap:9px;padding:9px 13px;box-shadow:0 10px 40px #0009}
 #search input{all:unset;flex:1;color:var(--ink);font-size:14px}#search .ic{color:var(--muted)}
 #pal{position:fixed;top:62px;left:50%;transform:translateX(-50%);width:min(520px,80vw);max-height:52vh;overflow:auto;background:#141419;border:1px solid #24242c;border-radius:10px;z-index:6;display:none;box-shadow:0 20px 60px #000a}
 .prow{display:flex;justify-content:space-between;gap:12px;padding:10px 14px;cursor:pointer;border-bottom:1px solid #1c1c22}
 .prow:hover{background:#1b1b22}.prow .o{color:var(--muted);font-size:12px}
 #nav{position:fixed;left:12px;bottom:12px;z-index:5;display:flex;gap:8px;font-size:12px}
 #nav a{color:#9fb3d1;text-decoration:none;background:#121218;border:1px solid #22222a;padding:6px 10px;border-radius:8px}
 #hint{position:fixed;right:12px;bottom:12px;z-index:5;color:#55555f;font-size:11px;text-align:right;line-height:1.6}
 #tt{position:fixed;z-index:7;pointer-events:none;background:#101015;border:1px solid #24242c;border-radius:7px;padding:6px 9px;font-size:12px;display:none;max-width:320px}
</style></head><body>
<div id="top"><div id="search"><span class="ic">⌕</span><input id="q" placeholder="search leads, hosts, tags…" autocomplete="off"/></div></div>
<div id="pal"></div>
<div id="nav"><a href="lead_hub_3d.html">3D</a><a href="lead_hub_neo4j.html">3D·Neo4j</a><a href="lead_hub.html">2D</a><a href="dashboard.html">dashboard</a><a href="http://127.0.0.1:7474/browser/" target="_blank">Neo4j</a><a href="http://127.0.0.1:5000/" target="_blank">HackMap</a></div>
<div id="hint">drag = pan · wheel = zoom · click node = open in Obsidian<br>__T__ · __TOTAL__ leads in __CLUSTERS__ clusters</div>
<div id="tt"></div>
<script>
const G=__G__, V="__VAULT__", T="__T__";
const PAL=['#f0b429','#9b7bf0','#39d0c4','#3d8bff','#ff5d9e','#ff9d3d','#7bd16a','#8b97a8','#e06c9f'];
const cv=document.createElement('canvas'),ctx=cv.getContext('2d');document.body.appendChild(cv);
let W,H;function rs(){W=cv.width=innerWidth;H=cv.height=innerHeight;}rs();addEventListener('resize',rs);
const nodes=G.nodes.map(n=>({...n}));const idx={};nodes.forEach(n=>idx[n.id]=n);
const leads=nodes.filter(n=>n.kind==='lead');
const clusters=[...new Set(leads.map(n=>n.cluster||0))];
const cx={},cy={},R=Math.max(240,Math.min(W,H)*0.34);
clusters.forEach((c,i)=>{const a=(i/Math.max(1,clusters.length))*Math.PI*2-Math.PI/2;cx[c]=W/2+Math.cos(a)*R;cy[c]=H/2+Math.sin(a)*R;});
const byCl={};leads.forEach(n=>{(byCl[n.cluster||0]=byCl[n.cluster||0]||[]).push(n);});
for(const c in byCl){const arr=byCl[c].sort((a,b)=>(b.priority||0)-(a.priority||0));arr.forEach((n,i)=>{const ring=i===0?0:26+((i-1)/Math.max(1,arr.length))*70;const a=i*2.3996;n.x=cx[c]+Math.cos(a)*ring;n.y=cy[c]+Math.sin(a)*ring;});}
const links=G.edges.filter(e=>idx[e.from]&&idx[e.to]);
leads.forEach(n=>{const o=links.find(l=>l.from===n.id&&l.rel==='owned_by');n.clabel=o?o.to.replace('owner:',''):('cluster '+(n.cluster||0));});
let panX=0,panY=0,zoom=1,sel=null,hover=null;
function toScreen(n){return {x:(n.x+panX)*zoom+W/2*(1-zoom),y:(n.y+panY)*zoom+H/2*(1-zoom)};}
function draw(){
 ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#0a0a0c';ctx.fillRect(0,0,W,H);
 clusters.forEach((c,i)=>{const col=PAL[i%PAL.length];const r=Math.max(70,(byCl[c]||[]).length*9);
  const g=ctx.createRadialGradient(cx[c]+panX,cy[c]+panY,10,cx[c]+panX,cy[c]+panY,r);
  g.addColorStop(0,col+'55');g.addColorStop(.6,col+'1f');g.addColorStop(1,col+'00');
  ctx.fillStyle=g;ctx.beginPath();ctx.ellipse(cx[c]+panX,cy[c]+panY,r*1.15,r*.9,0,0,7);ctx.fill();
  ctx.fillStyle='#c9c7c2';ctx.font='11px system-ui';ctx.textAlign='center';ctx.fillText((byCl[c]&&byCl[c][0]&&byCl[c][0].clabel)||('cluster '+(c)),cx[c]+panX,cy[c]+panY+r*.9+14);});
 links.forEach(l=>{const a=toScreen(idx[l.from]),b=toScreen(idx[l.to]);const intra=(idx[l.from].cluster===idx[l.to].cluster);
  ctx.strokeStyle=intra?'rgba(150,160,180,.16)':'rgba(150,160,180,.10)';ctx.lineWidth=1;ctx.setLineDash(intra?[]:[3,5]);
  ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.bezierCurveTo(a.x,a.y-30,b.x,b.y+30,b.x,b.y);ctx.stroke();ctx.setLineDash([]);});
 leads.forEach(n=>{const p=toScreen(n);const col=PAL[(n.cluster||0)%PAL.length];const rad=(n===hover||n===sel)?7:3+Math.min(5,(n.priority||10)/22);
  if(n===sel){ctx.strokeStyle=col;ctx.lineWidth=1;ctx.beginPath();ctx.arc(p.x,p.y,rad+6,0,7);ctx.stroke();}
  ctx.fillStyle=col;ctx.beginPath();ctx.arc(p.x,p.y,rad,0,7);ctx.fill();if(n===hover){ctx.strokeStyle='#fff6';ctx.lineWidth=1;ctx.stroke();}});
 requestAnimationFrame(draw);
}
draw();
// interactions
let drag=false,lx=0,ly=0;
cv.addEventListener('mousedown',e=>{drag=true;lx=e.clientX;ly=e.clientY;cv.classList.add('drag');});
addEventListener('mouseup',()=>{drag=false;cv.classList.remove('drag');});
addEventListener('mousemove',e=>{
 if(drag){panX+=(e.clientX-lx)/zoom;panY+=(e.clientY-ly)/zoom;lx=e.clientX;ly=e.clientY;return;}
 const mx=e.clientX,my=e.clientY;hover=null;
 for(const n of leads){const p=toScreen(n);if((p.x-mx)**2+(p.y-my)**2<64){hover=n;break;}}
 const tt=document.getElementById('tt');
 if(hover){tt.style.display='block';tt.style.left=(mx+12)+'px';tt.style.top=(my+12)+'px';tt.textContent=hover.kind+': '+(hover.label||hover.id);
  const own=links.find(l=>l.from===hover.id&&l.rel==='owned_by');if(own)tt.textContent+=' → '+own.to.replace('owner:','');}else tt.style.display='none';
});
cv.addEventListener('wheel',e=>{e.preventDefault();zoom*=e.deltaY<0?1.1:.9;zoom=Math.max(.3,Math.min(3,zoom));},{passive:false});
cv.addEventListener('click',e=>{if(!hover)return;if(drag)return;
 const lid=hover.id.replace('lead:','');window.open(`obsidian://open?vault=${encodeURIComponent(V)}&file=${encodeURIComponent('Targets/'+T+'/Leads/'+lid)}`);});
// search palette
const q=document.getElementById('q'),pal=document.getElementById('pal');
const pool=leads.slice().sort((a,b)=>(b.priority||0)-(a.priority||0)).map(n=>{const o=(links.find(l=>l.from===n.id&&l.rel==='owned_by')||{}).to;return{id:n.id,label:n.label||n.id,owner:(o||'').replace('owner:',''),kind:n.kind,n};});
function render(qv){const s=qv.toLowerCase();const hits=pool.filter(p=>p.label.toLowerCase().includes(s)).slice(0,12);
 pal.innerHTML=hits.map(p=>`<div class="prow" data-id="${p.id}"><span>${p.kind}: ${p.label}</span><span class="o">${p.owner}</span></div>`).join('');
 pal.style.display=hits.length?'block':'none';
 pal.querySelectorAll('.prow').forEach(r=>r.onclick=()=>{const n=idx[r.dataset.id];sel=n;panX=W/2/zoom-n.x;panY=H/2/zoom-n.y;pal.style.display='none';
  window.open(`obsidian://open?vault=${encodeURIComponent(V)}&file=${encodeURIComponent('Targets/'+T+'/Leads/'+n.id.replace('lead:',''))}`);});}
q.addEventListener('input',()=>render(q.value));q.addEventListener('focus',()=>render(q.value));
addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement!==q){e.preventDefault();q.focus();}if(e.key==='Escape')pal.style.display='none';});
</script></body></html>"""
IDX = """<!doctype html><html><head><meta charset="utf-8"><title>AIYZEN-HUB</title>
<style>
 body{margin:0;background:#0a0f19;color:#e6eefb;font:14px system-ui;-webkit-font-smoothing:antialiased}
 a{color:#7fd1ff;text-decoration:none} a:hover{text-decoration:underline}
 .wrap{max-width:1100px;margin:0 auto;padding:22px}
 h1{font-size:22px;margin:0 0 2px;color:#9be0ff;letter-spacing:.4px}
 .sub{color:#8ea3c4;margin-bottom:18px}
 .grid{display:grid;gap:12px}
 .cards{grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
 .card{background:#111a2b;border:1px solid #1e2c46;border-radius:12px;padding:14px}
 .card .n{font-size:26px;font-weight:700}
 .card .l{color:#8ea3c4;font-size:12px;margin-top:2px}
 .row{display:grid;grid-template-columns:2fr 1fr;gap:14px;margin-top:16px}
 .box{background:#0e1626;border:1px solid #1b2740;border-radius:12px;padding:14px}
 .legend span{display:inline-flex;align-items:center;gap:6px;margin-right:12px;font-size:12px;color:#a9bbd6}
 .dot{width:10px;height:10px;border-radius:50%}
 .lead{display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-bottom:1px solid #14203a;font-size:13px}
 .lead .k{color:#8ea3c4;font-size:11px;min-width:74px}
 .lead .v{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
 .lead .o{color:#7fd1ff;font-size:11px}
 input{width:100%;box-sizing:border-box;background:#0e1626;color:#e6eefb;border:1px solid #24365a;border-radius:9px;padding:9px 11px;margin:6px 0 10px}
 .btn{display:inline-block;background:#13233c;border:1px solid #26385c;border-radius:9px;padding:9px 13px;margin:0 8px 8px 0}
 .btn.primary{background:#123a2a;border-color:#1c6b47}
</style></head><body><div class="wrap">
<h1>AIYZEN-HUB</h1><div class="sub">__T__ · one lead set, every view · fed by <code>aiyzen-hub feed</code></div>
<div>
<a class="btn primary" href="lead_hub_3d.html">3D graph</a>
<a class="btn" href="lead_hub_neo4j.html">3D from Neo4j</a>
<a class="btn" href="lead_hub.html">2D graph</a>
<a class="btn" href="http://127.0.0.1:7474/browser/" target="_blank">Neo4j</a>
<a class="btn" href="http://127.0.0.1:5000/" target="_blank">HackMap</a>
</div>
<div class="grid cards" style="margin-top:16px">
 <div class="card"><div class="n">__TOTAL__</div><div class="l">leads</div></div>
 <div class="card"><div class="n">__CLUSTERS__</div><div class="l">clusters</div></div>
 <div class="card"><div class="n">__C1__</div><div class="l">C1 priority</div></div>
 <div class="card"><div class="n">__OWNERS__</div><div class="l">owner skills</div></div>
</div>
<div class="row">
 <div class="box"><b>Top leads</b><input id="q" placeholder="filter leads…" oninput="f()"/>
  <div id="list">__LEADS__</div></div>
 <div class="box"><b>Legend</b><div class="legend">
  <span><i class="dot" style="background:#ff5d5d"></i>lead</span><span><i class="dot" style="background:#b06bff"></i>auth</span>
  <span><i class="dot" style="background:#3d8bff"></i>asset</span><span><i class="dot" style="background:#8b97a8"></i>owner</span>
  <span><i class="dot" style="background:#ffd23d"></i>target</span></div>
  <p style="color:#8ea3c4;font-size:12px;margin-top:12px">Click a lead → open its note in Obsidian. The graph apps are the same data, animated. Neo4j answers attack-path queries.</p>
  <p style="color:#8ea3c4;font-size:12px">Obsidian vault: <code>kraken_obsidian_vault</code> → Work Hub → Leads Hub.</p></div>
</div></div>
<script>
 const vault="__VAULT__", tgt="__T__";
 function f(){const q=document.getElementById('q').value.toLowerCase();
  document.querySelectorAll('#list .lead').forEach(e=>e.style.display=e.dataset.s.includes(q)?'':'none');}
</script></body></html>"""



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--port", type=int, default=8789)
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    g = os.path.join(d, "lead_graph.json")
    if not os.path.isfile(g):
        print(f"no lead_graph.json; run hub_leads.py --graph first", file=sys.stderr)
        return 2
    data = json.load(open(g))
    gjson = json.dumps(data)
    open(os.path.join(d, "lead_hub.html"), "w", encoding="utf-8").write(TMPL.replace("__T__", a.target).replace("__G__", gjson))
    open(os.path.join(d, "lead_hub_3d.html"), "w", encoding="utf-8").write(TMPL3D.replace("__T__", a.target).replace("__G__", gjson))
    open(os.path.join(d, "lead_hub_neo4j.html"), "w", encoding="utf-8").write(TMPL3DN)
    try:
        import skill_sync as ss
        vault = os.path.basename(ss.discover().get(a.target, {}).get("vault", "") or f"{a.target}_obsidian_vault")
    except Exception:
        vault = f"{a.target}_obsidian_vault"
    leads = [n for n in data.get("nodes", []) if n.get("kind") == "lead"]
    own = {}
    for e in data.get("edges", []):
        if e.get("rel") == "owned_by":
            own[e["from"]] = e["to"].replace("owner:", "")
    leads.sort(key=lambda n: -n.get("priority", 0))
    rows = []
    for n in leads[:150]:
        lid = n["id"].replace("lead:", "")
        rows.append('<div class="lead" data-s="%s"><span class="k">%s</span>'
                    '<a class="v" target="_blank" href="obsidian://open?vault=%s&file=Targets/%s/Leads/%s">%s</a>'
                    '<span class="o">%s</span></div>' % (
                        (n.get("label", "") + str(n.get("kind"))).lower().replace('"', ''),
                        n.get("kind", ""), vault, a.target, lid,
                        (n.get("label", "") or lid)[:90], own.get(n["id"], "")))
    idx = (IDX.replace("__T__", a.target).replace("__VAULT__", vault)
           .replace("__TOTAL__", str(len(leads)))
           .replace("__CLUSTERS__", str(len({n.get("cluster", 0) for n in leads})))
           .replace("__C1__", str(sum(1 for n in leads if n.get("priority", 0) >= 60)))
           .replace("__OWNERS__", str(len({v for v in own.values() if v}))))
    idx = idx.replace("__LEADS__", "".join(rows))
    open(os.path.join(d, "dashboard.html"), "w", encoding="utf-8").write(idx)
    kg = (TMPLKG.replace("__T__", a.target).replace("__VAULT__", vault)
          .replace("__TOTAL__", str(len(leads))).replace("__CLUSTERS__", str(len({n.get("cluster", 0) for n in leads})))
          .replace("__G__", json.dumps(data)))
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(kg)
    print(f"hub app: 2D+3D+index ({len(data.get('nodes', []))} nodes) in {d}")
    if a.serve:
        import http.server
        from http.server import ThreadingHTTPServer
        os.chdir(d)
        auth = "Basic " + base64.b64encode(os.environ.get("NEO4J_AUTH_UP", "neo4j:krakenlab").encode()).decode()

        class H(http.server.SimpleHTTPRequestHandler):
            def do_POST(self):
                if not self.path.startswith("/neo4j"):
                    self.send_error(404); return
                n = int(self.headers.get("content-length", 0) or 0)
                q = json.loads(self.rfile.read(n) or b"{}").get("query", "")
                body = json.dumps({"statements": [{"statement": q}]}).encode()
                req = urllib.request.Request("http://127.0.0.1:7474/db/neo4j/tx", data=body,
                                             headers={"Authorization": auth, "Content-Type": "application/json"})
                try:
                    out = urllib.request.urlopen(req, timeout=25).read()
                except Exception as e:
                    out = json.dumps({"error": str(e)}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers(); self.wfile.write(out)
            def log_message(self, *a): pass

        print(f"serving http://127.0.0.1:{a.port}/index.html")
        with ThreadingHTTPServer(("127.0.0.1", a.port), H) as httpd:
            httpd.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
