import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datos import COLUMNAS, generar_datos  # noqa: E402
from kpis import CALCULOS, ROJO, VERDE, AMARILLO, calcular_series, cargar_config, evaluar, resumen_por_area  # noqa: E402


@pytest.fixture(scope="module")
def datos():
    return generar_datos()


@pytest.fixture(scope="module")
def config():
    return cargar_config()


def test_cada_sprint_tiene_nombre_y_dos_conclusiones(datos):
    from kpis import cargar_proyecto
    info = {s["sprint"]: s for s in cargar_proyecto()["sprints"]}
    assert set(info) == set(datos["sprint"])
    assert all(s["nombre"].strip() and s["conclusion_proceso"].strip() and s["conclusion_calidad"].strip()
               for s in info.values())


def test_datos_tienen_todas_las_columnas_y_12_sprints(datos):
    assert list(datos.columns) == COLUMNAS
    assert len(datos) == 12


def test_datos_son_reproducibles():
    assert generar_datos().equals(generar_datos())


def test_datos_coherentes(datos):
    assert (datos["sp_completados"] <= datos["sp_comprometidos"]).all()
    assert (datos["builds_ok"] <= datos["builds_totales"]).all()
    assert (datos["despliegues_fallidos"] <= datos["despliegues"]).all()
    assert (datos["req_implementados"] <= datos["req_especificados"]).all()
    assert (datos["uptime_pct"] <= 100).all()


def test_todos_los_kpis_tienen_calculo(config):
    assert {k["id"] for k in config["kpis"]} == set(CALCULOS)


def test_kpis_cubren_8_de_9_caracteristicas_iso25010(config):
    areas = {k["area"] for k in config["kpis"] if k["grupo"] == "iso25010"}
    assert len(areas) == 8  # 8 de 9: 'Protección' (safety) no aplica a un sistema web académico


@pytest.mark.parametrize("valor,direccion,esperado", [
    (95, "mayor", VERDE), (80, "mayor", AMARILLO), (50, "mayor", ROJO),
    (5, "menor", VERDE), (15, "menor", AMARILLO), (40, "menor", ROJO),
])
def test_semaforo(valor, direccion, esperado):
    meta, alerta = (90, 75) if direccion == "mayor" else (10, 20)
    assert evaluar(valor, direccion, meta, alerta) == esperado


def test_semaforo_direccion_invalida():
    with pytest.raises(ValueError):
        evaluar(1, "igual", 1, 1)


def test_calculos_conocidos():
    r = {"sp_completados": 36, "sp_comprometidos": 40, "horas_estimadas": 200, "horas_reales": 230,
         "despliegues": 4, "despliegues_fallidos": 1, "defectos_pruebas": 27, "defectos_produccion": 3,
         "kloc_entregadas": 10, "fallas": 0, "horas_operacion": 336}
    assert CALCULOS["cumplimiento_sprint"](r) == 90.0
    assert CALCULOS["precision_estimacion"](r) == 15.0
    assert CALCULOS["tasa_fallo_cambios"](r) == 25.0
    assert CALCULOS["dre"](r) == 90.0
    assert CALCULOS["densidad_defectos"](r) == 3.0
    assert CALCULOS["mtbf"](r) == 336.0  # sin fallas no hay división entre cero


def test_series_y_resumen(datos, config):
    s = calcular_series(datos, config["kpis"])
    assert len(s) == 12 * len(config["kpis"])
    assert s["estado"].isin([VERDE, AMARILLO, ROJO]).all()
    res = resumen_por_area(s, "S12", "iso25010")
    assert res["cumplimiento"].between(0, 100).all()


def test_tendencia_de_mejora(datos, config):
    """Los datos simulados muestran mejora: el último sprint cumple más que el primero."""
    s = calcular_series(datos, config["kpis"])
    puntos = s.assign(p=s["estado"].map({VERDE: 1, AMARILLO: .5, ROJO: 0})).groupby("sprint")["p"].mean()
    assert puntos["S12"] > puntos["S01"]


def test_app_arranca_y_renderiza_todas_las_pestanas():
    import app
    assert app.app.layout is not None
    for tab in ("proceso", "iso25010", "config"):
        assert app.mostrar(tab, "S12", app.CONFIG_INICIAL) is not None
    fig = app.figura_tendencia("tiempo_respuesta", app.CONFIG_INICIAL)
    assert len(fig.data) == 1


def test_tablas_powerbi(datos, config):
    from exportar_powerbi import tablas_powerbi
    t = tablas_powerbi(datos, config)
    fact, dim = t["fact_kpis"], t["dim_kpis"]
    assert len(fact) == 12 * len(config["kpis"])
    assert set(fact["kpi_id"]) <= set(dim["kpi_id"])          # integridad referencial
    assert set(fact["sprint"]) <= set(t["dim_sprints"]["sprint"])
    assert dim["kpi_id"].is_unique and t["dim_sprints"]["sprint"].is_unique
    assert fact["estado"].isin(["Cumple", "En alerta", "Crítico"]).all()
    assert fact[["valor", "meta", "alerta", "puntaje"]].notna().all().all()


def test_exportar_powerbi_escribe_csv(tmp_path, monkeypatch):
    import exportar_powerbi
    monkeypatch.setattr(exportar_powerbi, "CARPETA", tmp_path)
    exportar_powerbi.exportar()
    for nombre in ("fact_kpis", "dim_kpis", "dim_sprints", "mediciones"):
        assert (tmp_path / f"{nombre}.csv").stat().st_size > 0
