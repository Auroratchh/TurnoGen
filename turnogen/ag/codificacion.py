from __future__ import annotations

import numpy as np

from turnogen.config import (
    HORAS_POR_TURNO,
    MAX_DIAS_CONSECUTIVOS,
    MAX_HORAS_EXTRA_POR_DIA,
    PROBABILIDAD_HORAS_EXTRA_INICIAL,
)
from turnogen.dominio import SIN_SERVICIO, Rol, Turno
from turnogen.evaluacion.contexto import ContextoEvaluacion

GEN_TURNO = 0
GEN_SERVICIO = 1
GEN_HORAS_EXTRA = 2
GENES_POR_ASIGNACION = 3

NUMERO_TURNOS = len(Turno)
MARGEN = 1e-6
VALOR_GEN_DESCANSO = float(Turno.DESCANSO) + 0.5


def crear_cromosoma(contexto: ContextoEvaluacion, generador: np.random.Generator) -> np.ndarray:
    forma = (contexto.numero_enfermeros, contexto.dias)
    cromosoma = np.empty((*forma, GENES_POR_ASIGNACION), dtype=float)
    cromosoma[..., GEN_TURNO] = generador.uniform(0.0, NUMERO_TURNOS, size=forma)
    cromosoma[..., GEN_SERVICIO] = generador.uniform(0.0, 1.0, size=forma)
    con_horas = generador.random(forma) < PROBABILIDAD_HORAS_EXTRA_INICIAL
    cromosoma[..., GEN_HORAS_EXTRA] = generador.uniform(0.0, MAX_HORAS_EXTRA_POR_DIA, size=forma) * con_horas
    return reparar(cromosoma, contexto, generador)


def reparar(cromosoma: np.ndarray, contexto: ContextoEvaluacion, generador: np.random.Generator) -> np.ndarray:
    reparado = cromosoma.copy()
    _acotar_genes(reparado)
    turnos = decodificar_turnos(reparado)
    turnos[contexto.no_disponible] = Turno.DESCANSO
    _reparar_turno_tras_noche(turnos)
    _reparar_dias_consecutivos(turnos)
    _reparar_exceso_jornada(turnos, contexto, generador)
    genes_turno = reparado[..., GEN_TURNO]
    pasan_a_descanso = (turnos == Turno.DESCANSO) & (np.floor(genes_turno) != Turno.DESCANSO)
    genes_turno[pasan_a_descanso] = VALOR_GEN_DESCANSO
    _reparar_horas_extra(reparado, turnos, contexto)
    return reparado


def decodificar_turnos(cromosoma: np.ndarray) -> np.ndarray:
    return np.floor(cromosoma[..., GEN_TURNO]).astype(int)


def decodificar(cromosoma: np.ndarray, contexto: ContextoEvaluacion) -> Rol:
    turnos = decodificar_turnos(cromosoma)
    servicios = np.floor(cromosoma[..., GEN_SERVICIO] * contexto.numero_servicios).astype(int)
    descansa = turnos == Turno.DESCANSO
    servicios[descansa] = SIN_SERVICIO
    horas_extra = np.floor(cromosoma[..., GEN_HORAS_EXTRA] * 2.0) / 2.0
    horas_extra[descansa] = 0.0
    return Rol(turnos=turnos, servicios=servicios, horas_extra=horas_extra)


def _acotar_genes(cromosoma: np.ndarray) -> None:
    cromosoma[..., GEN_TURNO] = np.clip(cromosoma[..., GEN_TURNO], 0.0, NUMERO_TURNOS - MARGEN)
    cromosoma[..., GEN_SERVICIO] = np.clip(cromosoma[..., GEN_SERVICIO], 0.0, 1.0 - MARGEN)
    cromosoma[..., GEN_HORAS_EXTRA] = np.clip(cromosoma[..., GEN_HORAS_EXTRA], 0.0, MAX_HORAS_EXTRA_POR_DIA)


def _reparar_turno_tras_noche(turnos: np.ndarray) -> None:
    for dia in range(turnos.shape[1] - 1):
        siguiente = turnos[:, dia + 1]
        invalido = (turnos[:, dia] == Turno.NOCHE) & ((siguiente == Turno.MANANA) | (siguiente == Turno.TARDE))
        siguiente[invalido] = Turno.DESCANSO


def _reparar_dias_consecutivos(turnos: np.ndarray) -> None:
    racha = np.zeros(turnos.shape[0], dtype=int)
    for dia in range(turnos.shape[1]):
        racha = (racha + 1) * (turnos[:, dia] != Turno.DESCANSO)
        excede = racha > MAX_DIAS_CONSECUTIVOS
        if excede.any():
            turnos[excede, dia] = Turno.DESCANSO
            racha[excede] = 0


def _reparar_exceso_jornada(turnos: np.ndarray, contexto: ContextoEvaluacion, generador: np.random.Generator) -> None:
    turnos_permitidos = np.floor(contexto.horas_contratadas / HORAS_POR_TURNO).astype(int)
    trabaja = turnos != Turno.DESCANSO
    exceso = trabaja.sum(axis=1) - turnos_permitidos
    for enfermero in np.flatnonzero(exceso > 0):
        dias_trabajados = np.flatnonzero(trabaja[enfermero])
        dias_a_liberar = generador.choice(dias_trabajados, size=int(exceso[enfermero]), replace=False)
        turnos[enfermero, dias_a_liberar] = Turno.DESCANSO


def _reparar_horas_extra(cromosoma: np.ndarray, turnos: np.ndarray, contexto: ContextoEvaluacion) -> None:
    horas = cromosoma[..., GEN_HORAS_EXTRA]
    horas[turnos == Turno.DESCANSO] = 0.0
    totales = horas.sum(axis=1)
    excede = totales > contexto.limite_horas_extra
    if np.any(excede):
        escala = np.where(excede, contexto.limite_horas_extra / np.where(totales > 0, totales, 1.0), 1.0)
        horas *= escala[:, np.newaxis]
