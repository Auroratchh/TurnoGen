import pytest

from turnogen.dominio import Categoria, Enfermero, Escenario, ParametrosAG, Problema, Servicio, Turno, aplicar_escenario


def test_turno_desde_letra():
    assert Turno.desde_letra("n") is Turno.NOCHE
    with pytest.raises(ValueError):
        Turno.desde_letra("X")


def test_enfermero_rechaza_horas_no_positivas():
    with pytest.raises(ValueError):
        Enfermero("A", Categoria.GENERAL, 0)


def test_enfermero_rechaza_descanso_como_turno_preferido():
    with pytest.raises(ValueError):
        Enfermero("A", Categoria.GENERAL, 80, turno_preferido=Turno.DESCANSO)


def test_servicio_rechaza_mas_especialistas_que_personal():
    with pytest.raises(ValueError):
        Servicio("Urgencias", minimo_personal=(1, 1, 1), minimo_especialistas=(2, 0, 0))


def test_problema_rechaza_identificadores_repetidos():
    enfermero = Enfermero("A", Categoria.GENERAL, 80)
    with pytest.raises(ValueError):
        Problema(enfermeros=(enfermero, enfermero), servicios=(Servicio("U", (1, 1, 1)),))


def test_problema_rechaza_dias_fuera_del_periodo():
    enfermero = Enfermero("A", Categoria.GENERAL, 80, dias_no_disponibles=frozenset({20}))
    with pytest.raises(ValueError):
        Problema(enfermeros=(enfermero,), servicios=(Servicio("U", (1, 1, 1)),), dias=14)


def test_parametros_validan_rangos():
    with pytest.raises(ValueError):
        ParametrosAG(probabilidad_mutacion=1.5)
    with pytest.raises(ValueError):
        ParametrosAG(tamano_poblacion_inicial=50, tamano_poblacion_maxima=40)
    with pytest.raises(ValueError):
        ParametrosAG(tamano_poblacion_inicial=4, tamano_torneo=5)


def test_escenario_falta_de_personal_retira_enfermeros(problema_pequeno):
    reducido = aplicar_escenario(problema_pequeno, Escenario.FALTA_DE_PERSONAL, enfermeros_retirados=1)
    assert reducido.numero_enfermeros == problema_pequeno.numero_enfermeros - 1
    assert aplicar_escenario(problema_pequeno, Escenario.NORMAL, 1) is problema_pequeno


def test_escenario_no_puede_retirar_a_todos(problema_pequeno):
    with pytest.raises(ValueError):
        aplicar_escenario(problema_pequeno, Escenario.FALTA_DE_PERSONAL, 3)


def test_temporada_alta_aumenta_el_minimo_de_la_manana(problema_pequeno):
    aumentado = aplicar_escenario(problema_pequeno, Escenario.TEMPORADA_ALTA, personal_adicional=2)
    original = problema_pequeno.servicios[0]
    nuevo = aumentado.servicios[0]
    assert nuevo.minimo_personal[Turno.MANANA] == original.minimo_personal[Turno.MANANA] + 2
    assert nuevo.minimo_personal[Turno.TARDE] == original.minimo_personal[Turno.TARDE]
    assert nuevo.minimo_personal[Turno.NOCHE] == original.minimo_personal[Turno.NOCHE]
    assert aumentado.numero_enfermeros == problema_pequeno.numero_enfermeros


def test_temporada_alta_rechaza_personal_negativo(problema_pequeno):
    with pytest.raises(ValueError):
        aplicar_escenario(problema_pequeno, Escenario.TEMPORADA_ALTA, personal_adicional=-1)
