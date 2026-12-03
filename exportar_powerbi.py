"""Exporta los KPIs a tablas para Power BI (modelo estrella).

Genera en data/powerbi/:
  - fact_kpis.csv     una fila por (sprint, KPI): valor, meta, alerta, estado, puntaje
  - dim_kpis.csv      catálogo de KPIs (grupo, área, subcaracterística, fórmula, unidad, dirección)
  - dim_sprints.csv   sprints con su nombre, conclusiones (proceso y calidad), fecha de cierre y orden
  - mediciones.csv    datos crudos por sprint

Se ejecuta solo al iniciar app.py y cada vez que se guarda la configuración, así Power BI
siempre lee los valores actuales (en Power BI: Inicio -> Actualizar).
También se puede correr directo:  python exportar_powerbi.py
"""
from pathlib import Path

import pandas as pd

from datos import cargar_datos
from kpis import PUNTAJE, calcular_series, cargar_config, cargar_proyecto

CARPETA = Path(__file__).parent / "data" / "powerbi"


def tablas_powerbi(datos: pd.DataFrame | None = None, config: dict | None = None) -> dict[str, pd.DataFrame]:
    datos = cargar_datos() if datos is None else datos
    config = cargar_config() if config is None else config
    kpis = config["kpis"]

    dim_kpis = pd.DataFrame([{
        "kpi_id": k["id"], "kpi": k["nombre"],
        "grupo": "Proceso de software" if k["grupo"] == "proceso" else "Calidad ISO/IEC 25010",
        "area": k["area"], "subcaracteristica": k.get("subcaracteristica", ""),
        "formula": k["formula"], "unidad": k["unidad"],
        "mejor_si": "mayor" if k["direccion"] == "mayor" else "menor",
        "orden": i + 1,
    } for i, k in enumerate(kpis)])

    info = {x["sprint"]: x for x in cargar_proyecto()["sprints"]}
    dim_sprints = pd.DataFrame({
        "sprint": datos["sprint"], "fecha_fin": pd.to_datetime(datos["fecha_fin"]).dt.date,
        "orden": range(1, len(datos) + 1),
        "nombre": [info[sp]["nombre"] for sp in datos["sprint"]],
        "conclusion_proceso": [info[sp]["conclusion_proceso"] for sp in datos["sprint"]],
        "conclusion_calidad": [info[sp]["conclusion_calidad"] for sp in datos["sprint"]],
    })

    serie = calcular_series(datos, kpis)
    metas = {k["id"]: (float(k["meta"]), float(k["alerta"])) for k in kpis}
    fact = pd.DataFrame({
        "sprint": serie["sprint"], "kpi_id": serie["id"], "valor": serie["valor"],
        "meta": serie["id"].map(lambda i: metas[i][0]),
        "alerta": serie["id"].map(lambda i: metas[i][1]),
        "estado": serie["estado"].map({"verde": "Cumple", "amarillo": "En alerta", "rojo": "Crítico"}),
        "puntaje": serie["estado"].map(PUNTAJE),
    })
    return {"fact_kpis": fact, "dim_kpis": dim_kpis, "dim_sprints": dim_sprints, "mediciones": datos}


def exportar(config: dict | None = None) -> Path:
    CARPETA.mkdir(parents=True, exist_ok=True)
    for nombre, df in tablas_powerbi(config=config).items():
        # utf-8-sig para que Power BI / Excel reconozcan las tildes
        df.to_csv(CARPETA / f"{nombre}.csv", index=False, encoding="utf-8-sig")
    return CARPETA


if __name__ == "__main__":
    print(f"Tablas para Power BI exportadas en: {exportar()}")
