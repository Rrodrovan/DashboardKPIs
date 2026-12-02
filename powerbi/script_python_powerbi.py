# Alternativa: conector "Script de Python" de Power BI
# Power BI Desktop -> Obtener datos -> Más... -> Script de Python -> pegar este código.
# Power BI carga como tablas todos los DataFrames que queden definidos.
# Requisito: en Archivo -> Opciones -> Scripting de Python, elegir el python.exe del
# entorno del proyecto (el .venv de PyCharm), que ya tiene pandas y numpy.
import sys

RUTA_PROYECTO = r"C:\Users\DELL\PycharmProjects\DashboardKPIs"  # cámbiala si lo pusiste en otra carpeta
sys.path.insert(0, RUTA_PROYECTO)

from exportar_powerbi import tablas_powerbi  # noqa: E402

_t = tablas_powerbi()
fact_kpis = _t["fact_kpis"]
dim_kpis = _t["dim_kpis"]
dim_sprints = _t["dim_sprints"]
mediciones = _t["mediciones"]
