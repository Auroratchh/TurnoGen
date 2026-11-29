from __future__ import annotations

from turnogen.dominio.modelos import Escenario, Problema

ENFERMEROS_RETIRADOS_PREDETERMINADO = 2


def aplicar_escenario(
    problema: Problema,
    escenario: Escenario,
    enfermeros_retirados: int = ENFERMEROS_RETIRADOS_PREDETERMINADO,
) -> Problema:
    if escenario is Escenario.NORMAL:
        return problema
    if enfermeros_retirados < 0:
        raise ValueError("El número de enfermeros retirados no puede ser negativo")
    if enfermeros_retirados >= problema.numero_enfermeros:
        raise ValueError("Debe quedar al menos un enfermero después de aplicar el escenario")
    if enfermeros_retirados == 0:
        return problema
    return problema.con_enfermeros(problema.enfermeros[:-enfermeros_retirados])
