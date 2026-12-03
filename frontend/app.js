const titles=["#1 Shortest Wellbore (Min TD)","#2 Smoothest Path (Min DLS)","#3 Deepest Safe KOP"];
document.getElementById("go").onclick=async()=>{
  if(!validate())return;
  const btn=document.getElementById("go");
  btn.disabled=true; btn.textContent="Generating…";
  try{
    const r=await fetch("/api/optimize",{method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify(buildRequest())});
    if(await showAdvisory(r))return;
    const d=await r.json();
    document.getElementById("out").textContent=JSON.stringify(d,null,2);
    renderCards(d); wireCards(d);
    window.__lastCands=d.candidates;
    draw3d(d.candidates);
    fillTable2(d.candidates&&d.candidates[0]&&d.candidates[0].stations);
  }finally{btn.disabled=false;btn.textContent="Generate Top 3 Trajectories";}
};
function draw3d(cands){
  const colors=["#C85A32","#2A6F68","#C98A2C"];
  const traces=(cands||[]).map((c,i)=>({
    x:(c.stations||[]).map(s=>s.north), y:(c.stations||[]).map(s=>s.east),
    z:(c.stations||[]).map(s=>-s.tvd), mode:"lines", type:"scatter3d",
    name:"Cand "+(i+1), line:{width:6,color:colors[i]}}));
  if(!traces.length||typeof Plotly==="undefined") return;
  Plotly.newPlot("chart", traces, {margin:{l:0,r:0,t:30,b:0}, scene:{
    xaxis:{title:"North"}, yaxis:{title:"East"}, zaxis:{title:"-TVD"}}}, {responsive:true});
}
document.querySelectorAll(".preset").forEach(b=>b.onclick=()=>{
  tvd.value=b.dataset.tvd; lat.value=b.dataset.lat; dls.value=b.dataset.dls;
  document.getElementById("go").click();
});
function drawTab(kind,c){
  if(typeof Plotly==="undefined"||!c||!c.length)return;
  const k=["#C85A32","#2A6F68","#C98A2C"],el=document.getElementById("chart");
  if(kind==="chart"){
    Plotly.newPlot(el,c.map((x,i)=>({x:x.stations.map(s=>s.north),y:x.stations.map(s=>s.east),
      z:x.stations.map(s=>-s.tvd),mode:"lines",type:"scatter3d",name:"C"+(i+1),
      line:{width:6,color:k[i]}})),{margin:{l:0,r:0,t:30,b:0},scene:{xaxis:{title:"North"},
      yaxis:{title:"East"},zaxis:{title:"-TVD"}}},{responsive:true});return;
  }
  const m={vs:["tvd","vs","TVD","VS"],plan:["north","east","North","East"],dls:["md","dls","MD","DLS"]};
  const [a,b,x,y]=m[kind]||m.vs;
  Plotly.newPlot(el,c.map((x2,i)=>({x:x2.stations.map(s=>s[a]),y:x2.stations.map(s=>s[b]),
    mode:"lines",type:"scatter",name:"C"+(i+1),line:{color:k[i],width:2}})),
    {margin:{l:50,r:20,t:30,b:40},title:kind.toUpperCase(),xaxis:{title:x},yaxis:{title:y}},
    {responsive:true});
}
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>window.__lastCands&&drawTab(b.dataset.t,window.__lastCands));
function fillTable(st){
  const tb=document.querySelector("#sv tbody"); if(!tb||!st||!st.length)return;
  tb.innerHTML=st.slice(0,120).map(s=>`<tr><td>${Math.round(s.md)}</td><td>${s.inc.toFixed(1)}</td>
  <td>${s.azi.toFixed(1)}</td><td>${s.tvd.toFixed(1)}</td><td>${s.north.toFixed(1)}</td>
  <td>${s.east.toFixed(1)}</td><td>${s.vs.toFixed(1)}</td><td>${s.dls.toFixed(2)}</td></tr>`).join("");
}
document.querySelectorAll(".u").forEach(b=>b.onclick=()=>{
  const f=b.dataset.u==="ft"?0.3048:1, lbl=b.dataset.u==="ft"?"ft":"m";
  document.querySelectorAll("#cands .kpi span").forEach(s=>{
    s.innerHTML=s.innerHTML.replace(/\b(m|ft)\b/g,lbl);
  });
  document.querySelectorAll(".u").forEach(x=>x.style.background=x===b?"#2A6F68":"#8A7F73");
  window.__unit=f;
});
document.querySelectorAll(".cm").forEach(b=>b.onclick=()=>{
  const ll=b.dataset.m==="ll";
  document.getElementById("llbox").style.display=ll?"block":"none";
  document.querySelectorAll(".cm").forEach(x=>x.style.background=
    x===b?(ll?"#8A7F73":"#C85A32"):"#8A7F73");
});
const PRESETS={
 1:{tmode:"unk",latlen:1000,ltvd:2000,dip:90,dls:3,kop:150},
 2:{tmode:"spec",targets:[[800,0,2000],[1600,50,2100],[2400,100,2200]],dls:2.5,kop:200},
 3:{tmode:"lat",latlen:500,ltvd:1200,dip:95,dls:4,kop:120}};
function applyPreset(n){
  const p=PRESETS[n]; if(!p)return;
  dls.value=p.dls; kop.value=p.kop;
  if(p.tmode==="lat"){document.querySelector('.tm[data-t="lat"]').click();
    latlen.value=p.latlen; ltvd.value=p.ltvd; dip.value=p.dip;}
  else if(p.tmode==="spec"){document.querySelector('.tm[data-t="spec"]').click();}
}
function buildTargets(){
  return [...document.querySelectorAll("#specbox .tgt")].map(el=>({
    name:"Target "+(+el.dataset.i+1),
    location:{mode:"NE",north:toSI(el.querySelector(".tn").id,"u_north"),
              east:toSI(el.querySelector(".te").id,"u_east")},
    tvd:+el.querySelector(".tt").value,
    inclination:el.querySelector(".ti").value===""?null:+el.querySelector(".ti").value,
    azimuth:el.querySelector(".ta").value===""?null:+el.querySelector(".ta").value,
    tolerance_radius:+(document.getElementById("tol").value||5)}));
}
function buildRequest(){
  const lm=document.getElementById("llbox").style.display!=="none";
  const om=document.querySelector(".tm.on").dataset.t==="lat";
  const hk=document.querySelector(".hd.on").dataset.h==="kwn";
  return {well_name:document.getElementById("well").value||"Well-01",
    surface:lm?{mode:"LATLON",latitude:+lat_in.value,longitude:+lon_in.value}
      :{mode:"NE",north:+north_in.value,east:+east_in.value},
    lateral_only:{enabled:om,lateral_length:om?+latlen.value:null,
      target_tvd:om?+ltvd.value:null,reservoir_dip_inc:om?+dip.value:90,
      target_azimuth:om&&lazi.value!==""?+lazi.value:null},
    targets:om?[]:buildTargets(),
    constraints:{unit_system:"metric",rkb_elevation:+rkb.value||0,
      min_kop:+kop.value,max_dls:+dls.value,min_bur:+minbur.value||1,
      station_interval:30,hd_mode:hk?"KNOWN":"UNKNOWN",
      known_hd_to_heel:hk?+hdin.value:null,
      simulation_budget:+runs.value||500}};
}
function validate(){
  const mk=+kop.value;
  const tt=+ltvd.value||+(document.querySelector(".tt")||{}).value||0;
  const err=document.getElementById("err");
  if(err&&mk>=tt&&tt>0){
    err.textContent="Min KOP ("+mk+" m) must be shallower than Target TVD ("+tt+" m)";
    return false;
  }
  if(err)err.textContent="";
  return true;
}
async function showAdvisory(resp){
  const box=document.getElementById("advisory");
  if(!box)return false;
  if(resp.status!==422){box.style.display="none";return false;}
  const d=await resp.json(), sug=d.detail&&d.detail.suggested_max_dls;
  box.style.display="block";
  box.innerHTML="Cannot reach target within Max DLS "+dls.value+"°/30m. "+
    (sug?"Raise to "+sug+"°/30m. <button id=applydls>Apply &amp; Re-Run</button>":"");
  const b=document.getElementById("applydls");
  if(b)b.onclick=()=>{dls.value=sug;box.style.display="none";
    document.getElementById("go").click();};
  return true;
}
function renderCards(d){
  const box=document.getElementById("cands");
  box.innerHTML=(d.candidates||[]).map((c,i)=>{
    const p=c.summary_parameters||c;
    return `<div class="cand c${i+1}" data-r="${c.rank||i+1}">
    <h3>#${c.rank||i+1} · ${c.strategy_label||titles[i]||"Candidate"}</h3>
    <div class="kpi">
    <span data-count="${Math.round(p.kop||0)}"><b>KOP</b> ${Math.round(p.kop||0)} m</span>
    <span data-count="${p.bur||0}"><b>BUR</b> ${p.bur||0}</span>
    <span data-count="${Math.round(p.td||0)}"><b>TD</b> ${Math.round(p.td||0)} m</span>
    <span data-count="${Math.round(p.hd_to_heel||0)}"><b>HD to Heel</b> ${Math.round(p.hd_to_heel||0)} m</span>
    <span data-count="${p.max_dls||0}"><b>Max DLS</b> ${p.max_dls||0}</span>
    <span data-count="${Math.round(p.hold_inclination||0)}"><b>Hold Inc</b> ${Math.round(p.hold_inclination||0)}°</span></div>
    <div class="ex"><a href="${(c.export_urls||{}).csv||"#"}" download>CSV</a>
    <a href="${(c.export_urls||{}).md||"#"}" download>MD</a>
    <a href="${(c.export_urls||{}).html||"#"}" target="_blank">HTML</a></div></div>`;
  }).join("");
}
document.getElementById("addtgt").onclick=()=>{
  const box=document.getElementById("specbox");
  const n=box.querySelectorAll(".tgt").length;
  const d=document.createElement("div");
  d.className="tgt"; d.dataset.i=n;
  d.innerHTML='<label>T'+(n+1)+' North (m)<input class="tn" type="number" value="0"></label>'+
    '<label>T'+(n+1)+' East (m)<input class="te" type="number" value="0"></label>'+
    '<label>TVD (m)<input class="tt" type="number" value="2100"></label>'+
    '<button class="rmtgt" style="background:#A8322D;color:#fff;border:0;border-radius:6px;'+
    'padding:4px 8px;cursor:pointer">× Remove</button>';
  box.insertBefore(d, document.getElementById("addtgt"));
  d.querySelector(".rmtgt").onclick=()=>d.remove();
};
document.querySelectorAll(".tm").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".tm").forEach(x=>x.classList.remove("on"));
  b.classList.add("on");
  const lat=b.dataset.t==="lat";
  document.getElementById("latbox").style.display=lat?"block":"none";
  document.getElementById("specbox").style.display=lat?"none":"block";
});
document.querySelectorAll(".hd").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".hd").forEach(x=>x.classList.remove("on"));
  b.classList.add("on");
  const k=b.dataset.h==="kwn";
  document.getElementById("hdbox").style.display=k?"block":"none";
  document.getElementById("hdbanner").style.display=k?"none":"block";
});
document.querySelectorAll(".preset").forEach(b=>b.onclick=()=>applyPreset(+b.dataset.p));
function fillTable2(st){
  window.__lastStations=st;
  const tb=document.querySelector("#sv tbody"); if(!tb||!st||!st.length)return;
  const q=(document.getElementById("search")||{}).value||"";
  const rows=st.filter(s=>!q||String(Math.round(s.md)).includes(q)||
    (s.section_type||"").includes(q)).slice(0,200);
  tb.innerHTML=rows.map(s=>`<tr><td>${s.station_no||""}</td><td>${Math.round(s.md)}</td>
  <td>${(s.inc||0).toFixed(1)}</td><td>${(s.azi||0).toFixed(1)}</td>
  <td>${(s.tvd||0).toFixed(1)}</td><td>${(s.north||0).toFixed(1)}</td>
  <td>${(s.east||0).toFixed(1)}</td><td>${(s.vs||0).toFixed(1)}</td>
  <td>${(s.dls||0).toFixed(2)}</td><td>${s.section_type||""}</td></tr>`).join("");
}

function wireCards(d){
  document.querySelectorAll("#cands .cand").forEach(el=>el.onclick=()=>{
    const r=+el.dataset.r, c=(d.candidates||[])[r-1];
    if(!c)return;
    if(c.stations)fillTable2(c.stations);
    const t=(document.querySelector(".tab.on")||{dataset:{t:"chart"}}).dataset.t;
    drawTab(t,[c]);
  });
}

const _sv=document.getElementById("search");
if(_sv)_sv.oninput=()=>window.__lastStations&&fillTable2(window.__lastStations);

const M2FT = 3.280839895;
function convInit(){
  const a = document.getElementById("c_ft"), b = document.getElementById("c_m");
  if (a) a.oninput = () => { if (a.value !== "") document.getElementById("o_m").textContent = (parseFloat(a.value) * 0.3048).toFixed(3); };
  if (b) b.oninput = () => { if (b.value !== "") document.getElementById("o_ft").textContent = (parseFloat(b.value) * M2FT).toFixed(3); };
}
document.addEventListener("DOMContentLoaded", convInit);

function toM(v, unit){ const n = parseFloat(v); return isNaN(n) ? 0 : (unit === "ft" ? n * 0.3048 : n); }
function fromM(m, unit){ return unit === "ft" ? m / 0.3048 : m; }
function unitSuffix(unit){ return unit === "ft" ? "ft" : "m"; }


var _cx=document.getElementById("convbox"),_cb=document.getElementById("convbtn");
if(_cx&&_cb){
  _cx.classList.add("collapsed");
  _cb.onclick=function(){_cx.classList.toggle("collapsed");};
}

function uVal(id,sel){const v=parseFloat(document.getElementById(id).value);
  const u=(document.getElementById(sel)||{}).value||"m";
  return isNaN(v)?0:(u==="ft"?v*0.3048:v);}

(function(){const _br=window.buildRequest;if(!_br)return;
 window.buildRequest=function(){const b=_br();
  if(b.lateral_only&&b.lateral_only.enabled){
   b.lateral_only.lateral_length=uVal("latlen","u_latlen");
   b.lateral_only.target_tvd=uVal("ltvd","u_ltvd");}
  return b;};})();
