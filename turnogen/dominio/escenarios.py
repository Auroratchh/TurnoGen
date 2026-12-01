from __future__ import annotations

from dataclasses import replace

from turnogen.dominio.modelos import Escenario, Problema, Servicio, Turno

ENFERMEROS_RETIRADOS_PREDETERMINADO = 2
PERSONAL_ADICIONAL_PREDETERMINADO = 1
TURNOS_DE_MAYOR_DEMANDA: tuple[Turno, ...] = (Turno.MANANA,)


def aplicar_escenario(
    problema: Problema,
    escenario: Escenario,
    enfermeros_retirados: int = ENFERMEROS_RETIRADOS_PREDETERMINADO,
    personal_adicional: int = PERSONAL_ADICIONAL_PREDETERMINADO,
) -> Problema:
    if escenario is Escenario.FALTA_DE_PERSONAL:
        return _retirar_enfermeros(problema, enfermeros_retirados)
    if escenario is Escenario.TEMPORADA_ALTA:
        return _aumentar_demanda(problema, personal_adicional)
    return problema


def _retirar_enfermeros(problema: Problema, enfermeros_retirados: int) -> Problema:
    if enfermeros_retirados < 0:
        raise ValueError("El número de enfermeros retirados no puede ser negativo")
    if enfermeros_retirados >= problema.numero_enfermeros:
        raise ValueError("Debe quedar al menos un enfermero después de aplicar el escenario")
    if enfermeros_retirados == 0:
        return problema
    return problema.con_enfermeros(problema.enfermeros[:-enfermeros_retirados])


def _aumentar_demanda(problema: Problema, personal_adicional: int) -> Problema:
    if personal_adicional < 0:
        raise ValueError("El personal adicional no puede ser negativo")
    if personal_adicional == 0:
        return problema
    servicios = tuple(_servicio_con_demanda_aumentada(servicio, personal_adicional) for servicio in problema.servicios)
    return replace(problema, servicios=servicios)


def _servicio_con_demanda_aumentada(servicio: Servicio, personal_adicional: int) -> Servicio:
    minimos = list(servicio.minimo_personal)
    for turno in TURNOS_DE_MAYOR_DEMANDA:
        minimos[turno] += personal_adicional
    return replace(servicio, minimo_personal=tuple(minimos))
