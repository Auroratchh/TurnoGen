from __future__ import annotations

import numpy as np

from turnogen.config import DIAS_PREDETERMINADOS, HORAS_POR_TURNO, LIMITE_HORAS_EXTRA_PREDETERMINADO
from turnogen.dominio import Categoria, Enfermero, Problema, Servicio, Turno

NUMERO_ENFERMEROS_EJEMPLO = 16
NUMERO_ESPECIALISTAS_EJEMPLO = 5
TURNOS_POR_SEMANA_EJEMPLO = 5

SERVICIOS_EJEMPLO: tuple[Servicio, ...] = (
    Servicio(nombre="Urgencias", minimo_personal=(2, 2, 1), minimo_especialistas=(1, 1, 1)),
    Servicio(nombre="Hospitalización", minimo_personal=(2, 1, 1), minimo_especialistas=(0, 0, 0)),
)


def horas_contratadas_para(dias: int) -> float:
    turnos = max(1, round(dias * TURNOS_POR_SEMANA_EJEMPLO / 7))
    return turnos * HORAS_POR_TURNO


def generar_enfermeros_ejemplo(
    dias: int = DIAS_PREDETERMINADOS,
    cantidad: int = NUMERO_ENFERMEROS_EJEMPLO,
    semilla: int = 7,
) -> tuple[Enfermero, ...]:
    generador = np.random.default_rng(semilla)
    horas_contratadas = horas_contratadas_para(dias)
    enfermeros = []
    for indice in range(cantidad):
        es_especialista = indice < NUMERO_ESPECIALISTAS_EJEMPLO
        no_disponibles = _dias_aleatorios(generador, dias, probabilidad=0.25, maximo=2)
        descansos = _periodo_aleatorio(generador, dias, probabilidad=0.6) - no_disponibles
        turno_preferido = None
        if generador.random() < 0.5:
            turno_preferido = Turno(int(generador.integers(0, 3)))
        enfermeros.append(
            Enfermero(
                identificador=f"ENF-{indice + 1:02d}",
                categoria=Categoria.ESPECIALISTA if es_especialista else Categoria.GENERAL,
                horas_contratadas=horas_contratadas,
                dias_no_disponibles=no_disponibles,
                dias_descanso_solicitados=descansos,
                turno_preferido=turno_preferido,
            )
        )
    return tuple(enfermeros)


def generar_problema_ejemplo(dias: int = DIAS_PREDETERMINADOS, semilla: int = 7) -> Problema:
    return Problema(
        enfermeros=generar_enfermeros_ejemplo(dias=dias, semilla=semilla),
        servicios=SERVICIOS_EJEMPLO,
        dias=dias,
        limite_horas_extra=LIMITE_HORAS_EXTRA_PREDETERMINADO,
    )


def _dias_aleatorios(generador: np.random.Generator, dias: int, probabilidad: float, maximo: int) -> frozenset[int]:
    if generador.random() >= probabilidad:
        return frozenset()
    cantidad = int(generador.integers(1, maximo + 1))
    return frozenset(int(dia) for dia in generador.choice(dias, size=min(cantidad, dias), replace=False))


def _periodo_aleatorio(generador: np.random.Generator, dias: int, probabilidad: float) -> frozenset[int]:
    if generador.random() >= probabilidad:
        return frozenset()
    duracion = int(generador.integers(1, 3))
    inicio = int(generador.integers(0, max(dias - duracion, 0) + 1))
    return frozenset(range(inicio, min(inicio + duracion, dias)))
