from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from turnogen.ag.codificacion import crear_cromosoma, decodificar, reparar
from turnogen.ag.operadores import cruza_uniforme, mutacion_gaussiana, seleccion_por_torneo
from turnogen.dominio import ParametrosAG, Problema, Rol
from turnogen.evaluacion import ContextoEvaluacion, Evaluacion, evaluar

NUMERO_MEJORES = 3


@dataclass(frozen=True)
class RegistroGeneracion:
    generacion: int
    mejor: float
    promedio: float
    peor: float


@dataclass(frozen=True)
class Solucion:
    rol: Rol
    evaluacion: Evaluacion

    @property
    def aptitud(self) -> float:
        return self.evaluacion.aptitud


@dataclass(frozen=True)
class ResultadoAG:
    historial: tuple[RegistroGeneracion, ...]
    mejores: tuple[Solucion, ...]


ObservadorProgreso = Callable[[RegistroGeneracion], None]


class AlgoritmoGenetico:
    def __init__(self, problema: Problema, parametros: ParametrosAG) -> None:
        self._parametros = parametros
        self._contexto = ContextoEvaluacion.desde_problema(problema)
        self._generador = np.random.default_rng(parametros.semilla)

    @property
    def contexto(self) -> ContextoEvaluacion:
        return self._contexto

    def ejecutar(self, observador: ObservadorProgreso | None = None) -> ResultadoAG:
        poblacion = [crear_cromosoma(self._contexto, self._generador) for _ in range(self._parametros.tamano_poblacion)]
        historial: list[RegistroGeneracion] = []

        for generacion in range(1, self._parametros.generaciones + 1):
            aptitudes = self._calcular_aptitudes(poblacion)
            registro = RegistroGeneracion(
                generacion=generacion,
                mejor=float(aptitudes.max()),
                promedio=float(aptitudes.mean()),
                peor=float(aptitudes.min()),
            )
            historial.append(registro)
            if observador is not None:
                observador(registro)
            if generacion < self._parametros.generaciones:
                poblacion = self._siguiente_generacion(poblacion, aptitudes)

        return ResultadoAG(historial=tuple(historial), mejores=self._seleccionar_mejores(poblacion))

    def _calcular_aptitudes(self, poblacion: list[np.ndarray]) -> np.ndarray:
        return np.array([evaluar(decodificar(cromosoma, self._contexto), self._contexto).aptitud for cromosoma in poblacion])

    def _siguiente_generacion(self, poblacion: list[np.ndarray], aptitudes: np.ndarray) -> list[np.ndarray]:
        orden = np.argsort(aptitudes)[::-1]
        nueva = [poblacion[indice].copy() for indice in orden[: self._parametros.elitismo]]
        while len(nueva) < self._parametros.tamano_poblacion:
            padre = poblacion[seleccion_por_torneo(aptitudes, self._parametros.tamano_torneo, self._generador)]
            madre = poblacion[seleccion_por_torneo(aptitudes, self._parametros.tamano_torneo, self._generador)]
            for hijo in cruza_uniforme(padre, madre, self._parametros.probabilidad_cruza, self._generador):
                if len(nueva) == self._parametros.tamano_poblacion:
                    break
                mutado = mutacion_gaussiana(hijo, self._parametros.probabilidad_mutacion, self._generador)
                nueva.append(reparar(mutado, self._contexto, self._generador))
        return nueva

    def _seleccionar_mejores(self, poblacion: list[np.ndarray]) -> tuple[Solucion, ...]:
        soluciones = []
        for cromosoma in poblacion:
            rol = decodificar(cromosoma, self._contexto)
            soluciones.append(Solucion(rol=rol, evaluacion=evaluar(rol, self._contexto)))
        soluciones.sort(key=lambda solucion: solucion.aptitud, reverse=True)

        mejores: list[Solucion] = []
        firmas: set[bytes] = set()
        for solucion in soluciones:
            firma = solucion.rol.firma()
            if firma in firmas:
                continue
            firmas.add(firma)
            mejores.append(solucion)
            if len(mejores) == NUMERO_MEJORES:
                break
        return tuple(mejores)
