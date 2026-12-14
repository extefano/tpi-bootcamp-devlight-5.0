const $=s=>document.querySelector(s), NS="http://www.w3.org/2000/svg", tip=$("#tip");
const fmt=n=>n.toLocaleString("es-AR");
const el=(t,a,p)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.append(e);return e};
const showTip=(e,t)=>{tip.style.display="block";tip.innerHTML=t;tip.style.left=e.clientX+12+"px";tip.style.top=e.clientY+12+"px"};
const hide=()=>tip.style.display="none";

// KPIs
const totV=MENSUAL.reduce((s,m)=>s+m[2],0), totP=MENSUAL.reduce((s,m)=>s+m[1],0);
const pico=MENSUAL.reduce((a,b)=>b[2]>a[2]?b:a);
$("#kpis").innerHTML=[["Ventas totales","R$ "+fmt(totV)],["Pedidos",fmt(totP)],["Ticket medio","R$ "+fmt(Math.round(totV/totP))],["Mes pico",pico[0]+" (R$ "+fmt(pico[2])+")"]]
 .map(([l,v])=>`<div class="kpi"><b>${v}</b><span>${l}</span></div>`).join("");

// Línea
function linea(idx){
  const W=900,H=340,m={l:70,r:20,t:15,b:40}, box=$("#linea"); box.innerHTML="";
  const s=el("svg",{viewBox:`0 0 ${W} ${H}`},box), max=Math.max(...MENSUAL.map(d=>d[idx]))*1.08;
  const x=i=>m.l+i*(W-m.l-m.r)/(MENSUAL.length-1), y=v=>H-m.b-v/max*(H-m.t-m.b);
  for(let k=0;k<=4;k++){const v=max*k/4,yy=y(v);
    el("line",{x1:m.l,x2:W-m.r,y1:yy,y2:yy,stroke:"#e6e8ef"},s);
    el("text",{x:m.l-8,y:yy+4,"text-anchor":"end","font-size":11,fill:"#6b7385"},s).textContent=v>=1e6?(v/1e6).toFixed(1)+"M":Math.round(v/1000)+"k";}
  MENSUAL.forEach((d,i)=>{if(i%2==0)el("text",{x:x(i),y:H-14,"text-anchor":"middle","font-size":11,fill:"#6b7385"},s).textContent=d[0]});
  const pts=MENSUAL.map((d,i)=>[x(i),y(d[idx])]);
  el("path",{d:"M"+pts.map(p=>p.join(",")).join("L")+`L${x(MENSUAL.length-1)},${H-m.b}L${m.l},${H-m.b}Z`,fill:"#4f46e522"},s);
  el("path",{d:"M"+pts.map(p=>p.join(",")).join("L"),fill:"none",stroke:"#4f46e5","stroke-width":2.5},s);
  pts.forEach((p,i)=>{const c=el("circle",{cx:p[0],cy:p[1],r:4,fill:"#4f46e5",stroke:"#fff","stroke-width":2},s);
    const h=el("circle",{cx:p[0],cy:p[1],r:14,fill:"transparent"},s);
    h.onmousemove=e=>showTip(e,`<b>${MENSUAL[i][0]}</b><br>${idx==2?"R$ ":""}${fmt(MENSUAL[i][idx])}`);h.onmouseleave=hide;});
}
document.querySelectorAll(".tabs button").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".tabs button").forEach(x=>x.classList.remove("on"));b.classList.add("on");linea(+b.dataset.m)});
linea(2);

// Barras horizontales
(function(){
  const W=900,rh=34,H=CATEGORIAS.length*rh+10,l=190,box=$("#barras"),max=CATEGORIAS[0][1];
  const s=el("svg",{viewBox:`0 0 ${W} ${H}`},box);
  CATEGORIAS.forEach(([c,v],i)=>{const y=i*rh+5,w=v/max*(W-l-110);
    el("text",{x:l-10,y:y+19,"text-anchor":"end","font-size":13,fill:"#1d2433"},s).textContent=c.replace(/_/g," ");
    const r=el("rect",{x:l,y,width:w,height:24,rx:5,fill:"#10b981"},s);
    el("text",{x:l+w+8,y:y+17,"font-size":12,fill:"#6b7385"},s).textContent="R$ "+fmt(v);
    r.onmousemove=e=>showTip(e,`<b>${c}</b><br>R$ ${fmt(v)}`);r.onmouseleave=hide;});
})();
