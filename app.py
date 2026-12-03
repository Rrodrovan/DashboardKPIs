"""Dashboard de KPIs del proceso de desarrollo de software y de calidad ISO/IEC 25010.

Ejecutar:  python app.py   (o botón Run en PyCharm)  ->  http://127.0.0.1:8050
"""
import copy

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dash_table, dcc, html, no_update

from datos import cargar_datos
from exportar_powerbi import exportar as exportar_powerbi
from kpis import PUNTAJE, calcular_series, cargar_config, cargar_proyecto, guardar_config, resumen_por_area

COLORES = {"verde": "#1f9d55", "amarillo": "#d4a017", "rojo": "#d64545"}
ETIQUETA = {"verde": "Cumple", "amarillo": "En alerta", "rojo": "Crítico"}
GRUPOS = {"proceso": "Proceso de ingeniería de software", "iso25010": "Calidad del producto — ISO/IEC 25010"}

DATOS = cargar_datos()
SPRINTS = list(DATOS["sprint"])
CONFIG_INICIAL = cargar_config()
INFO_SPRINT = {x["sprint"]: x for x in cargar_proyecto()["sprints"]}  # nombre y conclusión de cada sprint
FECHA_FIN = dict(zip(DATOS["sprint"], DATOS["fecha_fin"]))
OPCIONES_SPRINT = [{"label": f"{sp} · {INFO_SPRINT[sp]['nombre']}", "value": sp} for sp in SPRINTS]
exportar_powerbi(CONFIG_INICIAL)  # tablas en data/powerbi/ para Power BI

app = Dash(__name__, title="Dashboard de KPIs", suppress_callback_exceptions=True)


# ---------------------------------------------------------------- componentes
def fmt(valor, unidad):
    texto = f"{valor:,.0f}" if float(valor).is_integer() else f"{valor:,.1f}"
    return f"{texto} {unidad}" if unidad not in ("%",) else f"{texto}%"


def tarjeta(k, fila, fila_prev):
    estado = fila["estado"]
    delta = ""
    if fila_prev is not None:
        d = fila["valor"] - fila_prev["valor"]
        mejora = bool((d > 0) == (k["direccion"] == "mayor")) if d else None
        flecha = "▲" if d > 0 else "▼" if d < 0 else "＝"
        clase = "delta-bien" if mejora else "delta-mal" if mejora is False else "delta-igual"
        delta = html.Span(f"{flecha} {abs(d):,.1f} vs sprint anterior", className=clase)
    simbolo = "≥" if k["direccion"] == "mayor" else "≤"
    return html.Div(className="tarjeta", style={"borderLeftColor": COLORES[estado]}, children=[
        html.Div(k.get("subcaracteristica") or k["area"], className="tarjeta-area"),
        html.Div(k["nombre"], className="tarjeta-nombre"),
        html.Div(fmt(fila["valor"], k["unidad"]), className="tarjeta-valor"),
        html.Div([html.Span(ETIQUETA[estado], className="pill", style={"background": COLORES[estado]}),
                  html.Span(f"Meta {simbolo} {k['meta']}", className="meta")]),
        html.Div(delta, className="tarjeta-delta"),
        html.Div(k["formula"], className="tarjeta-formula"),
    ])


def conteo_estados(series_sprint):
    c = series_sprint["estado"].value_counts()
    return html.Div(className="conteo", children=[
        html.Div([html.B(int(c.get(e, 0))), f" {ETIQUETA[e]}"], className="conteo-item",
                 style={"color": COLORES[e]}) for e in ("verde", "amarillo", "rojo")
    ] + [html.Div([html.B(f"{series_sprint['estado'].map(PUNTAJE).mean():.0f}"), " / 100 índice global"],
                  className="conteo-item")])


def grafico_areas(resumen, grupo):
    if grupo == "iso25010":
        theta = list(resumen["area"]) + [resumen["area"].iloc[0]]
        r = list(resumen["cumplimiento"]) + [resumen["cumplimiento"].iloc[0]]
        fig = go.Figure(go.Scatterpolar(r=r, theta=theta, fill="toself", line_color="#2b6cb0",
                                        hovertemplate="%{theta}: %{r:.0f}/100<extra></extra>"))
        fig.update_layout(polar={"domain": {"x": [0.12, 0.88]},
                                 "radialaxis": {"range": [0, 118], "tickvals": [50, 100], "angle": 22.5,
                                                "tickfont": {"size": 9, "color": "#718096"}},
                                 "angularaxis": {"tickfont": {"size": 12}}})
        titulo = "Cumplimiento por característica de calidad"
    else:
        color = ["#1f9d55" if v >= 75 else "#d4a017" if v >= 50 else "#d64545" for v in resumen["cumplimiento"]]
        fig = go.Figure(go.Bar(x=resumen["cumplimiento"], y=resumen["area"], orientation="h", marker_color=color,
                               text=[f"{v:.0f}" for v in resumen["cumplimiento"]], textposition="outside",
                               hovertemplate="%{y}: %{x:.0f}/100<extra></extra>"))
        fig.update_layout(xaxis={"range": [0, 110], "title": "Índice de cumplimiento (0-100)"},
                          yaxis={"autorange": "reversed"})
        titulo = "Cumplimiento por área del proceso"
    fig.update_layout(title=titulo, margin={"l": 90, "r": 90, "t": 70, "b": 50}, height=440,
                      paper_bgcolor="white", plot_bgcolor="white", showlegend=False)
    return fig


def grafico_velocidad(hasta):
    d = DATOS[DATOS["sprint"] <= hasta]
    fig = go.Figure([
        go.Bar(name="Comprometidos", x=d["sprint"], y=d["sp_comprometidos"], marker_color="#cbd5e0"),
        go.Bar(name="Completados", x=d["sprint"], y=d["sp_completados"], marker_color="#2b6cb0"),
    ])
    fig.update_layout(title="Velocidad: story points comprometidos vs completados", barmode="group", height=380,
                      margin={"l": 40, "r": 20, "t": 50, "b": 40}, paper_bgcolor="white", plot_bgcolor="white",
                      legend={"orientation": "h", "y": -0.15}, yaxis_title="SP")
    return fig


TITULO_CONCLUSION = {"proceso": "Conclusión del proceso de software", "iso25010": "Conclusión de la calidad del software (ISO/IEC 25010)"}
CLAVE_CONCLUSION = {"proceso": "conclusion_proceso", "iso25010": "conclusion_calidad"}


def panel_sprint(sprint, grupo):
    """Nombre del sprint y su conclusión (la del proceso o la de la calidad, según la pestaña)."""
    info = INFO_SPRINT[sprint]
    return html.Div(className="sprint-info", children=[
        html.Div(f"{sprint} · cierre {FECHA_FIN[sprint]}", className="sprint-fecha"),
        html.H2(info["nombre"], className="sprint-nombre"),
        html.P([html.B(TITULO_CONCLUSION[grupo] + ": "), info[CLAVE_CONCLUSION[grupo]]]),
    ])


def seccion_grupo(grupo, sprint, config):
    kpis = [k for k in config["kpis"] if k["grupo"] == grupo]
    series = calcular_series(DATOS, kpis)
    idx = SPRINTS.index(sprint)
    actual = series[series["sprint"] == sprint].set_index("id")
    previo = series[series["sprint"] == SPRINTS[idx - 1]].set_index("id") if idx > 0 else None

    graficos = [dcc.Graph(figure=grafico_areas(resumen_por_area(series, sprint, grupo), grupo), className="panel")]
    if grupo == "proceso":
        graficos.append(dcc.Graph(figure=grafico_velocidad(sprint), className="panel"))

    opciones = [{"label": f"{k['area']} — {k['nombre']}", "value": k["id"]} for k in kpis]
    return html.Div([
        panel_sprint(sprint, grupo),
        html.H2(GRUPOS[grupo]),
        conteo_estados(actual),
        html.Div(graficos, className="fila-graficos"),
        html.H3(f"Indicadores del sprint {sprint}"),
        html.Div([tarjeta(k, actual.loc[k["id"]], previo.loc[k["id"]] if previo is not None else None)
                  for k in kpis], className="grid"),
        html.H3("Tendencia de un indicador"),
        dcc.Dropdown(id={"tipo": "sel-tendencia", "grupo": grupo}, options=opciones, value=kpis[0]["id"],
                     clearable=False, className="selector"),
        dcc.Graph(id={"tipo": "graf-tendencia", "grupo": grupo}, className="panel"),
    ])


def seccion_config(config):
    columnas = [
        {"name": "Grupo", "id": "grupo", "editable": False},
        {"name": "Área / característica", "id": "area", "editable": False},
        {"name": "KPI", "id": "nombre", "editable": False},
        {"name": "Unidad", "id": "unidad", "editable": False},
        {"name": "Mejor si es", "id": "direccion", "presentation": "dropdown"},
        {"name": "Meta", "id": "meta", "type": "numeric"},
        {"name": "Umbral de alerta", "id": "alerta", "type": "numeric"},
    ]
    return html.Div([
        html.H2("Configuración de metas y umbrales"),
        html.P("Edita la meta (verde) y el umbral de alerta (amarillo) de cada KPI. Más allá del umbral el "
               "indicador pasa a rojo. Pulsa Guardar para aplicar los cambios, escribirlos en config_kpis.json "
               "y volver a exportar las tablas de Power BI (data/powerbi/)."),
        dash_table.DataTable(
            id="tabla-config", columns=columnas, data=copy.deepcopy(config["kpis"]), editable=True,
            dropdown={"direccion": {"options": [{"label": "mayor", "value": "mayor"},
                                                {"label": "menor", "value": "menor"}]}},
            style_cell={"fontFamily": "Segoe UI, system-ui, sans-serif", "fontSize": 13, "padding": "6px", "textAlign": "left"},
            style_header={"fontWeight": "bold", "background": "#edf2f7"},
            style_data_conditional=[{"if": {"column_editable": True}, "background": "#fffbea"}],
            page_size=30),
        html.Button("Guardar configuración", id="btn-guardar", className="boton"),
        html.Span(id="msg-guardar", className="msg"),
    ])


# ---------------------------------------------------------------- layout
app.layout = html.Div(className="pagina", children=[
    dcc.Store(id="store-config", data=CONFIG_INICIAL),
    html.Header(className="encabezado", children=[
        html.Div([html.H1("Dashboard de KPIs — Proceso de desarrollo de software"),
                  html.Div(f"Proyecto: {CONFIG_INICIAL['proyecto']} · datos simulados por sprint", className="sub")]),
        html.Div([html.Label("Sprint"),
                  dcc.Dropdown(id="sel-sprint", options=OPCIONES_SPRINT, value=SPRINTS[-1], clearable=False)],
                 className="sel-sprint"),
    ]),
    dcc.Tabs(id="tabs", value="proceso", children=[
        dcc.Tab(label="Proceso de software", value="proceso"),
        dcc.Tab(label="Calidad ISO/IEC 25010", value="iso25010"),
        dcc.Tab(label="Configuración", value="config"),
    ]),
    html.Div(id="contenido"),
])


# ---------------------------------------------------------------- callbacks
@app.callback(Output("contenido", "children"), Input("tabs", "value"), Input("sel-sprint", "value"),
              Input("store-config", "data"))
def mostrar(tab, sprint, config):
    return seccion_config(config) if tab == "config" else seccion_grupo(tab, sprint, config)


@app.callback(Output({"tipo": "graf-tendencia", "grupo": "proceso"}, "figure"),
              Input({"tipo": "sel-tendencia", "grupo": "proceso"}, "value"), Input("store-config", "data"))
def tendencia_proceso(kpi_id, config):
    return figura_tendencia(kpi_id, config)


@app.callback(Output({"tipo": "graf-tendencia", "grupo": "iso25010"}, "figure"),
              Input({"tipo": "sel-tendencia", "grupo": "iso25010"}, "value"), Input("store-config", "data"))
def tendencia_iso(kpi_id, config):
    return figura_tendencia(kpi_id, config)


def figura_tendencia(kpi_id, config):
    k = next(k for k in config["kpis"] if k["id"] == kpi_id)
    s = calcular_series(DATOS, [k])
    fig = go.Figure(go.Scatter(x=s["sprint"], y=s["valor"], mode="lines+markers", line_color="#2b6cb0",
                               marker={"color": [COLORES[e] for e in s["estado"]], "size": 11},
                               hovertemplate="%{x}: %{y}<extra></extra>", name=k["nombre"]))
    fig.add_hline(y=k["meta"], line_dash="dash", line_color=COLORES["verde"], annotation_text="Meta",
                  annotation_position="top left")
    fig.add_hline(y=k["alerta"], line_dash="dot", line_color=COLORES["rojo"], annotation_text="Umbral de alerta",
                  annotation_position="bottom left")
    fig.update_layout(title=f"{k['nombre']} ({k['unidad']})", height=360, showlegend=False,
                      margin={"l": 50, "r": 20, "t": 50, "b": 40}, paper_bgcolor="white", plot_bgcolor="white")
    return fig


@app.callback(Output("store-config", "data"), Output("msg-guardar", "children"),
              Input("btn-guardar", "n_clicks"), State("tabla-config", "data"), State("store-config", "data"),
              prevent_initial_call=True)
def guardar(n_clicks, filas, config):
    if not n_clicks:  # la tabla se acaba de mostrar; nadie pulsó Guardar
        return no_update, ""
    for f in filas:
        try:
            f["meta"], f["alerta"] = float(f["meta"]), float(f["alerta"])
        except (TypeError, ValueError):
            return no_update, f"⚠ Valor no numérico en «{f['nombre']}»."
        if f["direccion"] not in ("mayor", "menor"):
            return no_update, f"⚠ Dirección inválida en «{f['nombre']}»."
    nuevo = {**config, "kpis": filas}
    guardar_config(nuevo)
    exportar_powerbi(nuevo)
    return nuevo, "✔ Configuración guardada, aplicada y exportada a Power BI (pulsa Actualizar en Power BI)."


if __name__ == "__main__":
    print("Dashboard disponible en http://127.0.0.1:8050")
    app.run(debug=False, host="127.0.0.1", port=8050)
