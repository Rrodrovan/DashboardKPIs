"""Cálculo de KPIs y evaluación por semáforo.

Cada KPI de config_kpis.json tiene una función aquí que lo calcula a partir de
las mediciones crudas de un sprint (una fila del DataFrame).
"""
import json
from pathlib import Path

import pandas as pd

RUTA_CONFIG = Path(__file__).parent / "config_kpis.json"
RUTA_PROYECTO = Path(__file__).parent / "proyecto.json"

VERDE, AMARILLO, ROJO = "verde", "amarillo", "rojo"
PUNTAJE = {VERDE: 100, AMARILLO: 50, ROJO: 0}


def _pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


# id del KPI -> función(fila) -> valor
CALCULOS = {
    # ---- Proceso de ingeniería de software ----
    "velocidad": lambda r: float(r["sp_completados"]),
    "cumplimiento_sprint": lambda r: _pct(r["sp_completados"], r["sp_comprometidos"]),
    "precision_estimacion": lambda r: _pct(abs(r["horas_reales"] - r["horas_estimadas"]), r["horas_estimadas"]),
    "lead_time": lambda r: float(r["lead_time_dias"]),
    "cycle_time": lambda r: float(r["cycle_time_dias"]),
    "tiempo_revision_pr": lambda r: round(r["horas_revision_pr"] / r["prs_revisados"], 1) if r["prs_revisados"] else 0.0,
    "exito_builds": lambda r: _pct(r["builds_ok"], r["builds_totales"]),
    "frecuencia_despliegue": lambda r: float(r["despliegues"]),
    "tasa_fallo_cambios": lambda r: _pct(r["despliegues_fallidos"], r["despliegues"]),
    "mttr": lambda r: float(r["mttr_horas"]),
    "densidad_defectos": lambda r: round((r["defectos_pruebas"] + r["defectos_produccion"]) / r["kloc_entregadas"], 2) if r["kloc_entregadas"] else 0.0,
    "dre": lambda r: _pct(r["defectos_pruebas"], r["defectos_pruebas"] + r["defectos_produccion"]),
    # ---- Calidad del producto (ISO/IEC 25010) ----
    "completitud_funcional": lambda r: _pct(r["req_implementados"], r["req_especificados"]),
    "tiempo_respuesta": lambda r: float(r["tiempo_resp_p95_ms"]),
    "uso_cpu": lambda r: float(r["cpu_pct"]),
    "interoperabilidad": lambda r: _pct(r["pruebas_integracion_ok"], r["pruebas_integracion"]),
    "exito_tareas": lambda r: _pct(r["tareas_exitosas"], r["tareas_intentadas"]),
    "sus": lambda r: float(r["sus"]),
    "disponibilidad": lambda r: float(r["uptime_pct"]),
    "mtbf": lambda r: round(r["horas_operacion"] / r["fallas"], 1) if r["fallas"] else float(r["horas_operacion"]),
    "vulnerabilidades": lambda r: float(r["vulns_criticas"]),
    "endpoints_auth": lambda r: _pct(r["endpoints_con_auth"], r["endpoints_requieren_auth"]),
    "cobertura": lambda r: float(r["cobertura_pct"]),
    "complejidad": lambda r: float(r["complejidad_prom"]),
    "deuda_tecnica": lambda r: float(r["deuda_horas"]),
    "tiempo_instalacion": lambda r: float(r["min_instalacion"]),
}


def cargar_config() -> dict:
    with open(RUTA_CONFIG, encoding="utf-8") as f:
        config = json.load(f)
    sin_calculo = [k["id"] for k in config["kpis"] if k["id"] not in CALCULOS]
    if sin_calculo:
        raise ValueError(f"KPIs sin función de cálculo en kpis.py: {sin_calculo}")
    return config


def cargar_proyecto() -> dict:
    """Proyecto evaluado y, por sprint, su nombre y conclusión (proyecto.json)."""
    with open(RUTA_PROYECTO, encoding="utf-8") as f:
        return json.load(f)


def guardar_config(config: dict) -> None:
    with open(RUTA_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def evaluar(valor: float, direccion: str, meta: float, alerta: float) -> str:
    """Semáforo: verde si cumple la meta, amarillo si está entre meta y alerta, rojo si no."""
    if direccion == "mayor":
        return VERDE if valor >= meta else AMARILLO if valor >= alerta else ROJO
    if direccion == "menor":
        return VERDE if valor <= meta else AMARILLO if valor <= alerta else ROJO
    raise ValueError(f"Dirección inválida: {direccion!r} (use 'mayor' o 'menor')")


def calcular_series(datos: pd.DataFrame, kpis: list[dict]) -> pd.DataFrame:
    """Tabla larga: una fila por (sprint, KPI) con valor y estado."""
    filas = []
    for _, r in datos.iterrows():
        for k in kpis:
            valor = CALCULOS[k["id"]](r)
            filas.append({
                "sprint": r["sprint"], "id": k["id"], "nombre": k["nombre"],
                "grupo": k["grupo"], "area": k["area"], "unidad": k["unidad"],
                "valor": valor,
                "estado": evaluar(valor, k["direccion"], float(k["meta"]), float(k["alerta"])),
            })
    return pd.DataFrame(filas)


def resumen_por_area(series: pd.DataFrame, sprint: str, grupo: str) -> pd.DataFrame:
    """Índice de cumplimiento (0-100) por área/característica para un sprint."""
    s = series[(series["sprint"] == sprint) & (series["grupo"] == grupo)].copy()
    s["puntaje"] = s["estado"].map(PUNTAJE)
    return s.groupby("area", sort=False, as_index=False)["puntaje"].mean().rename(columns={"puntaje": "cumplimiento"})
