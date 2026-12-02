"""Generación y carga de los datos crudos del dashboard.

Los datos son SIMULADOS (12 sprints) para la práctica. Para usar datos reales,
reemplaza data/mediciones.csv con las mismas columnas (por ejemplo, exportando
de ClickUp/Jira, GitHub Actions, SonarQube, el monitor del servidor, etc.).
"""
from pathlib import Path

import numpy as np
import pandas as pd

RUTA_DATOS = Path(__file__).parent / "data" / "mediciones.csv"

COLUMNAS = [
    "sprint", "fecha_fin",
    # Proceso
    "sp_comprometidos", "sp_completados", "horas_estimadas", "horas_reales",
    "lead_time_dias", "cycle_time_dias", "prs_revisados", "horas_revision_pr",
    "builds_totales", "builds_ok", "despliegues", "despliegues_fallidos",
    "mttr_horas", "defectos_pruebas", "defectos_produccion", "kloc_entregadas",
    # Producto (ISO/IEC 25010)
    "req_especificados", "req_implementados", "tiempo_resp_p95_ms", "cpu_pct",
    "pruebas_integracion", "pruebas_integracion_ok", "tareas_intentadas",
    "tareas_exitosas", "sus", "uptime_pct", "horas_operacion", "fallas",
    "vulns_criticas", "endpoints_requieren_auth", "endpoints_con_auth",
    "cobertura_pct", "complejidad_prom", "deuda_horas", "min_instalacion",
]


def generar_datos(n_sprints: int = 12, semilla: int = 25010) -> pd.DataFrame:
    """Crea datos simulados con una tendencia de mejora gradual y algo de ruido."""
    rng = np.random.default_rng(semilla)
    t = np.linspace(0, 1, n_sprints)  # 0 = inicio del proyecto, 1 = último sprint
    ruido = lambda escala: rng.normal(0, escala, n_sprints)

    sp_comp = np.round(38 + 4 * t + ruido(2)).astype(int)
    sp_hecho = np.minimum(sp_comp, np.round(sp_comp * (0.72 + 0.2 * t) + ruido(2))).astype(int)
    h_est = np.round(sp_comp * 6 + ruido(5)).astype(int)
    h_real = np.round(h_est * (1.28 - 0.2 * t) + ruido(6)).astype(int)
    desp = np.clip(np.round(1 + 4 * t + ruido(0.6)), 1, None).astype(int)
    desp_f = np.minimum(desp, np.clip(np.round(desp * (0.4 - 0.3 * t) + ruido(0.3)), 0, None)).astype(int)
    builds = np.round(40 + 25 * t + ruido(4)).astype(int)
    req_esp = np.round(60 + 30 * t).astype(int)
    req_impl = np.minimum(req_esp, np.round(req_esp * (0.70 + 0.27 * t) + ruido(1.5))).astype(int)
    pruebas = np.round(80 + 70 * t).astype(int)
    tareas = np.full(n_sprints, 40)
    endpoints = np.round(20 + 18 * t).astype(int)
    fallas = np.clip(np.round(6 - 5 * t + ruido(0.7)), 1, None).astype(int)

    df = pd.DataFrame({
        "sprint": [f"S{i + 1:02d}" for i in range(n_sprints)],
        "fecha_fin": pd.date_range("2026-06-12", periods=n_sprints, freq="14D").date,
        "sp_comprometidos": sp_comp,
        "sp_completados": sp_hecho,
        "horas_estimadas": h_est,
        "horas_reales": h_real,
        "lead_time_dias": np.round(13 - 7 * t + ruido(0.8), 1),
        "cycle_time_dias": np.round(6.5 - 3.8 * t + ruido(0.4), 1),
        "prs_revisados": np.round(14 + 10 * t + ruido(2)).astype(int),
        "horas_revision_pr": np.round((14 + 10 * t) * (20 - 13 * t) + ruido(10)).astype(int),
        "builds_totales": builds,
        "builds_ok": np.minimum(builds, np.round(builds * (0.80 + 0.17 * t) + ruido(1))).astype(int),
        "despliegues": desp,
        "despliegues_fallidos": desp_f,
        "mttr_horas": np.round(11 - 8 * t + ruido(0.8), 1),
        "defectos_pruebas": np.round(30 + 6 * t + ruido(3)).astype(int),
        "defectos_produccion": np.clip(np.round(9 - 7 * t + ruido(1)), 0, None).astype(int),
        "kloc_entregadas": np.round(7 + 3 * t + ruido(0.5), 1),
        "req_especificados": req_esp,
        "req_implementados": req_impl,
        "tiempo_resp_p95_ms": np.round(1900 - 1250 * t + ruido(80)).astype(int),
        "cpu_pct": np.round(84 - 30 * t + ruido(3), 1),
        "pruebas_integracion": pruebas,
        "pruebas_integracion_ok": np.minimum(pruebas, np.round(pruebas * (0.86 + 0.13 * t) + ruido(1))).astype(int),
        "tareas_intentadas": tareas,
        "tareas_exitosas": np.minimum(tareas, np.round(tareas * (0.66 + 0.27 * t) + ruido(1))).astype(int),
        "sus": np.round(61 + 17 * t + ruido(1.5), 1),
        "uptime_pct": np.round(np.minimum(99.99, 97.6 + 2.2 * t + ruido(0.15)), 2),
        "horas_operacion": np.full(n_sprints, 336),
        "fallas": fallas,
        "vulns_criticas": np.clip(np.round(6 - 6 * t + ruido(0.5)), 0, None).astype(int),
        "endpoints_requieren_auth": endpoints,
        "endpoints_con_auth": np.minimum(endpoints, np.round(endpoints * (0.85 + 0.16 * t))).astype(int),
        "cobertura_pct": np.round(42 + 40 * t + ruido(2), 1),
        "complejidad_prom": np.round(17 - 8 * t + ruido(0.5), 1),
        "deuda_horas": np.round(130 - 95 * t + ruido(5)).astype(int),
        "min_instalacion": np.round(95 - 72 * t + ruido(4)).astype(int),
    })
    return df[COLUMNAS]


def cargar_datos(regenerar: bool = False) -> pd.DataFrame:
    """Lee data/mediciones.csv; si no existe (o regenerar=True) lo crea."""
    if regenerar or not RUTA_DATOS.exists():
        RUTA_DATOS.parent.mkdir(parents=True, exist_ok=True)
        generar_datos().to_csv(RUTA_DATOS, index=False)
    df = pd.read_csv(RUTA_DATOS)
    faltantes = set(COLUMNAS) - set(df.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas en {RUTA_DATOS.name}: {sorted(faltantes)}")
    return df


if __name__ == "__main__":
    print(cargar_datos(regenerar=True).to_string(index=False))
