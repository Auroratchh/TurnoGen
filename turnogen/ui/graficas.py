from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from turnogen.ag import RegistroGeneracion

COLOR_MEJOR = "#2E6BD8"
COLOR_PROMEDIO = "#F2A541"
COLOR_PEOR = "#9E9E9E"
COLOR_REQUERIDO = "#B0BEC5"
COLOR_ASIGNADO = "#2E6BD8"
COLOR_EXTRA = "#F2A541"
COLORES_ROLES = ("#2E6BD8", "#3BB273", "#F2A541", "#9E9E9E")
ALTURA = 420


def evolucion_aptitud(historial: list[RegistroGeneracion]) -> go.Figure:
    generaciones = [registro.generacion for registro in historial]
    figura = go.Figure()
    for nombre, valores, color in (
        ("Mejor", [registro.mejor for registro in historial], COLOR_MEJOR),
        ("Promedio", [registro.promedio for registro in historial], COLOR_PROMEDIO),
        ("Peor", [registro.peor for registro in historial], COLOR_PEOR),
    ):
        figura.add_trace(go.Scatter(x=generaciones, y=valores, mode="lines", name=nombre, line={"color": color}))
    figura.update_layout(
        xaxis_title="Generación",
        yaxis_title="Aptitud (mayor es mejor)",
        yaxis_range=[0, 1],
        height=ALTURA,
        margin={"t": 30},
    )
    return figura


def cobertura(tabla: pd.DataFrame) -> go.Figure:
    etiquetas = tabla["Servicio"] + " · " + tabla["Turno"]
    figura = go.Figure()
    figura.add_trace(go.Bar(x=etiquetas, y=tabla["Requerido"], name="Requerido", marker_color=COLOR_REQUERIDO))
    figura.add_trace(go.Bar(x=etiquetas, y=tabla["Asignado"], name="Asignado", marker_color=COLOR_ASIGNADO))
    figura.update_layout(
        barmode="group",
        yaxis_title="Enfermeros en el periodo",
        height=ALTURA,
        margin={"t": 30},
    )
    return figura


def horas_por_enfermero(tabla: pd.DataFrame) -> go.Figure:
    figura = go.Figure()
    figura.add_trace(go.Bar(x=tabla["Enfermero"], y=tabla["Horas ordinarias"], name="Horas ordinarias", marker_color=COLOR_ASIGNADO))
    figura.add_trace(go.Bar(x=tabla["Enfermero"], y=tabla["Horas extra"], name="Horas extra", marker_color=COLOR_EXTRA))
    figura.add_trace(
        go.Scatter(
            x=tabla["Enfermero"],
            y=tabla["Horas contratadas"],
            mode="markers",
            name="Horas contratadas",
            marker={"symbol": "line-ew-open", "size": 26, "color": "black", "line": {"width": 3}},
        )
    )
    figura.update_layout(barmode="stack", yaxis_title="Horas", height=ALTURA, margin={"t": 30})
    return figura


def comparacion(tabla: pd.DataFrame, columnas: list[str]) -> list[go.Figure]:
    figuras = []
    colores = list(COLORES_ROLES[: len(tabla) - 1]) + [COLORES_ROLES[-1]]
    for columna in columnas:
        figura = go.Figure(go.Bar(x=tabla["Rol"], y=tabla[columna], marker_color=colores))
        figura.update_layout(title=columna, height=340, margin={"t": 50}, showlegend=False)
        figuras.append(figura)
    return figuras
