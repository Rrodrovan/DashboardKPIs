# Dashboard de KPIs — Proceso de desarrollo de software

Práctica de Ingeniería de Software II (UAM). El dashboard mide, sprint a sprint, el
**proceso de ingeniería de software** y la **calidad del producto según ISO/IEC 25010**
para el proyecto *MediAgenda* (plataforma de citas médicas; datos simulados, 12 sprints).
Cada sprint tiene un **nombre** y dos **conclusiones** (una del proceso de software y otra de la
calidad del producto, ISO/IEC 25010) que explican, con los valores de los KPI, qué se logró en ese sprint (se editan en `proyecto.json`).

## 1. Investigación de herramientas

| Herramienta | Tipo | Ventajas | Limitaciones |
|---|---|---|---|
| **Power BI Desktop** | BI comercial (Microsoft) | Muy visual, arrastrar y soltar, conectores a Excel/SQL/Azure DevOps | Licencia Pro para compartir; lógica de KPIs en DAX, difícil de versionar y probar |
| **Grafana** | Observabilidad open source | Ideal para métricas en tiempo real (Prometheus, SonarQube, Jenkins), alertas | Requiere servidor y base de datos de series temporales; poco práctico para datos por sprint |
| **Metabase / Apache Superset** | BI open source | Consultas SQL y paneles sin programar | Necesita una base de datos y despliegue (Docker) |
| **Jira / ClickUp dashboards** | Integrados en la herramienta de gestión | Velocidad, burndown y lead time sin configuración | Solo ven datos de tareas; no miden calidad del producto (ISO 25010) |
| **Python + Plotly Dash** ✅ | Framework web en Python | Gratis, código versionable en Git, KPIs calculados y **probados con pytest**, une datos de proceso y de producto, se ejecuta desde PyCharm | Requiere programar; no tiene editor visual |

**Herramienta elegida: Python + Plotly Dash.** Permite definir cada KPI con su fórmula,
meta y umbral en un archivo de configuración, verificar los cálculos con pruebas
automáticas y combinar en un solo tablero métricas de gestión (ClickUp/Jira), de
CI/CD (GitHub Actions), de código (SonarQube/cobertura) y de operación (monitoreo).

## 2. Configuración de la herramienta

```
DashboardKPIs/
├── app.py              # dashboard Dash (pestañas Proceso, ISO 25010, Configuración)
├── kpis.py             # fórmulas de los 26 KPIs y semáforo
├── datos.py            # genera/carga data/mediciones.csv (datos simulados)
├── exportar_powerbi.py # tablas para Power BI en data/powerbi/
├── powerbi/            # script de Python para Power BI y medidas DAX
├── proyecto.json       # nombre y conclusión de cada sprint
├── exportar_estatico.py # versión estática para GitHub Pages (docs/index.html)
├── config_kpis.json    # catálogo de KPIs: fórmula, unidad, meta, umbral de alerta
├── assets/estilo.css   # estilos
└── tests/test_kpis.py  # 19 pruebas automáticas
```

1. Abrir la carpeta en PyCharm (File → Open) y usar un intérprete Python 3.11+.
2. Instalar dependencias: `pip install -r requirements.txt` (o el aviso *Install requirements* de PyCharm).
3. Ejecutar `app.py` (botón ▶ Run) y abrir **http://127.0.0.1:8050**.
4. Pruebas: `python -m pytest -q` (o clic derecho en `tests` → Run 'pytest in tests').

**Semáforo:** cada KPI tiene una *meta* y un *umbral de alerta* y una dirección
(«mayor es mejor» o «menor es mejor»). Verde = cumple la meta; amarillo = entre la meta y
el umbral; rojo = peor que el umbral. Los valores se cambian en la pestaña
**Configuración** (se guardan en `config_kpis.json`). El índice de cumplimiento por área
promedia verde = 100, amarillo = 50, rojo = 0.

**Datos reales:** reemplazar `data/mediciones.csv` respetando las columnas (exportes de
ClickUp/Jira, GitHub Actions, SonarQube, pruebas de carga con JMeter/k6, cuestionario SUS,
monitor de disponibilidad).

### Conexión con Power BI

El proyecto alimenta también un reporte de Power BI. Al ejecutar `app.py` (y cada vez que
se pulsa *Guardar configuración*) se exportan a `data/powerbi/` cuatro tablas en modelo
estrella: `fact_kpis` (valor, meta, alerta, estado y puntaje por sprint y KPI),
`dim_kpis` (catálogo), `dim_sprints` y `mediciones` (datos crudos). También se generan con
`python exportar_powerbi.py`.

**Opción A: archivos CSV (recomendada)**
1. Power BI Desktop → *Obtener datos* → *Carpeta* → `...\DashboardKPIs\data\powerbi` → *Combinar y transformar*,
   o *Texto/CSV* para cargar cada uno de los 4 archivos.
2. En *Vista de modelo*, crear las relaciones `fact_kpis[kpi_id] → dim_kpis[kpi_id]` y
   `fact_kpis[sprint] → dim_sprints[sprint]` (muchos a uno).
3. Ordenar `dim_sprints[sprint]` por `orden` y `dim_kpis[kpi]` por `orden`.
4. Crear las medidas de `powerbi/medidas_dax.txt` (índice de cumplimiento, conteos por
   estado, variación vs sprint anterior y color del semáforo).
5. Cuando cambien los datos o las metas, pulsar **Inicio → Actualizar**.

Si los decimales salen mal (por ejemplo, 25.0 aparece como 250), cambia el tipo de la
columna con *Cambiar tipo → Usar configuración regional → Inglés (Estados Unidos)*.

**Opción B: script de Python.** *Obtener datos → Script de Python* y pegar
`powerbi/script_python_powerbi.py`. Antes hay que indicar en *Archivo → Opciones → Scripting
de Python* el `python.exe` del entorno virtual del proyecto. Así Power BI calcula los
KPIs con el mismo código del proyecto, sin pasar por los CSV.

Visuales sugeridos: segmentador de *sprint* y de *grupo*, tarjetas con los conteos
Cumple / En alerta / Crítico, matriz KPI × valor/meta con formato condicional por
`[Color semáforo]`, gráfico de líneas `valor` y `meta` por sprint, y barras de
`[Índice de cumplimiento]` por `area`.

## 3. Aspectos de calidad ISO/IEC 25010 que requieren KPIs

| Característica | Subcaracterística | KPI | Meta / alerta |
|---|---|---|---|
| Adecuación funcional | Completitud funcional | % requisitos implementados | ≥ 95 / 85 % |
| Eficiencia de desempeño | Comportamiento temporal | Tiempo de respuesta p95 | ≤ 800 / 1500 ms |
| Eficiencia de desempeño | Utilización de recursos | Uso de CPU en hora pico | ≤ 60 / 80 % |
| Compatibilidad | Interoperabilidad | % pruebas de integración exitosas | ≥ 98 / 90 % |
| Capacidad de interacción (usabilidad) | Operabilidad | Tasa de éxito de tareas | ≥ 90 / 75 % |
| Capacidad de interacción | Aprendizaje / satisfacción | Puntaje SUS | ≥ 75 / 68 |
| Fiabilidad | Disponibilidad | % disponibilidad | ≥ 99.5 / 98.5 % |
| Fiabilidad | Madurez | MTBF | ≥ 150 / 80 h |
| Seguridad | Integridad / confidencialidad | Vulnerabilidades críticas abiertas | ≤ 0 / 2 |
| Seguridad | Autenticidad | % endpoints con autenticación | ≥ 100 / 95 % |
| Mantenibilidad | Capacidad de prueba | Cobertura de pruebas | ≥ 80 / 60 % |
| Mantenibilidad | Modificabilidad | Complejidad ciclomática promedio | ≤ 10 / 15 |
| Mantenibilidad | Analizabilidad | Deuda técnica | ≤ 40 / 80 h |
| Flexibilidad (portabilidad) | Instalabilidad | Minutos para desplegar en entorno nuevo | ≤ 30 / 60 min |

Se cubren 8 de las 9 características de la versión 2023 de la norma. *Protección*
(safety) no se incluye porque un sistema web de evaluaciones no pone en riesgo la
integridad física de personas ni del entorno.

## 4. Aspectos del proceso de ingeniería de software que requieren KPIs

| Área del proceso | KPI | Por qué se mide |
|---|---|---|
| Planificación y estimación | Velocidad (SP completados) | Capacidad real del equipo para planificar sprints |
| Planificación y estimación | % cumplimiento del compromiso | Predictibilidad del sprint |
| Planificación y estimación | % desviación de la estimación | Calidad de las estimaciones (horas reales vs estimadas) |
| Flujo de trabajo | Lead time | Tiempo que espera el cliente desde que pide algo |
| Flujo de trabajo | Cycle time | Eficiencia del desarrollo una vez iniciada la tarea |
| Revisión de código | Horas de revisión por PR | Cuellos de botella en la revisión entre pares |
| Integración continua | % builds exitosos | Estabilidad de la rama principal |
| Entrega (métricas DORA) | Frecuencia de despliegue | Velocidad de entrega de valor |
| Entrega (métricas DORA) | Tasa de fallo de cambios | Riesgo de cada despliegue |
| Entrega (métricas DORA) | MTTR | Capacidad de recuperación ante incidentes |
| Pruebas | Densidad de defectos (def/KLOC) | Calidad del código entregado |
| Pruebas | Eficiencia de eliminación de defectos (DRE) | Eficacia de las pruebas antes de producción |

## 5. Reporte de Power BI ya armado

`Dashboard KPIs - Proceso de software.pbix` (guardado en Documentos de OneDrive) usa las
consultas de `powerbi/*.m` (pegadas en *Consulta en blanco → Editor avanzado*). En
`fact_kpis.m` el semáforo se calcula en Power Query a partir de las metas y umbrales.
Relaciones: `fact_kpis[kpi_id] → dim_kpis[kpi_id]` y `fact_kpis[sprint] → dim_sprints[sprint]`.
**Ojo:** la detección automática de Power BI crea una relación incorrecta
`dim_sprints[orden] ↔ dim_kpis[orden]`; hay que eliminarla y activar la de `kpi_id`.

## 6. Publicación en GitHub Pages

GitHub Pages solo sirve archivos estáticos, por lo que no puede ejecutar `app.py` (Dash necesita
un servidor Python). Para publicar se genera una versión estática equivalente:
`python exportar_estatico.py` crea `docs/index.html` (misma información, selector de sprint y
pestañas; sin la pestaña *Configuración*). Pages se sirve desde la rama `main`, carpeta `/docs`.
Después de cambiar datos, metas o `proyecto.json`, vuelve a ejecutar el script y sube el cambio.
