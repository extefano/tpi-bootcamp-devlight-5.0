const celda = t => {
  if (!t) return null;
  const [media, desvio, parcelas] = t.split(",").map(Number);
  return { media, desvio, parcelas };
};
const cultivares = DATOS.trim().split("\n").map(linea => {
  const [nombre, h7, h8, c7, c8] = linea.split("|");
  return { nombre, h: { 7: celda(h7), 8: celda(h8) }, c: { 7: celda(c7), 8: celda(c8) } };
});

const $ = id => document.getElementById(id);
const VARIABLES = { h: { nombre: "Altura del canopeo", unidad: "cm" }, c: { nombre: "Cobertura del canopeo", unidad: "%" } };
const ANIO = { 7: "2017", 8: "2018" };
const fmt = n => n.toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const dif = n => (n > 0 ? "+" : "") + fmt(n);

function opcionesOrden() {
  const comparar = $("temporada").value === "ambas";
  const previo = $("orden").value;
  const opciones = comparar
    ? [["d7", "Mayor valor 2017"], ["d8", "Mayor valor 2018"], ["sube", "Mayor suba 2017 → 2018"], ["baja", "Mayor caída 2017 → 2018"], ["az", "Nombre (A–Z)"]]
    : [["desc", "Mayor a menor"], ["asc", "Menor a mayor"], ["az", "Nombre (A–Z)"]];
  $("orden").replaceChildren(...opciones.map(([v, t]) => new Option(t, v)));
  if (opciones.some(o => o[0] === previo)) $("orden").value = previo;
}

function seleccionar() {
  const v = $("variable").value, temp = $("temporada").value, orden = $("orden").value;
  const minimo = Math.max(1, Number($("minimo").value) || 1);
  const anios = temp === "ambas" ? [7, 8] : [Number(temp)];
  // En modo comparación solo entran cultivares con ambas temporadas.
  const todos = cultivares
    .filter(c => anios.every(a => c[v][a] && c[v][a].parcelas >= minimo))
    .map(c => ({ nombre: c.nombre, s: c[v], delta: anios.length === 2 ? c[v][8].media - c[v][7].media : null }));
  const clave = {
    d7: f => -f.s[7].media, d8: f => -f.s[8].media,
    sube: f => -f.delta, baja: f => f.delta,
    desc: f => -f.s[anios[0]].media, asc: f => f.s[anios[0]].media, az: () => 0
  }[orden];
  todos.sort((a, b) => clave(a) - clave(b) || a.nombre.localeCompare(b.nombre, "es", { numeric: true }));
  todos.forEach((f, i) => f.puesto = i + 1);
  // La búsqueda conserva el puesto dentro del ranking completo.
  const q = $("buscar").value.trim().toLowerCase();
  const encontrados = q ? todos.filter(f => f.nombre.toLowerCase().includes(q)) : todos;
  const n = Number($("cantidad").value);
  return { v, anios, total: todos.length, filas: n ? encontrados.slice(0, n) : encontrados };
}

function svg(tag, attrs = {}, padre) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (padre) padre.appendChild(e);
  return e;
}

function paso(rango) {
  const bruto = rango / 6, base = 10 ** Math.floor(Math.log10(bruto));
  return [1, 2, 5, 10].map(m => m * base).find(p => p >= bruto);
}

function dibujar({ v, anios, filas }) {
  const caja = $("grafico");
  caja.replaceChildren();
  $("vacio").hidden = filas.length > 0;
  if (!filas.length) return;

  const conDesvio = $("dispersion").checked;
  const ancho = caja.clientWidth, izq = ancho < 520 ? 100 : 140, der = anios.length === 2 ? 62 : 56;
  const alto = 26, arriba = 26, total = arriba + filas.length * alto + 28;
  const extremos = filas.flatMap(f => anios.flatMap(a => {
    const { media, desvio } = f.s[a];
    return conDesvio ? [media - desvio, media + desvio] : [media];
  }));
  let min = Math.min(...extremos), max = Math.max(...extremos);
  const p = paso(Math.max(max - min, 1));
  min = Math.max(0, Math.floor((min - p * .2) / p) * p);
  max = Math.ceil((max + p * .2) / p) * p;
  if (v === "c") max = Math.min(max, 100);
  const x = n => izq + (Math.min(Math.max(n, min), max) - min) / (max - min) * (ancho - izq - der);

  const raiz = svg("svg", { viewBox: `0 0 ${ancho} ${total}`, height: total, role: "img", "aria-label": `Ranking por ${VARIABLES[v].nombre}` }, caja);
  for (let t = min; t <= max + p / 1000; t += p) {
    svg("line", { class: "grilla", x1: x(t), x2: x(t), y1: arriba - 6, y2: total - 24 }, raiz);
    for (const y of [12, total - 8])
      svg("text", { class: "eje", x: x(t), y, "text-anchor": "middle" }, raiz).textContent = +t.toFixed(2);
  }
  if (anios.length === 2) svg("text", { class: "eje", x: ancho, y: 12, "text-anchor": "end" }, raiz).textContent = "Δ " + VARIABLES[v].unidad;
  else svg("text", { class: "eje", x: ancho, y: 12, "text-anchor": "end" }, raiz).textContent = VARIABLES[v].unidad;

  filas.forEach((f, i) => {
    const cy = arriba + i * alto + alto / 2;
    const fondo = svg("rect", { class: "fila", x: 0, y: cy - alto / 2, width: ancho, height: alto, rx: 4, tabindex: 0, "aria-label": resumen(f, v, anios) }, raiz);
    const g = svg("g", { class: "capa" }, raiz);
    svg("text", { x: izq - 12, y: cy + 4, "text-anchor": "end" }, g).textContent = `${f.puesto}. ${f.nombre}`;
    if (anios.length === 2) svg("line", { class: "union", x1: x(f.s[7].media), x2: x(f.s[8].media), y1: cy, y2: cy }, g);
    anios.forEach((a, j) => {
      const { media, desvio } = f.s[a], color = `var(--s${a})`;
      const dy = anios.length === 2 ? (j ? 3 : -3) : 0;
      if (conDesvio) svg("line", { class: "desvio", x1: x(media - desvio), x2: x(media + desvio), y1: cy + dy, y2: cy + dy, style: `stroke:${color}` }, g);
      svg("circle", { class: "punto", cx: x(media), cy, r: 6, style: `fill:${color}` }, g);
    });
    svg("text", { class: "valor", x: ancho, y: cy + 4, "text-anchor": "end" }, g).textContent =
      anios.length === 2 ? dif(f.delta) : fmt(f.s[anios[0]].media);

    fondo.addEventListener("pointermove", e => mostrar(f, v, anios, e.clientX, e.clientY));
    fondo.addEventListener("focus", () => { const r = fondo.getBoundingClientRect(); mostrar(f, v, anios, r.left + izq, r.bottom); });
    fondo.addEventListener("pointerleave", ocultar);
    fondo.addEventListener("blur", ocultar);
  });
}

function resumen(f, v, anios) {
  return `${f.puesto}. ${f.nombre}: ` + anios.map(a => `${ANIO[a]} ${fmt(f.s[a].media)} ${VARIABLES[v].unidad}`).join(", ");
}

function mostrar(f, v, anios, px, py) {
  const t = $("tooltip"), u = VARIABLES[v].unidad;
  const titulo = document.createElement("b");
  titulo.textContent = `${f.puesto}. ${f.nombre}`;
  t.replaceChildren(titulo);
  for (const a of anios) {
    const { media, desvio, parcelas } = f.s[a];
    const d = document.createElement("div");
    d.innerHTML = `<i style="background:var(--s${a})"></i>${ANIO[a]}: <strong>${fmt(media)} ${u}</strong> ± ${fmt(desvio)} · ${parcelas} parc.`;
    t.appendChild(d);
  }
  if (f.delta !== null) {
    const d = document.createElement("div");
    d.textContent = `Diferencia: ${dif(f.delta)} ${v === "c" ? "puntos" : u}`;
    t.appendChild(d);
  }
  t.hidden = false;
  const { width, height } = t.getBoundingClientRect();
  t.style.left = Math.max(8, Math.min(px + 14, innerWidth - width - 8)) + "px";
  t.style.top = (py + 14 + height > innerHeight ? py - height - 10 : py + 14) + "px";
}
const ocultar = () => $("tooltip").hidden = true;

function columnas({ v, anios, filas }) {
  const u = VARIABLES[v].unidad;
  const cab = ["Puesto", "Cultivar", ...anios.flatMap(a => [`${ANIO[a]} (${u})`, `Desvío ${ANIO[a]}`, `Parcelas ${ANIO[a]}`])];
  if (anios.length === 2) cab.push("Diferencia");
  const cuerpo = filas.map(f => [f.puesto, f.nombre, ...anios.flatMap(a => [f.s[a].media, f.s[a].desvio, f.s[a].parcelas]),
    ...(anios.length === 2 ? [+f.delta.toFixed(1)] : [])]);
  return [cab, ...cuerpo];
}

function tabla(sel) {
  const [cab, ...cuerpo] = columnas(sel);
  const t = $("tabla");
  t.replaceChildren();
  const fila = (valores, tag, padre) => {
    const tr = padre.appendChild(document.createElement("tr"));
    valores.forEach(x => tr.appendChild(document.createElement(tag)).textContent = typeof x === "number" ? x.toLocaleString("es-AR") : x);
  };
  fila(cab, "th", t.createTHead());
  const b = t.createTBody();
  cuerpo.forEach(f => fila(f, "td", b));
}

function actualizar() {
  ocultar();
  const sel = seleccionar();
  $("subtitulo").textContent = `TERRA-REF · ${VARIABLES[sel.v].nombre} (${VARIABLES[sel.v].unidad}) por cultivar · mostrando ${sel.filas.length} de ${sel.total} que cumplen los filtros`;
  $("leyenda").replaceChildren(...sel.anios.map(a => {
    const s = document.createElement("span");
    s.textContent = "Temporada " + ANIO[a];
    s.style.setProperty("--c", `var(--s${a})`);
    return s;
  }));
  dibujar(sel);
  tabla(sel);
}

$("temporada").addEventListener("change", () => { opcionesOrden(); actualizar(); });
["variable", "orden", "cantidad", "dispersion"].forEach(id => $(id).addEventListener("change", actualizar));
["minimo", "buscar"].forEach(id => $(id).addEventListener("input", actualizar));
$("csv").addEventListener("click", () => {
  const texto = columnas(seleccionar()).map(f => f.map(x => `"${String(x).replaceAll('"', '""')}"`).join(",")).join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["﻿" + texto], { type: "text/csv;charset=utf-8" }));
  a.download = "ranking-cultivares.csv";
  a.click();
  URL.revokeObjectURL(a.href);
});
addEventListener("resize", actualizar);
addEventListener("scroll", ocultar);

opcionesOrden();
actualizar();
