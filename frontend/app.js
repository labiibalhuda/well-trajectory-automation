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
    window.__lastResponse=d;
    renderCards(d); wireCards(d);
    window.__lastCands=d.candidates;
    draw3d(d.candidates);
    fillTable2(d.candidates&&d.candidates[0]&&d.candidates[0].stations);
  }finally{btn.disabled=false;btn.textContent="Generate Top 3 Trajectories";}
};
function draw3d(cands){
  const colors=["#C85A32","#2A6F68","#C98A2C"];
  const traces=(cands||[]).map((c,i)=>({
    x:(c.stations||[]).map(s=>displayLength(s.north)), y:(c.stations||[]).map(s=>displayLength(s.east)),
    z:(c.stations||[]).map(s=>-displayLength(s.tvd)), mode:"lines", type:"scatter3d",
    name:"Cand "+(i+1), line:{width:6,color:colors[i]}}));
  if(!traces.length||typeof Plotly==="undefined") return;
  Plotly.newPlot("chart", traces, {margin:{l:0,r:0,t:30,b:0}, scene:{
    xaxis:{title:"North ("+lengthUnit()+")"}, yaxis:{title:"East ("+lengthUnit()+")"}, zaxis:{title:"-TVD ("+lengthUnit()+")"}}}, {responsive:true});
}
document.querySelectorAll(".preset").forEach(b=>b.onclick=()=>{
  tvd.value=b.dataset.tvd; lat.value=b.dataset.lat; dls.value=b.dataset.dls;
  document.getElementById("go").click();
});
function drawTab(kind,c){
  if(typeof Plotly==="undefined"||!c||!c.length)return;
  const k=["#C85A32","#2A6F68","#C98A2C"],el=document.getElementById("chart");
  if(kind==="chart"){
    Plotly.newPlot(el,c.map((x,i)=>({x:x.stations.map(s=>displayLength(s.north)),y:x.stations.map(s=>displayLength(s.east)),
      z:x.stations.map(s=>-displayLength(s.tvd)),mode:"lines",type:"scatter3d",name:"C"+(i+1),
      line:{width:6,color:k[i]}})),{margin:{l:0,r:0,t:30,b:0},scene:{xaxis:{title:"North"},
      yaxis:{title:"East ("+lengthUnit()+")"},zaxis:{title:"-TVD ("+lengthUnit()+")"}}},{responsive:true});return;
  }
  const m={vs:["tvd","vs","TVD","VS"],plan:["north","east","North","East"],dls:["md","dls","MD","DLS"]};
  const [a,b,x,y]=m[kind]||m.vs;
  Plotly.newPlot(el,c.map((x2,i)=>({x:x2.stations.map(s=>kind==="dls"?displayLength(s[a]):displayLength(s[a])),
    y:x2.stations.map(s=>kind==="dls"?displayDls(s[b]):displayLength(s[b])),
    mode:"lines",type:"scatter",name:"C"+(i+1),line:{color:k[i],width:2}})),
    {margin:{l:50,r:20,t:30,b:40},title:kind.toUpperCase(),
      xaxis:{title:x+" ("+lengthUnit()+")"},yaxis:{title:y+" ("+(kind==="dls"?dlsUnit():lengthUnit())+")"}},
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
 2:{tmode:"spec",targets:[[700,0,2000],[850,0,2000],[1000,0,2000]],dls:2.5,kop:200},
 3:{tmode:"lat",latlen:500,ltvd:1200,dip:95,dls:4,kop:120}};
function applyPreset(n){
  const p=PRESETS[n]; if(!p)return;
  setDisplayUnit("m");
  dls.value=p.dls; kop.value=p.kop;
  if(p.tmode==="lat"){
    document.querySelector('.tm[data-t="lat"]').click();
    latlen.value=p.latlen; ltvd.value=p.ltvd; dip.value=p.dip;
  } else if(p.tmode==="spec"){
    document.querySelector('.tm[data-t="spec"]').click();
    const box=document.getElementById("specbox");
    [...box.querySelectorAll(".tgt")].slice(1).forEach(el=>el.remove());
    const values=p.targets||[];
    values.forEach((target,index)=>{
      if(index>0) document.getElementById("addtgt").click();
      const el=box.querySelectorAll(".tgt")[index];
      if(!el)return;
      el.querySelector(".tn").value=target[0];
      el.querySelector(".te").value=target[1];
      el.querySelector(".tt").value=target[2];
      el.querySelectorAll(".tu").forEach(select=>select.value="m");
    });
  }
}
function valueInMetres(input, unitSelect){
  const value = Number(input.value);
  if (!Number.isFinite(value)) return null;
  return unitSelect && unitSelect.value === "ft" ? value * 0.3048 : value;
}
function buildTargets(){
  const tol = valueInMetres(document.getElementById("tol"), document.getElementById("u_tol")) ?? 5;
  return [...document.querySelectorAll("#specbox .tgt")].map((el, index)=>{
    const units = el.querySelectorAll(".tu");
    return {
      name: el.querySelector("legend")?.textContent || `Target ${index+1}`,
      location:{mode:"NE",
        north:valueInMetres(el.querySelector(".tn"), units[0]),
        east:valueInMetres(el.querySelector(".te"), units[1])},
      tvd:valueInMetres(el.querySelector(".tt"), units[2]),
      inclination:el.querySelector(".ti").value===""?null:Number(el.querySelector(".ti").value),
      azimuth:el.querySelector(".ta").value===""?null:Number(el.querySelector(".ta").value),
      tolerance_radius:tol
    };
  });
}
function buildRequest(){
  const lm=document.getElementById("llbox").style.display!=="none";
  const om=document.querySelector(".tm.on").dataset.t==="lat";
  const hk=document.querySelector(".hd.on").dataset.h==="kwn";
  const dlsFactor = document.getElementById("u_dls").value === "deg/100ft" ? (30/30.48) : 1;
  const surface = lm
    ? {mode:"LATLON",latitude:Number(lat_in.value),longitude:Number(lon_in.value)}
    : {mode:"NE",north:valueInMetres(north_in,document.getElementById("u_north")),
       east:valueInMetres(east_in,document.getElementById("u_east"))};
  return {well_name:document.getElementById("well").value||"Well-01",
    surface,
    lateral_only:{enabled:om,
      lateral_length:om?valueInMetres(latlen,document.getElementById("u_latlen")):null,
      target_tvd:om?valueInMetres(ltvd,document.getElementById("u_ltvd")):null,
      reservoir_dip_inc:om?Number(dip.value):90,
      target_azimuth:om&&lazi.value!==""?Number(lazi.value):null},
    targets:om?[]:buildTargets(),
    constraints:{unit_system:"metric",
      rkb_elevation:valueInMetres(rkb,document.getElementById("u_rkb")) ?? 0,
      min_kop:valueInMetres(kop,document.getElementById("u_kop")) ?? 150,
      max_dls:Number(dls.value)*dlsFactor,
      min_bur:Number(minbur.value)*((document.getElementById("u_minbur").value==="deg/100ft")?(30/30.48):1),
      station_interval:30,hd_mode:hk?"KNOWN":"UNKNOWN",
      known_hd_to_heel:hk?valueInMetres(hdin,document.getElementById("u_hdin")):null,
      simulation_budget:Number(runs.value)||500}};
}
function validate(){
  const err=document.getElementById("err");
  const specified=document.querySelector(".tm.on").dataset.t==="spec";
  const targets=specified?buildTargets():[];
  const minKop=valueInMetres(kop,document.getElementById("u_kop")) ?? 0;
  let message="";
  if(specified){
    if(!targets.length) message="Add at least one target.";
    else if(targets.some(t=>t.north===null||t.east===null||t.tvd===null||t.tvd<=0))
      message="Every target needs valid Northing, Easting and positive TVD values.";
    else if(targets.some((t,i)=>i>0 && t.tvd<targets[i-1].tvd))
      message="Targets must be entered in drilling order (increasing TVD).";
    else if(targets.some(t=>minKop>=t.tvd))
      message="Minimum KOP must be shallower than the target TVD.";
  } else {
    const targetTvd=valueInMetres(ltvd,document.getElementById("u_ltvd"));
    if(targetTvd===null||targetTvd<=minKop)
      message="Minimum KOP must be shallower than the positive target TVD.";
  }
  if(err)err.textContent=message;
  return !message;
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
    <span><b>KOP</b> ${displayLength(p.kop).toFixed(1)} ${lengthUnit()}</span>
    <span><b>BUR</b> ${displayDls(p.bur).toFixed(2)} ${dlsUnit()}</span>
    <span><b>TD</b> ${displayLength(p.td).toFixed(1)} ${lengthUnit()}</span>
    <span><b>HD to Heel</b> ${displayLength(p.hd_to_heel).toFixed(1)} ${lengthUnit()}</span>
    <span><b>Max DLS</b> ${displayDls(p.max_dls).toFixed(2)} ${dlsUnit()}</span>
    <span data-count="${Math.round(p.hold_inclination||0)}"><b>Hold Inc</b> ${Math.round(p.hold_inclination||0)}°</span></div>
    <p class="target-status">${c.within_tolerance ? "Target(s) within tolerance" : "Target miss: "+displayLength(c.hit_error_m||0).toFixed(1)+" "+lengthUnit()+" from final target"}</p>
    <div class="ex"><a href="${(c.export_urls||{}).csv||"#"}" download>CSV</a>
    <a href="${(c.export_urls||{}).md||"#"}" download>MD</a>
    <a href="${(c.export_urls||{}).html||"#"}" target="_blank">HTML</a></div></div>`;
  }).join("");
}
document.getElementById("addtgt").onclick=()=>{
  const box=document.getElementById("specbox");
  const template=box.querySelector(".tgt");
  const n=box.querySelectorAll(".tgt").length;
  const d=template.cloneNode(true);
  d.dataset.i=n;
  d.querySelector("legend").textContent="Target "+(n+1);
  d.querySelectorAll("input").forEach(input=>{input.value="";});
  d.querySelectorAll(".tu").forEach(select=>{select.value=window.__displayUnit||"m";});
  d.querySelector(".rmtgt").onclick=()=>d.remove();
  box.insertBefore(d,document.getElementById("addtgt"));
};
document.querySelectorAll(".rmtgt").forEach(button=>button.onclick=()=>{
  const targets=document.querySelectorAll("#specbox .tgt");
  if(targets.length>1)button.closest(".tgt").remove();
});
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
  tb.innerHTML=rows.map(s=>`<tr><td>${s.station_no||""}</td><td>${displayLength(s.md).toFixed(1)}</td>
  <td>${(s.inc||0).toFixed(1)}</td><td>${(s.azi||0).toFixed(1)}</td>
  <td>${displayLength(s.tvd).toFixed(1)}</td><td>${displayLength(s.north).toFixed(1)}</td>
  <td>${displayLength(s.east).toFixed(1)}</td><td>${displayLength(s.vs).toFixed(1)}</td>
  <td>${displayDls(s.dls).toFixed(2)}</td><td>${s.section_type||""}</td></tr>`).join("");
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

;
