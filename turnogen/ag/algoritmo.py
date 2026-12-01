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
    tamano_antes_de_poda: int
    preferencias: float
    cobertura: float
    horas_extra: float
    horas_minimas: float


@dataclass(frozen=True)
class Solucion:
    rol: Rol
    evaluacion: Evaluacion

    @property
    def aptitud(self) -> float:
        return self.evaluacion.aptitud


@dataclass(frozen=True)
class Individuo:
    cromosoma: np.ndarray
    solucion: Solucion

    @property
    def aptitud(self) -> float:
        return self.solucion.aptitud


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
        poblacion = self._inicializar()
        historial: list[RegistroGeneracion] = []

        for generacion in range(1, self._parametros.generaciones + 1):
            descendencia = self._generar_descendencia(poblacion)
            ampliada = poblacion + descendencia
            registro = self._registrar(generacion, ampliada)
            historial.append(registro)
            if observador is not None:
                observador(registro)
            poblacion = self._podar(ampliada)

        return ResultadoAG(historial=tuple(historial), mejores=tuple(individuo.solucion for individuo in poblacion[:NUMERO_MEJORES]))

    def _inicializar(self) -> list[Individuo]:
        return [self._crear_individuo(crear_cromosoma(self._contexto, self._generador)) for _ in range(self._parametros.tamano_poblacion_inicial)]

    def _crear_individuo(self, cromosoma: np.ndarray) -> Individuo:
        rol = decodificar(cromosoma, self._contexto)
        return Individuo(cromosoma=cromosoma, solucion=Solucion(rol=rol, evaluacion=evaluar(rol, self._contexto)))

    def _generar_descendencia(self, poblacion: list[Individuo]) -> list[Individuo]:
        aptitudes = np.array([individuo.aptitud for individuo in poblacion])
        descendencia: list[Individuo] = []
        while len(descendencia) < self._parametros.tamano_poblacion_maxima:
            padre, madre = self._formar_pareja(poblacion, aptitudes)
            for hijo in cruza_uniforme(padre.cromosoma, madre.cromosoma, self._parametros.probabilidad_cruza, self._generador):
                if len(descendencia) == self._parametros.tamano_poblacion_maxima:
                    break
                mutado = mutacion_gaussiana(hijo, self._parametros.probabilidad_mutacion, self._generador)
                descendencia.append(self._crear_individuo(reparar(mutado, self._contexto, self._generador)))
        return descendencia

    def _formar_pareja(self, poblacion: list[Individuo], aptitudes: np.ndarray) -> tuple[Individuo, Individuo]:
        padre = poblacion[seleccion_por_torneo(aptitudes, self._parametros.tamano_torneo, self._generador)]
        madre = poblacion[seleccion_por_torneo(aptitudes, self._parametros.tamano_torneo, self._generador)]
        return padre, madre

    def _registrar(self, generacion: int, poblacion: list[Individuo]) -> RegistroGeneracion:
        aptitudes = np.array([individuo.aptitud for individuo in poblacion])
        mejor = poblacion[int(np.argmax(aptitudes))].solucion.evaluacion
        return RegistroGeneracion(
            generacion=generacion,
            mejor=float(aptitudes.max()),
            promedio=float(aptitudes.mean()),
            peor=float(aptitudes.min()),
            tamano_antes_de_poda=len(poblacion),
            preferencias=mejor.preferencias,
            cobertura=mejor.cobertura,
            horas_extra=mejor.horas_extra,
            horas_minimas=mejor.horas_minimas,
        )

    def _podar(self, poblacion: list[Individuo]) -> list[Individuo]:
        ordenados = sorted(poblacion, key=lambda individuo: individuo.aptitud, reverse=True)
        sobrevivientes: list[Individuo] = []
        firmas: set[bytes] = set()
        for individuo in ordenados:
            firma = individuo.solucion.rol.firma()
            if firma in firmas:
                continue
            firmas.add(firma)
            sobrevivientes.append(individuo)
            if len(sobrevivientes) == self._parametros.tamano_poblacion_maxima:
                break
        return sobrevivientes
