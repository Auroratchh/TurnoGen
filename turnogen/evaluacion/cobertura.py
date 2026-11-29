from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from turnogen.config import HORAS_POR_TURNO
from turnogen.dominio import Rol, Turno
from turnogen.evaluacion.contexto import ContextoEvaluacion


@dataclass(frozen=True)
class Cobertura:
    asignado: np.ndarray
    especialistas: np.ndarray
    requerido: np.ndarray
    requerido_especialistas: np.ndarray

    @property
    def cubierto(self) -> np.ndarray:
        return np.minimum(self.asignado, self.requerido)

    @property
    def especialistas_cubiertos(self) -> np.ndarray:
        return np.minimum(self.especialistas, self.requerido_especialistas)

    @property
    def faltante(self) -> np.ndarray:
        return np.maximum(self.requerido - self.asignado, 0.0)

    @property
    def especialistas_faltantes(self) -> np.ndarray:
        return np.maximum(self.requerido_especialistas - self.especialistas, 0.0)

    @property
    def total_requerido(self) -> float:
        return float(self.requerido.sum() + self.requerido_especialistas.sum())

    @property
    def total_cubierto(self) -> float:
        return float(self.cubierto.sum() + self.especialistas_cubiertos.sum())


def calcular_cobertura(rol: Rol, contexto: ContextoEvaluacion) -> Cobertura:
    forma = (contexto.dias, contexto.numero_servicios, 3)
    asignado = np.zeros(forma, dtype=float)
    especialistas = np.zeros(forma, dtype=float)

    enfermeros, dias = np.nonzero(rol.trabaja)
    servicios = rol.servicios[enfermeros, dias]
    turnos = rol.turnos[enfermeros, dias]
    np.add.at(asignado, (dias, servicios, turnos), 1.0)

    mascara_especialista = contexto.es_especialista[enfermeros]
    np.add.at(
        especialistas,
        (dias[mascara_especialista], servicios[mascara_especialista], turnos[mascara_especialista]),
        1.0,
    )

    horas = rol.horas_extra[enfermeros, dias]
    con_horas = horas > 0
    dias_siguientes = np.where(turnos == Turno.NOCHE, dias + 1, dias)
    turnos_siguientes = np.where(turnos == Turno.NOCHE, int(Turno.MANANA), turnos + 1)
    dentro_del_periodo = con_horas & (dias_siguientes < contexto.dias)
    indices_siguientes = (
        dias_siguientes[dentro_del_periodo],
        servicios[dentro_del_periodo],
        turnos_siguientes[dentro_del_periodo],
    )
    fraccion = horas[dentro_del_periodo] / HORAS_POR_TURNO
    np.add.at(asignado, indices_siguientes, fraccion)

    especialista_con_horas = mascara_especialista[dentro_del_periodo]
    np.add.at(
        especialistas,
        tuple(indice[especialista_con_horas] for indice in indices_siguientes),
        fraccion[especialista_con_horas],
    )

    return Cobertura(
        asignado=asignado,
        especialistas=especialistas,
        requerido=contexto.requerido,
        requerido_especialistas=contexto.requerido_especialistas,
    )
