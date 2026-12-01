from dataclasses import replace

import numpy as np
import pytest

from turnogen.ag import AlgoritmoGenetico
from turnogen.ag.codificacion import GEN_HORAS_EXTRA, crear_cromosoma, decodificar, reparar
from turnogen.ag.operadores import (
    LIMITES_SUPERIORES,
    cruza_por_bloque_de_dias,
    cruza_por_enfermero,
    cruza_uniforme,
    mutacion_gaussiana,
    mutacion_por_reinicio,
    seleccion_por_ruleta,
    seleccion_por_torneo,
)
from turnogen.datos import generar_problema_ejemplo
from turnogen.dominio import (
    Escenario,
    EstrategiaCruza,
    EstrategiaEmparejamiento,
    EstrategiaMutacion,
    EstrategiaPoda,
    ParametrosAG,
    Turno,
    aplicar_escenario,
)
from turnogen.evaluacion import ContextoEvaluacion, evaluar
from turnogen.referencia import evaluar_rol_rotativo, generar_rol_rotativo

PARAMETROS_RAPIDOS = ParametrosAG(tamano_poblacion_inicial=10, tamano_poblacion_maxima=20, generaciones=40, semilla=3)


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


def test_poda_respeta_la_poblacion_maxima(problema):
    resultado = AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar()
    primero, segundo = resultado.historial[0], resultado.historial[1]
    assert primero.tamano_antes_de_poda == PARAMETROS_RAPIDOS.tamano_poblacion_inicial + PARAMETROS_RAPIDOS.tamano_poblacion_maxima
    assert segundo.tamano_antes_de_poda <= 2 * PARAMETROS_RAPIDOS.tamano_poblacion_maxima


def test_la_mejor_aptitud_nunca_empeora(problema):
    resultado = AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar()
    mejores = [registro.mejor for registro in resultado.historial]
    assert all(siguiente >= anterior for anterior, siguiente in zip(mejores, mejores[1:]))


def test_historial_registra_las_variables_del_mejor(problema):
    resultado = AlgoritmoGenetico(problema, PARAMETROS_RAPIDOS).ejecutar()
    for registro in resultado.historial:
        assert 0.0 <= registro.preferencias <= 1.0
        assert 0.0 <= registro.cobertura <= 1.0
        assert 0.0 <= registro.horas_minimas <= 1.0
        assert registro.horas_extra >= 0.0
    ultimo = resultado.historial[-1]
    assert ultimo.cobertura == resultado.mejores[0].evaluacion.cobertura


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


def test_ruleta_favorece_a_los_mas_aptos():
    aptitudes = np.array([0.0, 0.0, 1.0])
    generador = np.random.default_rng(0)
    assert all(seleccion_por_ruleta(aptitudes, generador) == 2 for _ in range(20))


def test_ruleta_con_aptitudes_en_cero_elige_al_azar():
    aptitudes = np.zeros(4)
    elegidos = {seleccion_por_ruleta(aptitudes, np.random.default_rng(semilla)) for semilla in range(30)}
    assert len(elegidos) > 1


def test_cruza_por_bloque_de_dias_corta_en_un_solo_punto():
    padre = np.zeros((3, 6, 3))
    madre = np.ones((3, 6, 3))
    hijo, _ = cruza_por_bloque_de_dias(padre, madre, 1.0, np.random.default_rng(2))
    por_dia = hijo[0, :, 0]
    assert por_dia[0] == 0 and por_dia[-1] == 1
    assert np.count_nonzero(np.diff(por_dia)) == 1
    assert np.array_equal(hijo[0], hijo[1])


def test_cruza_por_enfermero_copia_filas_completas():
    padre = np.zeros((6, 5, 3))
    madre = np.ones((6, 5, 3))
    hijo, _ = cruza_por_enfermero(padre, madre, 1.0, np.random.default_rng(1))
    for fila in hijo:
        assert np.unique(fila).size == 1


def test_mutacion_por_reinicio_respeta_los_rangos():
    cromosoma = np.zeros((4, 5, 3))
    mutado = mutacion_por_reinicio(cromosoma, 1.0, np.random.default_rng(0))
    assert (mutado >= 0).all()
    assert (mutado < LIMITES_SUPERIORES).all()


@pytest.mark.parametrize(
    "cambios",
    [
        {"emparejamiento": EstrategiaEmparejamiento.RULETA},
        {"cruza": EstrategiaCruza.BLOQUE_DE_DIAS},
        {"cruza": EstrategiaCruza.POR_ENFERMERO},
        {"mutacion": EstrategiaMutacion.REINICIO_ALEATORIO},
        {"poda": EstrategiaPoda.ELITISMO_ALEATORIO},
    ],
)
def test_todas_las_estrategias_producen_roles_validos(problema, cambios):
    resultado = AlgoritmoGenetico(problema, replace(PARAMETROS_RAPIDOS, **cambios)).ejecutar()
    assert len(resultado.mejores) == 3
    assert resultado.mejores[0].evaluacion.violaciones.total == 0
    assert resultado.historial[-1].mejor > resultado.historial[0].mejor
