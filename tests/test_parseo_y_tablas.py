import pandas as pd
import pytest

from turnogen.datos import (
    SERVICIOS_EJEMPLO,
    dias_desde_seleccion,
    horas_contratadas_para,
    opciones_horas_contratadas,
    enfermeros_a_tabla,
    formatear_dias,
    generar_enfermeros_ejemplo,
    parsear_dias,
    servicios_a_tabla,
    tabla_a_enfermeros,
    tabla_a_servicios,
)


def test_parsear_dias_con_rangos_y_espacios():
    assert parsear_dias(" 1, 3-5 ,7", 14) == frozenset({0, 2, 3, 4, 6})


def test_parsear_dias_vacio():
    assert parsear_dias("", 14) == frozenset()
    assert parsear_dias(None, 14) == frozenset()


@pytest.mark.parametrize("texto", ["0", "15", "5-3", "a"])
def test_parsear_dias_invalidos(texto):
    with pytest.raises(ValueError):
        parsear_dias(texto, 14)


def test_formatear_dias_agrupa_rangos():
    assert formatear_dias(frozenset({0, 1, 2, 5, 7, 8})) == "1-3, 6, 8-9"


def test_ida_y_vuelta_de_enfermeros():
    enfermeros = generar_enfermeros_ejemplo(dias=14)
    resultado = tabla_a_enfermeros(enfermeros_a_tabla(enfermeros), 14)
    assert resultado.es_valido
    assert resultado.elementos == enfermeros


def test_ida_y_vuelta_de_servicios():
    resultado = tabla_a_servicios(servicios_a_tabla(SERVICIOS_EJEMPLO))
    assert resultado.es_valido
    assert resultado.elementos == SERVICIOS_EJEMPLO


def test_tabla_con_errores_reporta_la_fila():
    tabla = enfermeros_a_tabla(generar_enfermeros_ejemplo(dias=14)[:1])
    tabla.at[0, "Días no disponibles"] = ["30"]
    resultado = tabla_a_enfermeros(tabla, 14)
    assert not resultado.es_valido
    assert "fila 1" in resultado.errores[0]


def test_filas_vacias_se_ignoran():
    tabla = pd.concat([servicios_a_tabla(SERVICIOS_EJEMPLO), pd.DataFrame([{"Servicio": None}])], ignore_index=True)
    assert len(tabla_a_servicios(tabla).elementos) == len(SERVICIOS_EJEMPLO)


def test_dias_desde_seleccion_acepta_listas():
    assert dias_desde_seleccion(["3", "1", "7"], 14) == frozenset({0, 2, 6})
    assert dias_desde_seleccion([], 14) == frozenset()
    assert dias_desde_seleccion(None, 14) == frozenset()


def test_dias_desde_seleccion_rechaza_dias_fuera_del_periodo():
    with pytest.raises(ValueError):
        dias_desde_seleccion(["15"], 14)


def test_horas_contratadas_se_ajustan_a_los_dias():
    assert horas_contratadas_para(14) == 80
    assert horas_contratadas_para(7) == 40
    assert horas_contratadas_para(14) in opciones_horas_contratadas(14)
