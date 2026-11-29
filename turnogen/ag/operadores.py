from __future__ import annotations

import numpy as np

from turnogen.ag.codificacion import GEN_HORAS_EXTRA, GEN_SERVICIO, GEN_TURNO, GENES_POR_ASIGNACION
from turnogen.config import SIGMA_MUTACION_HORAS_EXTRA, SIGMA_MUTACION_SERVICIO, SIGMA_MUTACION_TURNO

SIGMAS_MUTACION = np.empty(GENES_POR_ASIGNACION)
SIGMAS_MUTACION[GEN_TURNO] = SIGMA_MUTACION_TURNO
SIGMAS_MUTACION[GEN_SERVICIO] = SIGMA_MUTACION_SERVICIO
SIGMAS_MUTACION[GEN_HORAS_EXTRA] = SIGMA_MUTACION_HORAS_EXTRA


def seleccion_por_torneo(aptitudes: np.ndarray, tamano_torneo: int, generador: np.random.Generator) -> int:
    competidores = generador.choice(aptitudes.size, size=tamano_torneo, replace=False)
    return int(competidores[np.argmax(aptitudes[competidores])])


def cruza_uniforme(
    padre: np.ndarray,
    madre: np.ndarray,
    probabilidad: float,
    generador: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    if generador.random() >= probabilidad:
        return padre.copy(), madre.copy()
    del_padre = generador.random(padre.shape[:2])[..., np.newaxis] < 0.5
    hijo_uno = np.where(del_padre, padre, madre)
    hijo_dos = np.where(del_padre, madre, padre)
    return hijo_uno, hijo_dos


def mutacion_gaussiana(cromosoma: np.ndarray, probabilidad: float, generador: np.random.Generator) -> np.ndarray:
    mutar = generador.random(cromosoma.shape) < probabilidad
    ruido = generador.normal(0.0, 1.0, size=cromosoma.shape) * SIGMAS_MUTACION
    return np.where(mutar, cromosoma + ruido, cromosoma)

