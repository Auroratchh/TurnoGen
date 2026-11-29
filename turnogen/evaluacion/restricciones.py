from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from turnogen.config import HORAS_POR_TURNO, MAX_DIAS_CONSECUTIVOS
from turnogen.dominio import Rol, Turno
from turnogen.evaluacion.contexto import ContextoEvaluacion

TOLERANCIA = 1e-9


@dataclass(frozen=True)
class Violaciones:
    turno_tras_noche: int
    dias_consecutivos: int
    exceso_horas_extra: int
    exceso_jornada: int
    dias_no_disponibles: int

    @property
    def total(self) -> int:
        return (
            self.turno_tras_noche
            + self.dias_consecutivos
            + self.exceso_horas_extra
            + self.exceso_jornada
            + self.dias_no_disponibles
        )


def contar_turno_tras_noche(rol: Rol) -> int:
    noche_hoy = rol.turnos[:, :-1] == Turno.NOCHE
    siguiente = rol.turnos[:, 1:]
    manana_o_tarde_despues = (siguiente == Turno.MANANA) | (siguiente == Turno.TARDE)
    return int(np.count_nonzero(noche_hoy & manana_o_tarde_despues))


def contar_exceso_dias_consecutivos(rol: Rol) -> int:
    trabaja = rol.trabaja
    racha = np.zeros(rol.numero_enfermeros, dtype=int)
    rachas = np.empty(trabaja.shape, dtype=int)
    for dia in range(rol.dias):
        racha = (racha + 1) * trabaja[:, dia]
        rachas[:, dia] = racha
    return int(np.count_nonzero(rachas > MAX_DIAS_CONSECUTIVOS))


def contar_exceso_horas_extra(rol: Rol, contexto: ContextoEvaluacion) -> int:
    horas_por_enfermero = rol.horas_extra.sum(axis=1)
    return int((horas_por_enfermero > contexto.limite_horas_extra + TOLERANCIA).sum())


def contar_exceso_jornada(rol: Rol, contexto: ContextoEvaluacion) -> int:
    horas_ordinarias = rol.trabaja.sum(axis=1) * HORAS_POR_TURNO
    return int((horas_ordinarias > contexto.horas_contratadas + TOLERANCIA).sum())


def contar_dias_no_disponibles(rol: Rol, contexto: ContextoEvaluacion) -> int:
    return int((rol.trabaja & contexto.no_disponible).sum())


def contar_violaciones(rol: Rol, contexto: ContextoEvaluacion) -> Violaciones:
    return Violaciones(
        turno_tras_noche=contar_turno_tras_noche(rol),
        dias_consecutivos=contar_exceso_dias_consecutivos(rol),
        exceso_horas_extra=contar_exceso_horas_extra(rol, contexto),
        exceso_jornada=contar_exceso_jornada(rol, contexto),
        dias_no_disponibles=contar_dias_no_disponibles(rol, contexto),
    )
