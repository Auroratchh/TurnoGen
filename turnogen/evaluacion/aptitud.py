from __future__ import annotations

from dataclasses import dataclass

from turnogen.config import FACTOR_PENALIZACION
from turnogen.dominio import Rol
from turnogen.evaluacion.cobertura import Cobertura, calcular_cobertura
from turnogen.evaluacion.contexto import ContextoEvaluacion
from turnogen.evaluacion.objetivos import (
    cobertura_servicios,
    cumplimiento_horas_minimas,
    cumplimiento_preferencias,
    horas_extra_normalizadas,
    total_horas_extra,
)
from turnogen.evaluacion.restricciones import Violaciones, contar_violaciones


@dataclass(frozen=True)
class Evaluacion:
    preferencias: float
    cobertura: float
    horas_extra: float
    horas_extra_normalizadas: float
    horas_minimas: float
    violaciones: Violaciones
    detalle_cobertura: Cobertura

    @property
    def aptitud_sin_penalizacion(self) -> float:
        return self.preferencias * self.cobertura * self.horas_minimas / (1.0 + self.horas_extra_normalizadas)

    @property
    def factor_penalizacion(self) -> float:
        return 1.0 / (1.0 + FACTOR_PENALIZACION * self.violaciones.total)

    @property
    def aptitud(self) -> float:
        return self.aptitud_sin_penalizacion * self.factor_penalizacion


def evaluar(rol: Rol, contexto: ContextoEvaluacion) -> Evaluacion:
    cobertura = calcular_cobertura(rol, contexto)
    horas_extra = total_horas_extra(rol)
    return Evaluacion(
        preferencias=cumplimiento_preferencias(rol, contexto),
        cobertura=cobertura_servicios(cobertura),
        horas_extra=horas_extra,
        horas_extra_normalizadas=horas_extra_normalizadas(horas_extra, contexto),
        horas_minimas=cumplimiento_horas_minimas(rol, contexto),
        violaciones=contar_violaciones(rol, contexto),
        detalle_cobertura=cobertura,
    )
