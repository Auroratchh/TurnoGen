from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from turnogen.config import HORAS_POR_TURNO
from turnogen.dominio.modelos import Turno

SIN_SERVICIO = -1


@dataclass(frozen=True)
class Rol:
    turnos: np.ndarray
    servicios: np.ndarray
    horas_extra: np.ndarray

    def __post_init__(self) -> None:
        if not (self.turnos.shape == self.servicios.shape == self.horas_extra.shape):
            raise ValueError("Turnos, servicios y horas extra deben tener la misma forma")
        if self.turnos.ndim != 2:
            raise ValueError("El rol debe ser una matriz de enfermeros por días")

    @property
    def numero_enfermeros(self) -> int:
        return int(self.turnos.shape[0])

    @property
    def dias(self) -> int:
        return int(self.turnos.shape[1])

    @property
    def trabaja(self) -> np.ndarray:
        return self.turnos != Turno.DESCANSO

    def horas_trabajadas(self) -> np.ndarray:
        return self.trabaja.sum(axis=1) * HORAS_POR_TURNO + self.horas_extra.sum(axis=1)

    def firma(self) -> bytes:
        return self.turnos.tobytes() + self.servicios.tobytes() + np.round(self.horas_extra, 1).tobytes()
