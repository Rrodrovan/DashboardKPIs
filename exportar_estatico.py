"""Genera una versión ESTÁTICA del dashboard para GitHub Pages (docs/index.html).

GitHub Pages solo sirve archivos estáticos, así que no puede ejecutar app.py (Dash necesita un
servidor Python). Este script calcula los mismos KPIs con kpis.py, reutiliza las mismas gráficas
de app.py y las incrusta en una sola página HTML con selector de sprint y pestañas.

Uso:  python exportar_estatico.py      ->  docs/index.html
"""
import html
import json
from pathlib import Path

import plotly.offline as plotly_offline

import app  # reutiliza las figuras y constantes del dashboard Dash
from kpis import PUNTAJE, calcular_series, cargar_config, resumen_por_area

CARPETA_SALIDA = Path(__file__).parent / "docs"
RUTA_CSS = Path(__file__).parent / "assets" / "estilo.css"


def _fig(fig) -> dict:
    return json.loads(fig.to_json())


def _tarjeta_html(k: dict, fila, fila_prev) -> str:
    estado = fila["estado"]
    delta = ""
    if fila_prev is not None:
        d = fila["valor"] - fila_prev["valor"]
        mejora = bool((d > 0) == (k["direccion"] == "mayor")) if d else None
        flecha = "▲" if d > 0 else "▼" if d < 0 else "＝"
        clase = "delta-bien" if mejora else "delta-mal" if mejora is False else "delta-igual"
        delta = f'<span class="{clase}">{flecha} {abs(d):,.1f} vs sprint anterior</span>'
    simbolo = "≥" if k["direccion"] == "mayor" else "≤"
    e = html.escape
    return (
        f'<div class="tarjeta" style="border-left-color:{app.COLORES[estado]}">'
        f'<div class="tarjeta-area">{e(k.get("subcaracteristica") or k["area"])}</div>'
        f'<div class="tarjeta-nombre">{e(k["nombre"])}</div>'
        f'<div class="tarjeta-valor">{e(app.fmt(fila["valor"], k["unidad"]))}</div>'
        f'<div><span class="pill" style="background:{app.COLORES[estado]}">{app.ETIQUETA[estado]}</span>'
        f'<span class="meta">Meta {simbolo} {k["meta"]}</span></div>'
        f'<div class="tarjeta-delta">{delta}</div>'
        f'<div class="tarjeta-formula">{e(k["formula"])}</div></div>'
    )


def _conteo_html(series_sprint) -> str:
    c = series_sprint["estado"].value_counts()
    items = "".join(
        f'<div class="conteo-item" style="color:{app.COLORES[e]}"><b>{int(c.get(e, 0))}</b> {app.ETIQUETA[e]}</div>'
        for e in ("verde", "amarillo", "rojo")
    )
    indice = series_sprint["estado"].map(PUNTAJE).mean()
    return f'<div class="conteo">{items}<div class="conteo-item"><b>{indice:.0f}</b> / 100 índice global</div></div>'


def construir_datos() -> dict:
    config = cargar_config()
    sprints = app.SPRINTS
    datos = {"proyecto": config["proyecto"], "sprints": sprints, "grupos": {},
             "etiquetas": {sp: f"{sp} · {app.INFO_SPRINT[sp]['nombre']}" for sp in sprints}}
    for grupo, titulo in app.GRUPOS.items():
        kpis = [k for k in config["kpis"] if k["grupo"] == grupo]
        series = calcular_series(app.DATOS, kpis)
        por_sprint = {}
        for i, sprint in enumerate(sprints):
            actual = series[series["sprint"] == sprint].set_index("id")
            previo = series[series["sprint"] == sprints[i - 1]].set_index("id") if i > 0 else None
            info = app.INFO_SPRINT[sprint]
            por_sprint[sprint] = {
                "info": (f'<div class="sprint-info"><div class="sprint-fecha">{sprint} · cierre {app.FECHA_FIN[sprint]}</div>'
                         f'<h2 class="sprint-nombre">{html.escape(info["nombre"])}</h2>'
                         f'<p><b>{app.TITULO_CONCLUSION[grupo]}:</b> {html.escape(info[app.CLAVE_CONCLUSION[grupo]])}</p></div>'),
                "conteo": _conteo_html(actual),
                "tarjetas": "".join(_tarjeta_html(k, actual.loc[k["id"]], previo.loc[k["id"]] if previo is not None else None)
                                    for k in kpis),
                "areas": _fig(app.grafico_areas(resumen_por_area(series, sprint, grupo), grupo)),
                "velocidad": _fig(app.grafico_velocidad(sprint)) if grupo == "proceso" else None,
            }
        datos["grupos"][grupo] = {
            "titulo": titulo,
            "sprints": por_sprint,
            "tendencias": [
                {"id": k["id"], "etiqueta": f"{k['area']} — {k['nombre']}", "fig": _fig(app.figura_tendencia(k["id"], config))}
                for k in kpis
            ],
        }
    return datos


PLANTILLA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dashboard de KPIs — Proceso de desarrollo de software</title>
<style>
__CSS__
.tabs { display: flex; gap: 4px; border-bottom: 2px solid #e2e8f0; margin-bottom: 8px; }
.tab { background: none; border: none; padding: 10px 18px; cursor: pointer; font-size: 15px; color: #4a5568; border-bottom: 3px solid transparent; }
.tab.activa { color: #2b6cb0; border-bottom-color: #2b6cb0; font-weight: 600; }
select { font-size: 14px; padding: 6px 8px; border: 1px solid #cbd5e0; border-radius: 6px; background: white; }
.nota { font-size: 12px; color: #718096; margin-top: 32px; }
</style>
<script src="https://cdn.plot.ly/plotly-__PLOTLYJS__.min.js" charset="utf-8"></script>
</head>
<body>
<div class="pagina">
  <header class="encabezado">
    <div>
      <h1>Dashboard de KPIs — Proceso de desarrollo de software</h1>
      <div class="sub" id="sub"></div>
    </div>
    <div class="sel-sprint"><label for="sel-sprint">Sprint</label><br><select id="sel-sprint"></select></div>
  </header>
  <nav class="tabs" id="tabs"></nav>
  <main id="contenido"></main>
  <p class="nota">Versión estática generada con <code>exportar_estatico.py</code>. La versión interactiva completa
  (con edición de metas y umbrales) se ejecuta con <code>python app.py</code>. Datos simulados.</p>
</div>
<script>
const DATOS = __DATOS__;
const sel = document.getElementById("sel-sprint");
const tabs = document.getElementById("tabs");
const cont = document.getElementById("contenido");
let grupo = Object.keys(DATOS.grupos)[0];

document.getElementById("sub").textContent = "Proyecto: " + DATOS.proyecto + " · datos simulados por sprint";
DATOS.sprints.forEach(s => sel.add(new Option(DATOS.etiquetas[s], s)));
sel.value = DATOS.sprints[DATOS.sprints.length - 1];

Object.entries(DATOS.grupos).forEach(([g, info]) => {
  const b = document.createElement("button");
  b.className = "tab"; b.textContent = g === "proceso" ? "Proceso de software" : "Calidad ISO/IEC 25010";
  b.onclick = () => { grupo = g; render(); };
  b.dataset.grupo = g; tabs.appendChild(b);
});

function dibujar(id, fig) {
  Plotly.newPlot(id, fig.data, fig.layout, {responsive: true, displaylogo: false});
}

function render() {
  const sprint = sel.value, info = DATOS.grupos[grupo], d = info.sprints[sprint];
  tabs.querySelectorAll(".tab").forEach(b => b.classList.toggle("activa", b.dataset.grupo === grupo));
  cont.innerHTML = d.info +
    "<h2>" + info.titulo + "</h2>" + d.conteo +
    '<div class="fila-graficos"><div class="panel" id="g-areas"></div>' +
    (d.velocidad ? '<div class="panel" id="g-vel"></div>' : "") + "</div>" +
    "<h3>Indicadores del sprint " + sprint + "</h3><div class=\\"grid\\">" + d.tarjetas + "</div>" +
    "<h3>Tendencia de un indicador</h3><select id='sel-kpi' class='selector'></select>" +
    '<div class="panel" id="g-tend"></div>';
  dibujar("g-areas", d.areas);
  if (d.velocidad) dibujar("g-vel", d.velocidad);
  const selK = document.getElementById("sel-kpi");
  info.tendencias.forEach((t, i) => selK.add(new Option(t.etiqueta, i)));
  selK.onchange = () => dibujar("g-tend", info.tendencias[selK.value].fig);
  selK.onchange();
}

sel.onchange = render;
render();
</script>
</body>
</html>
"""


def exportar() -> Path:
    CARPETA_SALIDA.mkdir(exist_ok=True)
    pagina = (PLANTILLA
              .replace("__CSS__", RUTA_CSS.read_text(encoding="utf-8"))
              .replace("__PLOTLYJS__", plotly_offline.get_plotlyjs_version())
              .replace("__DATOS__", json.dumps(construir_datos(), ensure_ascii=False)))
    destino = CARPETA_SALIDA / "index.html"
    destino.write_text(pagina, encoding="utf-8")
    (CARPETA_SALIDA / ".nojekyll").write_text("", encoding="utf-8")  # GitHub Pages: servir tal cual
    return destino


if __name__ == "__main__":
    print(f"Dashboard estático generado en {exportar()}")
