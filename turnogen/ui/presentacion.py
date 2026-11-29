from __future__ import annotations

import pandas as pd

from turnogen.ag import Solucion
from turnogen.dominio import TURNOS_LABORALES, Problema, Turno

COLORES_TURNO = {
    Turno.MANANA: "#FFF4CC",
    Turno.TARDE: "#FFE0B2",
    Turno.NOCHE: "#D6DBF5",
    Turno.DESCANSO: "#EEEEEE",
}


def abreviaturas_servicios(problema: Problema) -> list[str]:
    abreviaturas: list[str] = []
    for servicio in problema.servicios:
        base = servicio.nombre[:3].upper()
        abreviatura = base
        sufijo = 2
        while abreviatura in abreviaturas:
            abreviatura = f"{base}{sufijo}"
            sufijo += 1
        abreviaturas.append(abreviatura)
    return abreviaturas


def encabezados_dias(dias: int) -> list[str]:
    return [f"D{dia + 1}" for dia in range(dias)]


def calendario(solucion: Solucion, problema: Problema) -> pd.DataFrame:
    rol = solucion.rol
    abreviaturas = abreviaturas_servicios(problema)
    filas = []
    for indice, enfermero in enumerate(problema.enfermeros):
        celdas = []
        for dia in range(rol.dias):
            turno = Turno(int(rol.turnos[indice, dia]))
            if turno is Turno.DESCANSO:
                celdas.append(turno.letra)
                continue
            celda = f"{turno.letra} {abreviaturas[int(rol.servicios[indice, dia])]}"
            horas = float(rol.horas_extra[indice, dia])
            if horas > 0:
                celda += f" +{horas:g}"
            celdas.append(celda)
        filas.append(celdas)
    tabla = pd.DataFrame(filas, columns=encabezados_dias(rol.dias))
    tabla.insert(0, "Enfermero", [enfermero.identificador for enfermero in problema.enfermeros])
    tabla.insert(1, "Categoría", [enfermero.categoria.value for enfermero in problema.enfermeros])
    return tabla


def color_celda(valor: object) -> str:
    texto = str(valor)
    if not texto:
        return ""
    letra = texto[0]
    for turno, color in COLORES_TURNO.items():
        if turno.letra == letra:
            return f"background-color: {color}"
    return ""


def indicadores(soluciones: list[tuple[str, Solucion]]) -> pd.DataFrame:
    filas = []
    for nombre, solucion in soluciones:
        evaluacion = solucion.evaluacion
        filas.append(
            {
                "Rol": nombre,
                "Preferencias satisfechas (%)": round(evaluacion.preferencias * 100, 1),
                "Cobertura de servicios (%)": round(evaluacion.cobertura * 100, 1),
                "Horas extra": round(evaluacion.horas_extra, 1),
                "Cumplimiento de horas mínimas (%)": round(evaluacion.horas_minimas * 100, 1),
                "Incumplimientos de reglas": evaluacion.violaciones.total,
                "Aptitud sin penalización": round(evaluacion.aptitud_sin_penalizacion, 4),
                "Aptitud": round(evaluacion.aptitud, 4),
            }
        )
    return pd.DataFrame(filas)


def detalle_incumplimientos(soluciones: list[tuple[str, Solucion]]) -> pd.DataFrame:
    filas = []
    for nombre, solucion in soluciones:
        violaciones = solucion.evaluacion.violaciones
        filas.append(
            {
                "Rol": nombre,
                "Mañana o tarde después de noche": violaciones.turno_tras_noche,
                "Días seguidos de más": violaciones.dias_consecutivos,
                "Enfermeros con horas extra de más": violaciones.exceso_horas_extra,
                "Enfermeros con jornada de más": violaciones.exceso_jornada,
                "Turnos en días no disponibles": violaciones.dias_no_disponibles,
            }
        )
    return pd.DataFrame(filas)


def cobertura_por_servicio_y_turno(solucion: Solucion, problema: Problema) -> pd.DataFrame:
    cobertura = solucion.evaluacion.detalle_cobertura
    filas = []
    for indice_servicio, servicio in enumerate(problema.servicios):
        for turno in TURNOS_LABORALES:
            filas.append(
                {
                    "Servicio": servicio.nombre,
                    "Turno": turno.nombre_visible,
                    "Requerido": float(cobertura.requerido[:, indice_servicio, turno].sum()),
                    "Asignado": float(cobertura.asignado[:, indice_servicio, turno].sum()),
                    "Especialistas requeridos": float(cobertura.requerido_especialistas[:, indice_servicio, turno].sum()),
                    "Especialistas asignados": float(cobertura.especialistas[:, indice_servicio, turno].sum()),
                    "Puestos sin cubrir": float(cobertura.faltante[:, indice_servicio, turno].sum()),
                }
            )
    return pd.DataFrame(filas)


def horas_por_enfermero(solucion: Solucion, problema: Problema) -> pd.DataFrame:
    rol = solucion.rol
    horas_extra = rol.horas_extra.sum(axis=1)
    horas_ordinarias = rol.horas_trabajadas() - horas_extra
    return pd.DataFrame(
        {
            "Enfermero": [enfermero.identificador for enfermero in problema.enfermeros],
            "Horas ordinarias": horas_ordinarias,
            "Horas extra": horas_extra,
            "Horas contratadas": [enfermero.horas_contratadas for enfermero in problema.enfermeros],
        }
    )
