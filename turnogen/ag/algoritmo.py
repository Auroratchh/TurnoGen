from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from turnogen.ag.codificacion import crear_cromosoma, decodificar, reparar
from turnogen.ag.operadores import (
    cruza_por_bloque_de_dias,
    cruza_por_enfermero,
    cruza_uniforme,
    mutacion_gaussiana,
    mutacion_por_reinicio,
    seleccion_por_ruleta,
    seleccion_por_torneo,
)
from turnogen.dominio import (
    EstrategiaCruza,
    EstrategiaEmparejamiento,
    EstrategiaMutacion,
    EstrategiaPoda,
    ParametrosAG,
    Problema,
    Rol,
)
from turnogen.evaluacion import ContextoEvaluacion, Evaluacion, evaluar

NUMERO_MEJORES = 3
PROPORCION_ELITE = 0.1

OPERADORES_CRUZA = {
    EstrategiaCruza.UNIFORME: cruza_uniforme,
    EstrategiaCruza.BLOQUE_DE_DIAS: cruza_por_bloque_de_dias,
    EstrategiaCruza.POR_ENFERMERO: cruza_por_enfermero,
}

OPERADORES_MUTACION = {
    EstrategiaMutacion.GAUSSIANA: mutacion_gaussiana,
    EstrategiaMutacion.REINICIO_ALEATORIO: mutacion_por_reinicio,
}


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
        self._cruzar = OPERADORES_CRUZA[parametros.cruza]
        self._mutar = OPERADORES_MUTACION[parametros.mutacion]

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
            for hijo in self._cruzar(padre.cromosoma, madre.cromosoma, self._parametros.probabilidad_cruza, self._generador):
                if len(descendencia) == self._parametros.tamano_poblacion_maxima:
                    break
                mutado = self._mutar(hijo, self._parametros.probabilidad_mutacion, self._generador)
                descendencia.append(self._crear_individuo(reparar(mutado, self._contexto, self._generador)))
        return descendencia

    def _formar_pareja(self, poblacion: list[Individuo], aptitudes: np.ndarray) -> tuple[Individuo, Individuo]:
        return poblacion[self._seleccionar(aptitudes)], poblacion[self._seleccionar(aptitudes)]

    def _seleccionar(self, aptitudes: np.ndarray) -> int:
        if self._parametros.emparejamiento is EstrategiaEmparejamiento.RULETA:
            return seleccion_por_ruleta(aptitudes, self._generador)
        tamano = min(self._parametros.tamano_torneo, aptitudes.size)
        return seleccion_por_torneo(aptitudes, tamano, self._generador)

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
        unicos = self._sin_repetidos(sorted(poblacion, key=lambda individuo: individuo.aptitud, reverse=True))
        maximo = self._parametros.tamano_poblacion_maxima
        if self._parametros.poda is EstrategiaPoda.MEJORES or len(unicos) <= maximo:
            return unicos[:maximo]
        elite = max(1, int(maximo * PROPORCION_ELITE))
        restantes = unicos[elite:]
        elegidos = self._generador.choice(len(restantes), size=maximo - elite, replace=False)
        sobrevivientes = unicos[:elite] + [restantes[indice] for indice in sorted(elegidos)]
        return sorted(sobrevivientes, key=lambda individuo: individuo.aptitud, reverse=True)

    @staticmethod
    def _sin_repetidos(ordenados: list[Individuo]) -> list[Individuo]:
        unicos: list[Individuo] = []
        firmas: set[bytes] = set()
        for individuo in ordenados:
            firma = individuo.solucion.rol.firma()
            if firma not in firmas:
                firmas.add(firma)
                unicos.append(individuo)
        return unicos
