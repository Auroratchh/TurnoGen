from __future__ import annotations

SEPARADOR_DIAS = ","
SEPARADOR_RANGO = "-"


def parsear_dias(texto: str | None, dias_periodo: int) -> frozenset[int]:
    if texto is None or not str(texto).strip():
        return frozenset()
    dias: set[int] = set()
    for fragmento in str(texto).split(SEPARADOR_DIAS):
        fragmento = fragmento.strip()
        if not fragmento:
            continue
        if SEPARADOR_RANGO in fragmento:
            inicio_texto, fin_texto = (parte.strip() for parte in fragmento.split(SEPARADOR_RANGO, 1))
            inicio, fin = _a_entero(inicio_texto), _a_entero(fin_texto)
            if inicio > fin:
                raise ValueError(f"Rango de días inválido: '{fragmento}'")
            dias.update(range(inicio, fin + 1))
        else:
            dias.add(_a_entero(fragmento))
    fuera = sorted(dia for dia in dias if not 1 <= dia <= dias_periodo)
    if fuera:
        raise ValueError(f"Días fuera del periodo (1 a {dias_periodo}): {fuera}")
    return frozenset(dia - 1 for dia in dias)


def dias_desde_seleccion(seleccion: object, dias_periodo: int) -> frozenset[int]:
    if seleccion is None:
        return frozenset()
    if isinstance(seleccion, str):
        return parsear_dias(seleccion, dias_periodo)
    try:
        valores = list(seleccion)
    except TypeError:
        return parsear_dias(str(seleccion), dias_periodo)
    numeros = {_a_entero(str(valor).strip()) for valor in valores if str(valor).strip()}
    fuera = sorted(dia for dia in numeros if not 1 <= dia <= dias_periodo)
    if fuera:
        raise ValueError(f"Días fuera del periodo (1 a {dias_periodo}): {fuera}")
    return frozenset(dia - 1 for dia in numeros)


def dias_a_seleccion(dias: frozenset[int]) -> list[str]:
    return [str(dia + 1) for dia in sorted(dias)]


def opciones_dias(dias_periodo: int) -> list[str]:
    return [str(dia) for dia in range(1, dias_periodo + 1)]


def formatear_dias(dias: frozenset[int]) -> str:
    if not dias:
        return ""
    ordenados = sorted(dia + 1 for dia in dias)
    rangos: list[str] = []
    inicio = anterior = ordenados[0]
    for dia in ordenados[1:]:
        if dia == anterior + 1:
            anterior = dia
            continue
        rangos.append(_rango_a_texto(inicio, anterior))
        inicio = anterior = dia
    rangos.append(_rango_a_texto(inicio, anterior))
    return ", ".join(rangos)


def _rango_a_texto(inicio: int, fin: int) -> str:
    return str(inicio) if inicio == fin else f"{inicio}{SEPARADOR_RANGO}{fin}"


def _a_entero(texto: str) -> int:
    try:
        return int(texto)
    except ValueError as error:
        raise ValueError(f"'{texto}' no es un número de día válido") from error
