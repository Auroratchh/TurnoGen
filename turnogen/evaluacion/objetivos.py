from __future__ import annotations

import numpy as np

from turnogen.config import HORAS_POR_TURNO
from turnogen.dominio import Rol, Turno
from turnogen.evaluacion.cobertura import Cobertura
from turnogen.evaluacion.contexto import SIN_PREFERENCIA, ContextoEvaluacion


def cumplimiento_preferencias(rol: Rol, contexto: ContextoEvaluacion) -> float:
    descansa = rol.turnos == Turno.DESCANSO
    descansos_cumplidos = int((contexto.descanso_solicitado & descansa).sum())
    descansos_solicitados = int(contexto.descanso_solicitado.sum())

    tiene_preferencia = (contexto.turno_preferido != SIN_PREFERENCIA)[:, np.newaxis]
    dias_evaluables = tiene_preferencia & rol.trabaja & ~contexto.descanso_solicitado
    turnos_cumplidos = int((dias_evaluables & (rol.turnos == contexto.turno_preferido[:, np.newaxis])).sum())
    turnos_evaluados = int(dias_evaluables.sum())

    total = descansos_solicitados + turnos_evaluados
    if total == 0:
        return 1.0
    return (descansos_cumplidos + turnos_cumplidos) / total


def cobertura_servicios(cobertura: Cobertura) -> float:
    if cobertura.total_requerido == 0:
        return 1.0
    return cobertura.total_cubierto / cobertura.total_requerido


def total_horas_extra(rol: Rol) -> float:
    return float(rol.horas_extra.sum())


def horas_extra_normalizadas(total: float, contexto: ContextoEvaluacion) -> float:
    horas_requeridas = float(contexto.requerido.sum()) * HORAS_POR_TURNO
    if horas_requeridas == 0:
        return 0.0 if total == 0 else float("inf")
    return total / horas_requeridas


def cumplimiento_horas_minimas(rol: Rol, contexto: ContextoEvaluacion) -> float:
    proporcion = rol.horas_trabajadas() / contexto.horas_contratadas
    return float(np.minimum(proporcion, 1.0).mean())
