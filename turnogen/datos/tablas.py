from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from turnogen.config import HORAS_POR_TURNO
from turnogen.datos.parseo import dias_a_seleccion, dias_desde_seleccion
from turnogen.dominio import TURNOS_LABORALES, Categoria, Enfermero, Servicio, Turno

COLUMNA_ID = "Identificador"
COLUMNA_CATEGORIA = "Categoría"
COLUMNA_HORAS = "Horas contratadas"
COLUMNA_NO_DISPONIBLES = "Días no disponibles"
COLUMNA_DESCANSOS = "Descansos solicitados"
COLUMNA_TURNO_PREFERIDO = "Turno preferido"
SIN_PREFERENCIA = "Sin preferencia"

COLUMNA_SERVICIO = "Servicio"
COLUMNAS_MINIMO = tuple(f"Mín. {turno.nombre_visible.lower()}" for turno in TURNOS_LABORALES)
COLUMNAS_ESPECIALISTAS = tuple(f"Esp. {turno.nombre_visible.lower()}" for turno in TURNOS_LABORALES)

OPCIONES_TURNO_PREFERIDO = (SIN_PREFERENCIA, *(turno.nombre_visible for turno in TURNOS_LABORALES))
OPCIONES_CATEGORIA = tuple(categoria.value for categoria in Categoria)


@dataclass(frozen=True)
class ResultadoConversion:
    elementos: tuple
    errores: tuple[str, ...]

    @property
    def es_valido(self) -> bool:
        return not self.errores


def opciones_horas_contratadas(dias: int) -> list[int]:
    return [int(HORAS_POR_TURNO) * turnos for turnos in range(1, dias + 1)]


def enfermeros_a_tabla(enfermeros: tuple[Enfermero, ...]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                COLUMNA_ID: enfermero.identificador,
                COLUMNA_CATEGORIA: enfermero.categoria.value,
                COLUMNA_HORAS: int(enfermero.horas_contratadas),
                COLUMNA_NO_DISPONIBLES: dias_a_seleccion(enfermero.dias_no_disponibles),
                COLUMNA_DESCANSOS: dias_a_seleccion(enfermero.dias_descanso_solicitados),
                COLUMNA_TURNO_PREFERIDO: SIN_PREFERENCIA if enfermero.turno_preferido is None else enfermero.turno_preferido.nombre_visible,
            }
            for enfermero in enfermeros
        ]
    )


def tabla_a_enfermeros(tabla: pd.DataFrame, dias: int) -> ResultadoConversion:
    enfermeros: list[Enfermero] = []
    errores: list[str] = []
    for numero, fila in enumerate(tabla.to_dict("records"), start=1):
        identificador = _texto(fila.get(COLUMNA_ID))
        if not identificador:
            continue
        try:
            enfermeros.append(
                Enfermero(
                    identificador=identificador,
                    categoria=Categoria(_texto(fila.get(COLUMNA_CATEGORIA)) or Categoria.GENERAL.value),
                    horas_contratadas=float(fila.get(COLUMNA_HORAS) or 0),
                    dias_no_disponibles=dias_desde_seleccion(fila.get(COLUMNA_NO_DISPONIBLES), dias),
                    dias_descanso_solicitados=dias_desde_seleccion(fila.get(COLUMNA_DESCANSOS), dias),
                    turno_preferido=_turno_preferido(fila.get(COLUMNA_TURNO_PREFERIDO)),
                )
            )
        except (TypeError, ValueError) as error:
            errores.append(f"Enfermero en la fila {numero} ({identificador}): {error}")
    if not enfermeros and not errores:
        errores.append("Captura al menos un enfermero")
    return ResultadoConversion(elementos=tuple(enfermeros), errores=tuple(errores))


def servicios_a_tabla(servicios: tuple[Servicio, ...]) -> pd.DataFrame:
    filas = []
    for servicio in servicios:
        fila = {COLUMNA_SERVICIO: servicio.nombre}
        fila.update(dict(zip(COLUMNAS_MINIMO, servicio.minimo_personal)))
        fila.update(dict(zip(COLUMNAS_ESPECIALISTAS, servicio.minimo_especialistas)))
        filas.append(fila)
    return pd.DataFrame(filas)


def tabla_a_servicios(tabla: pd.DataFrame) -> ResultadoConversion:
    servicios: list[Servicio] = []
    errores: list[str] = []
    for numero, fila in enumerate(tabla.to_dict("records"), start=1):
        nombre = _texto(fila.get(COLUMNA_SERVICIO))
        if not nombre:
            continue
        try:
            servicios.append(
                Servicio(
                    nombre=nombre,
                    minimo_personal=tuple(_entero(fila.get(columna)) for columna in COLUMNAS_MINIMO),
                    minimo_especialistas=tuple(_entero(fila.get(columna)) for columna in COLUMNAS_ESPECIALISTAS),
                )
            )
        except (TypeError, ValueError) as error:
            errores.append(f"Servicio en la fila {numero} ({nombre}): {error}")
    if not servicios and not errores:
        errores.append("Captura al menos un servicio")
    return ResultadoConversion(elementos=tuple(servicios), errores=tuple(errores))


def _turno_preferido(valor: object) -> Turno | None:
    texto = _texto(valor)
    if not texto or texto == SIN_PREFERENCIA:
        return None
    for turno in TURNOS_LABORALES:
        if turno.nombre_visible == texto:
            return turno
    return Turno.desde_letra(texto)


def _texto(valor: object) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    return str(valor).strip()


def _entero(valor: object) -> int:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return 0
    return int(valor)
