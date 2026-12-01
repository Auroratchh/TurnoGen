from __future__ import annotations

import numpy as np

from turnogen.ag.codificacion import (
    GEN_HORAS_EXTRA,
    GEN_SERVICIO,
    GEN_TURNO,
    GENES_POR_ASIGNACION,
    NUMERO_TURNOS,
)
from turnogen.config import (
    MAX_HORAS_EXTRA_POR_DIA,
    SIGMA_MUTACION_HORAS_EXTRA,
    SIGMA_MUTACION_SERVICIO,
    SIGMA_MUTACION_TURNO,
)

SIGMAS_MUTACION = np.empty(GENES_POR_ASIGNACION)
SIGMAS_MUTACION[GEN_TURNO] = SIGMA_MUTACION_TURNO
SIGMAS_MUTACION[GEN_SERVICIO] = SIGMA_MUTACION_SERVICIO
SIGMAS_MUTACION[GEN_HORAS_EXTRA] = SIGMA_MUTACION_HORAS_EXTRA

LIMITES_SUPERIORES = np.empty(GENES_POR_ASIGNACION)
LIMITES_SUPERIORES[GEN_TURNO] = NUMERO_TURNOS
LIMITES_SUPERIORES[GEN_SERVICIO] = 1.0
LIMITES_SUPERIORES[GEN_HORAS_EXTRA] = MAX_HORAS_EXTRA_POR_DIA

Hijos = tuple[np.ndarray, np.ndarray]


def seleccion_por_torneo(aptitudes: np.ndarray, tamano_torneo: int, generador: np.random.Generator) -> int:
    competidores = generador.choice(aptitudes.size, size=tamano_torneo, replace=False)
    return int(competidores[np.argmax(aptitudes[competidores])])


def seleccion_por_ruleta(aptitudes: np.ndarray, generador: np.random.Generator) -> int:
    total = float(aptitudes.sum())
    if total <= 0:
        return int(generador.integers(aptitudes.size))
    return int(generador.choice(aptitudes.size, p=aptitudes / total))


def cruza_uniforme(padre: np.ndarray, madre: np.ndarray, probabilidad: float, generador: np.random.Generator) -> Hijos:
    if generador.random() >= probabilidad:
        return padre.copy(), madre.copy()
    del_padre = generador.random(padre.shape[:2])[..., np.newaxis] < 0.5
    return _combinar(padre, madre, del_padre)


def cruza_por_bloque_de_dias(padre: np.ndarray, madre: np.ndarray, probabilidad: float, generador: np.random.Generator) -> Hijos:
    dias = padre.shape[1]
    if generador.random() >= probabilidad or dias < 2:
        return padre.copy(), madre.copy()
    corte = int(generador.integers(1, dias))
    del_padre = np.zeros(padre.shape[:2], dtype=bool)
    del_padre[:, :corte] = True
    return _combinar(padre, madre, del_padre[..., np.newaxis])


def cruza_por_enfermero(padre: np.ndarray, madre: np.ndarray, probabilidad: float, generador: np.random.Generator) -> Hijos:
    if generador.random() >= probabilidad:
        return padre.copy(), madre.copy()
    enfermeros = generador.random(padre.shape[0]) < 0.5
    del_padre = np.broadcast_to(enfermeros[:, np.newaxis], padre.shape[:2])
    return _combinar(padre, madre, del_padre[..., np.newaxis])


def mutacion_gaussiana(cromosoma: np.ndarray, probabilidad: float, generador: np.random.Generator) -> np.ndarray:
    mutar = generador.random(cromosoma.shape) < probabilidad
    ruido = generador.normal(0.0, 1.0, size=cromosoma.shape) * SIGMAS_MUTACION
    return np.where(mutar, cromosoma + ruido, cromosoma)


def mutacion_por_reinicio(cromosoma: np.ndarray, probabilidad: float, generador: np.random.Generator) -> np.ndarray:
    mutar = generador.random(cromosoma.shape) < probabilidad
    nuevos = generador.random(cromosoma.shape) * LIMITES_SUPERIORES
    return np.where(mutar, nuevos, cromosoma)


def _combinar(padre: np.ndarray, madre: np.ndarray, del_padre: np.ndarray) -> Hijos:
    return np.where(del_padre, padre, madre), np.where(del_padre, madre, padre)
