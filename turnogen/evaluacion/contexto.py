from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from turnogen.dominio import Problema, Turno

SIN_PREFERENCIA = -1


@dataclass(frozen=True)
class ContextoEvaluacion:
    numero_enfermeros: int
    dias: int
    numero_servicios: int
    limite_horas_extra: float
    requerido: np.ndarray
    requerido_especialistas: np.ndarray
    es_especialista: np.ndarray
    horas_contratadas: np.ndarray
    no_disponible: np.ndarray
    descanso_solicitado: np.ndarray
    turno_preferido: np.ndarray

    @classmethod
    def desde_problema(cls, problema: Problema) -> ContextoEvaluacion:
        dias = problema.dias
        requerido_por_dia = np.array([servicio.minimo_personal for servicio in problema.servicios], dtype=float)
        especialistas_por_dia = np.array([servicio.minimo_especialistas for servicio in problema.servicios], dtype=float)
        no_disponible = np.zeros((problema.numero_enfermeros, dias), dtype=bool)
        descanso_solicitado = np.zeros((problema.numero_enfermeros, dias), dtype=bool)
        for indice, enfermero in enumerate(problema.enfermeros):
            no_disponible[indice, list(enfermero.dias_no_disponibles)] = True
            descanso_solicitado[indice, list(enfermero.dias_descanso_solicitados)] = True
        return cls(
            numero_enfermeros=problema.numero_enfermeros,
            dias=dias,
            numero_servicios=problema.numero_servicios,
            limite_horas_extra=problema.limite_horas_extra,
            requerido=np.broadcast_to(requerido_por_dia, (dias, *requerido_por_dia.shape)).copy(),
            requerido_especialistas=np.broadcast_to(especialistas_por_dia, (dias, *especialistas_por_dia.shape)).copy(),
            es_especialista=np.array([enfermero.es_especialista for enfermero in problema.enfermeros], dtype=bool),
            horas_contratadas=np.array([enfermero.horas_contratadas for enfermero in problema.enfermeros], dtype=float),
            no_disponible=no_disponible,
            descanso_solicitado=descanso_solicitado & ~no_disponible,
            turno_preferido=np.array(
                [SIN_PREFERENCIA if enfermero.turno_preferido is None else int(enfermero.turno_preferido) for enfermero in problema.enfermeros],
                dtype=int,
            ),
        )

    @property
    def turno_descanso(self) -> int:
        return int(Turno.DESCANSO)
