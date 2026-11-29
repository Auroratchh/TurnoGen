import numpy as np
import pytest

from turnogen.dominio import SIN_SERVICIO, Categoria, Enfermero, Problema, Rol, Servicio, Turno
from turnogen.evaluacion import ContextoEvaluacion

M, T, N, D = Turno.MANANA, Turno.TARDE, Turno.NOCHE, Turno.DESCANSO


def construir_rol(turnos: list[list[Turno]], servicio: int = 0, horas_extra: list[list[float]] | None = None) -> Rol:
    matriz_turnos = np.array([[int(turno) for turno in fila] for fila in turnos], dtype=int)
    servicios = np.where(matriz_turnos == D, SIN_SERVICIO, servicio)
    if horas_extra is None:
        matriz_horas = np.zeros(matriz_turnos.shape, dtype=float)
    else:
        matriz_horas = np.array(horas_extra, dtype=float)
    return Rol(turnos=matriz_turnos, servicios=servicios, horas_extra=matriz_horas)


@pytest.fixture
def problema_pequeno() -> Problema:
    enfermeros = (
        Enfermero("A", Categoria.ESPECIALISTA, 16.0, turno_preferido=Turno.MANANA),
        Enfermero("B", Categoria.GENERAL, 16.0, dias_descanso_solicitados=frozenset({1})),
        Enfermero("C", Categoria.GENERAL, 16.0, dias_no_disponibles=frozenset({2})),
    )
    servicios = (Servicio("Urgencias", minimo_personal=(1, 1, 1), minimo_especialistas=(1, 0, 0)),)
    return Problema(enfermeros=enfermeros, servicios=servicios, dias=3, limite_horas_extra=4.0)


@pytest.fixture
def contexto_pequeno(problema_pequeno: Problema) -> ContextoEvaluacion:
    return ContextoEvaluacion.desde_problema(problema_pequeno)
