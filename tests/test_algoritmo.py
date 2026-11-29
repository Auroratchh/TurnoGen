import numpy as np
import pytest

from turnogen.ag import AlgoritmoGenetico
from turnogen.ag.codificacion import GEN_HORAS_EXTRA, crear_cromosoma, decodificar, reparar
from turnogen.ag.operadores import cruza_uniforme, mutacion_gaussiana, seleccion_por_torneo
from turnogen.datos import generar_problema_ejemplo
from turnogen.dominio import Escenario, ParametrosAG, Turno, aplicar_escenario
from turnogen.evaluacion import ContextoEvaluacion, evaluar
from turnogen.referencia import evaluar_rol_rotativo, generar_rol_rotativo

PARAMETROS_RAPIDOS = ParametrosAG(tamano_poblacion=30, generaciones=40, semilla=3)


@pytest.fixture(scope="module")
def problema():
    return generar_problema_ejemplo()


@pytest.fixture(scope="module")
def contexto(problema):
    return ContextoEvaluacion.desde_problema(problema)


def test_cromosoma_reparado_cumple_las_reglas(contexto):
    generador = np.random.default_rng(0)
    for _ in range(20):
        cromosoma = crear_cromosoma(contexto, generador)
        violaciones = evaluar(decodificar(cromosoma, contexto), contexto).violaciones
        assert violaciones.total == 0


def test_reparar_acota_genes(contexto):
    generador = np.random.default_rng(1)
    cromosoma = crear_cromosoma(contexto, generador) * 10 - 5
    reparado = reparar(cromosoma, contexto, generador)
    rol = decodificar(reparado, contexto)
    assert set(np.unique(rol.turnos)) <= {int(turno) for turno in Turno}
    assert rol.servicios.max() < contexto.numero_servicios
    assert reparado[..., GEN_HORAS_EXTRA].min() >= 0


def test_seleccion_por_torneo_elige_al_mejor_cuando_compiten_todos():
    aptitudes = np.array([0.1, 0.9, 0.5])
    assert seleccion_por_torneo(aptitudes, 3, np.random.default_rng(0)) == 1


def test_cruza_uniforme_mezcla_asignaciones_completas():
    padre = np.zeros((4, 5, 3))
    madre = np.ones((4, 5, 3))
    hijo, _ = cruza_uniforme(padre, madre, 1.0, np.random.default_rng(0))
    sumas = hijo.sum(axis=2)
    assert set(np.unique(sumas)) <= {0.0, 3.0}


def test_mutacion_con_probabilidad_cero_no_cambia_nada():
    cromosoma = np.random.default_rng(0).random((4, 5, 3))
    assert np.array_equal(mutacion_gaussiana(cromosoma, 0.0, np.random.default_rng(1)), cromosoma)


def test_algoritmo_mejora_y_entrega_tres_roles_distintos(problema):
    resultado = AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar()
    assert len(resultado.historial) == PARAMETROS_RAPIDOS.generaciones
    assert resultado.historial[-1].mejor >= resultado.historial[0].mejor
    assert len(resultado.mejores) == 3
    assert len({solucion.rol.firma() for solucion in resultado.mejores}) == 3
    aptitudes = [solucion.aptitud for solucion in resultado.mejores]
    assert aptitudes == sorted(aptitudes, reverse=True)


def test_algoritmo_es_reproducible_con_la_misma_semilla(problema):
    uno = AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar()
    otro = AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar()
    assert [registro.mejor for registro in uno.historial] == [registro.mejor for registro in otro.historial]


def test_observador_recibe_cada_generacion(problema):
    recibidas = []
    AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar(lambda registro: recibidas.append(registro.generacion))
    assert recibidas == list(range(1, PARAMETROS_RAPIDOS.generaciones + 1))


def test_algoritmo_funciona_con_falta_de_personal(problema):
    reducido = aplicar_escenario(problema, Escenario.FALTA_DE_PERSONAL, 2)
    resultado = AlgoritmoGenetico(reducido, PARAMETROS_RAPIDOS).ejecutar()
    assert resultado.mejores[0].rol.numero_enfermeros == reducido.numero_enfermeros


def test_rol_rotativo_respeta_dias_no_disponibles(problema):
    rol = generar_rol_rotativo(problema)
    contexto = ContextoEvaluacion.desde_problema(problema)
    assert not (rol.trabaja & contexto.no_disponible).any()
    assert evaluar_rol_rotativo(problema).evaluacion.violaciones.turno_tras_noche == 0
