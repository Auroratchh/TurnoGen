import pytest

from conftest import D, M, N, T, construir_rol
from turnogen.evaluacion import calcular_cobertura, evaluar
from turnogen.evaluacion.objetivos import (
    cobertura_servicios,
    cumplimiento_horas_minimas,
    cumplimiento_preferencias,
)
from turnogen.evaluacion.restricciones import (
    contar_dias_no_disponibles,
    contar_exceso_dias_consecutivos,
    contar_exceso_horas_extra,
    contar_exceso_jornada,
    contar_turno_tras_noche,
)


def test_cobertura_completa(contexto_pequeno):
    rol = construir_rol([[M, M, M], [T, D, T], [N, N, D]])
    cobertura = calcular_cobertura(rol, contexto_pequeno)
    assert cobertura.faltante[0].sum() == 0
    assert cobertura.faltante[1].sum() == 1
    assert cobertura.faltante[2].sum() == 1


def test_horas_extra_cubren_parte_del_turno_siguiente(contexto_pequeno):
    sin_extra = construir_rol([[M, M, M], [D, D, D], [D, D, D]])
    con_extra = construir_rol([[M, M, M], [D, D, D], [D, D, D]], horas_extra=[[4, 0, 0], [0, 0, 0], [0, 0, 0]])
    asignado_sin = calcular_cobertura(sin_extra, contexto_pequeno).asignado
    asignado_con = calcular_cobertura(con_extra, contexto_pequeno).asignado
    assert asignado_con[0, 0, T] - asignado_sin[0, 0, T] == pytest.approx(0.5)


def test_horas_extra_de_noche_cubren_la_manana_siguiente(contexto_pequeno):
    rol = construir_rol([[D, D, D], [D, D, D], [N, D, D]], horas_extra=[[0, 0, 0], [0, 0, 0], [8, 0, 0]])
    asignado = calcular_cobertura(rol, contexto_pequeno).asignado
    assert asignado[1, 0, M] == pytest.approx(1.0)


def test_especialistas_cuentan_en_la_cobertura(contexto_pequeno):
    con_especialista = construir_rol([[M, M, M], [T, T, D], [N, N, D]])
    sin_especialista = construir_rol([[T, T, D], [M, M, M], [N, N, D]])
    assert cobertura_servicios(calcular_cobertura(con_especialista, contexto_pequeno)) > cobertura_servicios(
        calcular_cobertura(sin_especialista, contexto_pequeno)
    )


def test_preferencias_de_descanso_y_turno(contexto_pequeno):
    cumplidas = construir_rol([[M, M, M], [T, D, T], [N, N, D]])
    incumplidas = construir_rol([[T, T, T], [T, T, T], [N, N, D]])
    assert cumplimiento_preferencias(cumplidas, contexto_pequeno) == pytest.approx(1.0)
    assert cumplimiento_preferencias(incumplidas, contexto_pequeno) == pytest.approx(0.0)


def test_horas_minimas_se_topan_en_uno(contexto_pequeno):
    rol = construir_rol([[M, M, M], [T, D, D], [D, D, D]])
    assert cumplimiento_horas_minimas(rol, contexto_pequeno) == pytest.approx((1.0 + 0.5 + 0.0) / 3)


def test_regla_despues_de_noche():
    assert contar_turno_tras_noche(construir_rol([[N, M, D], [N, T, D], [N, N, D], [N, D, M]])) == 2


def test_dias_consecutivos():
    assert contar_exceso_dias_consecutivos(construir_rol([[M] * 8])) == 2
    assert contar_exceso_dias_consecutivos(construir_rol([[M] * 6 + [D] + [M]])) == 0


def test_exceso_de_jornada_y_horas_extra(contexto_pequeno):
    rol = construir_rol([[M, M, M], [M, D, D], [D, D, D]], horas_extra=[[0, 0, 0], [5, 0, 0], [0, 0, 0]])
    assert contar_exceso_jornada(rol, contexto_pequeno) == 1
    assert contar_exceso_horas_extra(rol, contexto_pequeno) == 1


def test_dias_no_disponibles(contexto_pequeno):
    assert contar_dias_no_disponibles(construir_rol([[D, D, D], [D, D, D], [D, D, M]]), contexto_pequeno) == 1


def test_aptitud_es_producto_y_penaliza(contexto_pequeno):
    valido = evaluar(construir_rol([[M, M, D], [T, D, T], [N, N, D]]), contexto_pequeno)
    assert valido.violaciones.total == 0
    esperado = valido.preferencias * valido.cobertura * valido.horas_minimas / (1 + valido.horas_extra_normalizadas)
    assert valido.aptitud == pytest.approx(esperado)

    invalido = evaluar(construir_rol([[M, M, D], [N, M, T], [N, N, D]]), contexto_pequeno)
    assert invalido.violaciones.total > 0
    assert invalido.aptitud < invalido.aptitud_sin_penalizacion
    assert 0.0 <= invalido.aptitud <= 1.0
