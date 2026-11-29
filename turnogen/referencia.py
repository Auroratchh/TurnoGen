from __future__ import annotations

import numpy as np

from turnogen.dominio import SIN_SERVICIO, Problema, Rol, Turno
from turnogen.evaluacion import ContextoEvaluacion, evaluar
from turnogen.ag.algoritmo import Solucion

PATRON_ROTATIVO: tuple[Turno, ...] = (
    Turno.MANANA,
    Turno.MANANA,
    Turno.TARDE,
    Turno.TARDE,
    Turno.NOCHE,
    Turno.NOCHE,
    Turno.DESCANSO,
    Turno.DESCANSO,
)


def generar_rol_rotativo(problema: Problema) -> Rol:
    forma = (problema.numero_enfermeros, problema.dias)
    turnos = np.empty(forma, dtype=int)
    servicios = np.empty(forma, dtype=int)
    longitud = len(PATRON_ROTATIVO)
    for enfermero in range(problema.numero_enfermeros):
        desfase = enfermero % longitud
        for dia in range(problema.dias):
            turnos[enfermero, dia] = PATRON_ROTATIVO[(dia + desfase) % longitud]
        servicios[enfermero, :] = enfermero % problema.numero_servicios
        dias_libres = list(problema.enfermeros[enfermero].dias_no_disponibles)
        turnos[enfermero, dias_libres] = Turno.DESCANSO
    servicios[turnos == Turno.DESCANSO] = SIN_SERVICIO
    return Rol(turnos=turnos, servicios=servicios, horas_extra=np.zeros(forma, dtype=float))


def evaluar_rol_rotativo(problema: Problema) -> Solucion:
    rol = generar_rol_rotativo(problema)
    return Solucion(rol=rol, evaluacion=evaluar(rol, ContextoEvaluacion.desde_problema(problema)))
