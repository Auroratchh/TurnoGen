from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from turnogen.ag import AlgoritmoGenetico, RegistroGeneracion, ResultadoAG, Solucion
from turnogen.config import DIAS_PREDETERMINADOS, LIMITE_HORAS_EXTRA_PREDETERMINADO
from turnogen.datos import (
    SERVICIOS_EJEMPLO,
    enfermeros_a_tabla,
    generar_enfermeros_ejemplo,
    opciones_dias,
    opciones_horas_contratadas,
    servicios_a_tabla,
    tabla_a_enfermeros,
    tabla_a_servicios,
)
from turnogen.datos.tablas import (
    COLUMNA_CATEGORIA,
    COLUMNA_DESCANSOS,
    COLUMNA_HORAS,
    COLUMNA_ID,
    COLUMNA_NO_DISPONIBLES,
    COLUMNA_SERVICIO,
    COLUMNA_TURNO_PREFERIDO,
    COLUMNAS_ESPECIALISTAS,
    COLUMNAS_MINIMO,
    OPCIONES_CATEGORIA,
    OPCIONES_TURNO_PREFERIDO,
)
from turnogen.dominio import Escenario, ParametrosAG, Problema, aplicar_escenario
from turnogen.referencia import evaluar_rol_rotativo
from turnogen.ui import graficas, presentacion

CLAVE_ENFERMEROS = "tabla_enfermeros"
CLAVE_SERVICIOS = "tabla_servicios"
CLAVE_VERSION_TABLAS = "version_tablas"
CLAVE_RESULTADO = "resultado"
NOMBRE_ROTATIVO = "Rol rotativo"
FRECUENCIA_ACTUALIZACION = 10


@dataclass(frozen=True)
class Configuracion:
    dias: int
    limite_horas_extra: float
    escenario: Escenario
    enfermeros_retirados: int
    personal_adicional: int
    ejecutar: bool


@dataclass(frozen=True)
class ResultadoSesion:
    problema: Problema
    escenario: Escenario
    resultado: ResultadoAG
    rotativo: Solucion

    @property
    def roles_comparados(self) -> list[tuple[str, Solucion]]:
        nombrados = [(f"Rol {indice}", solucion) for indice, solucion in enumerate(self.resultado.mejores, start=1)]
        return [*nombrados, (NOMBRE_ROTATIVO, self.rotativo)]


def main() -> None:
    st.set_page_config(page_title="TurnoGen", layout="wide")
    st.title("TurnoGen")
    st.caption("Generación y optimización de roles de turnos de enfermería mediante algoritmos genéticos")
    _inicializar_estado()

    configuracion = _barra_lateral()
    pestana_datos, pestana_configuracion, pestana_resultados = st.tabs(
        ["Datos de entrada", "Configuración del algoritmo", "Resultados"]
    )

    with pestana_datos:
        problema = _capturar_datos(configuracion)

    with pestana_configuracion:
        parametros = _configurar_algoritmo()

    if configuracion.ejecutar:
        if problema is None:
            st.sidebar.error("Corrige los datos de entrada antes de ejecutar.")
        elif parametros is None:
            st.sidebar.error("Corrige la configuración del algoritmo antes de ejecutar.")
        else:
            _ejecutar(problema, configuracion, parametros)

    with pestana_resultados:
        _mostrar_resultados()


def _inicializar_estado() -> None:
    if CLAVE_ENFERMEROS not in st.session_state:
        _cargar_ejemplo(DIAS_PREDETERMINADOS)


def _cargar_ejemplo(dias: int) -> None:
    st.session_state[CLAVE_ENFERMEROS] = enfermeros_a_tabla(generar_enfermeros_ejemplo(dias=dias))
    st.session_state[CLAVE_SERVICIOS] = servicios_a_tabla(SERVICIOS_EJEMPLO)
    st.session_state[CLAVE_VERSION_TABLAS] = st.session_state.get(CLAVE_VERSION_TABLAS, 0) + 1


def _barra_lateral() -> Configuracion:
    with st.sidebar:
        st.header("Escenario")
        dias = int(st.number_input("Días del periodo", min_value=1, max_value=31, value=DIAS_PREDETERMINADOS, step=1))
        limite = float(
            st.number_input(
                "Límite de horas extra por enfermero",
                min_value=0.0,
                max_value=80.0,
                value=LIMITE_HORAS_EXTRA_PREDETERMINADO,
                step=1.0,
            )
        )
        escenario = Escenario(st.selectbox("Escenario", [escenario.value for escenario in Escenario]))
        retirados = 0
        adicional = 0
        if escenario is Escenario.FALTA_DE_PERSONAL:
            retirados = int(st.number_input("Enfermeros que faltan", min_value=1, max_value=10, value=2, step=1))
        if escenario is Escenario.TEMPORADA_ALTA:
            adicional = int(
                st.number_input(
                    "Enfermeros adicionales en el turno de mañana",
                    min_value=1,
                    max_value=10,
                    value=1,
                    step=1,
                    help="Se suman al personal mínimo de cada servicio en el turno de mañana, el de mayor demanda.",
                )
            )

        ejecutar = st.button("Generar roles", type="primary", width="stretch")

    return Configuracion(
        dias=dias,
        limite_horas_extra=limite,
        escenario=escenario,
        enfermeros_retirados=retirados,
        personal_adicional=adicional,
        ejecutar=ejecutar,
    )


def _configurar_algoritmo() -> ParametrosAG | None:
    st.subheader("Parámetros del algoritmo genético")
    st.caption("Estos valores controlan cómo busca el algoritmo. Los valores predeterminados funcionan bien para la mayoría de los casos.")
    predeterminados = ParametrosAG()
    poblacion, operadores = st.columns(2)

    with poblacion:
        st.markdown("**Población y generaciones**")
        tamano_inicial = int(
            st.number_input(
                "Población inicial",
                2,
                500,
                predeterminados.tamano_poblacion_inicial,
                10,
                help="Número de roles aleatorios con los que inicia el algoritmo.",
            )
        )
        tamano_maximo = int(
            st.number_input(
                "Población máxima",
                2,
                1000,
                predeterminados.tamano_poblacion_maxima,
                10,
                help="Después de cruzar y mutar, la población se poda hasta este tamaño conservando a los mejores.",
            )
        )
        generaciones = int(
            st.number_input(
                "Generaciones",
                1,
                3000,
                predeterminados.generaciones,
                50,
                help="Número de veces que se repite el ciclo de selección, cruza, mutación y poda.",
            )
        )

    with operadores:
        st.markdown("**Operadores genéticos**")
        probabilidad_cruza = float(
            st.slider(
                "Probabilidad de cruza",
                0.0,
                1.0,
                predeterminados.probabilidad_cruza,
                0.05,
                help="Probabilidad de que dos padres se mezclen para crear hijos.",
            )
        )
        probabilidad_mutacion = float(
            st.slider(
                "Probabilidad de mutación",
                0.0,
                0.2,
                predeterminados.probabilidad_mutacion,
                0.005,
                format="%.3f",
                help="Probabilidad de que cada gen cambie al azar.",
            )
        )
        tamano_torneo = int(
            st.number_input(
                "Tamaño del torneo",
                2,
                10,
                predeterminados.tamano_torneo,
                1,
                help="Cuántos roles compiten para ser elegidos como padre.",
            )
        )
        semilla = int(
            st.number_input(
                "Semilla",
                0,
                100000,
                predeterminados.semilla or 0,
                1,
                help="Con la misma semilla y los mismos datos, el resultado siempre es el mismo.",
            )
        )

    st.markdown("**Estrategias utilizadas**")
    st.dataframe(
        pd.DataFrame(
            [
                {"Etapa": "Inicialización", "Estrategia": "Roles aleatorios reparados para cumplir las reglas laborales"},
                {"Etapa": "Generación de parejas", "Estrategia": "Selección por torneo"},
                {"Etapa": "Cruza", "Estrategia": "Cruza uniforme por asignación enfermero-día"},
                {"Etapa": "Mutación", "Estrategia": "Mutación gaussiana de los genes reales"},
                {"Etapa": "Poda", "Estrategia": "Eliminar repetidos y conservar a los mejores hasta la población máxima"},
            ]
        ),
        width="stretch",
        hide_index=True,
    )

    try:
        return ParametrosAG(
            tamano_poblacion_inicial=tamano_inicial,
            tamano_poblacion_maxima=tamano_maximo,
            generaciones=generaciones,
            probabilidad_cruza=probabilidad_cruza,
            probabilidad_mutacion=probabilidad_mutacion,
            tamano_torneo=tamano_torneo,
            semilla=semilla,
        )
    except ValueError as error:
        st.error(str(error))
        return None


def _capturar_datos(configuracion: Configuracion) -> Problema | None:
    st.subheader("Enfermeros")
    st.caption(
        "Haz doble clic en una celda para elegir su valor. En los días puedes seleccionar varios. "
        "El turno preferido se usa como preferencia de turno a laborar. "
        "Si cambias los días del periodo, presiona «Cargar datos de ejemplo» o ajusta las horas y los días de cada enfermero."
    )
    if st.button("Cargar datos de ejemplo"):
        _cargar_ejemplo(configuracion.dias)

    version = st.session_state[CLAVE_VERSION_TABLAS]
    tabla_enfermeros = st.data_editor(
        st.session_state[CLAVE_ENFERMEROS],
        key=f"editor_enfermeros_{version}",
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            COLUMNA_ID: st.column_config.TextColumn(required=True),
            COLUMNA_CATEGORIA: st.column_config.SelectboxColumn(options=OPCIONES_CATEGORIA, required=True),
            COLUMNA_HORAS: st.column_config.SelectboxColumn(
                options=opciones_horas_contratadas(configuracion.dias),
                required=True,
                help="Horas que debe trabajar en todo el periodo. Cada turno dura 8 horas.",
            ),
            COLUMNA_NO_DISPONIBLES: st.column_config.MultiselectColumn(
                options=opciones_dias(configuracion.dias),
                help="Días de vacaciones o incapacidad. No se le asignará turno.",
            ),
            COLUMNA_DESCANSOS: st.column_config.MultiselectColumn(
                options=opciones_dias(configuracion.dias),
                help="Días en que el enfermero prefiere descansar.",
            ),
            COLUMNA_TURNO_PREFERIDO: st.column_config.SelectboxColumn(options=OPCIONES_TURNO_PREFERIDO, required=True),
        },
    )

    st.subheader("Servicios y personal mínimo por turno")
    configuracion_minimos = {
        columna: st.column_config.NumberColumn(min_value=0, step=1, required=True)
        for columna in (*COLUMNAS_MINIMO, *COLUMNAS_ESPECIALISTAS)
    }
    tabla_servicios = st.data_editor(
        st.session_state[CLAVE_SERVICIOS],
        key=f"editor_servicios_{version}",
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={COLUMNA_SERVICIO: st.column_config.TextColumn(required=True), **configuracion_minimos},
    )

    return _construir_problema(tabla_enfermeros, tabla_servicios, configuracion)


def _construir_problema(
    tabla_enfermeros: pd.DataFrame,
    tabla_servicios: pd.DataFrame,
    configuracion: Configuracion,
) -> Problema | None:
    enfermeros = tabla_a_enfermeros(tabla_enfermeros, configuracion.dias)
    servicios = tabla_a_servicios(tabla_servicios)
    errores = [*enfermeros.errores, *servicios.errores]
    if not errores:
        try:
            problema = Problema(
                enfermeros=enfermeros.elementos,
                servicios=servicios.elementos,
                dias=configuracion.dias,
                limite_horas_extra=configuracion.limite_horas_extra,
            )
            problema = aplicar_escenario(
                problema,
                configuracion.escenario,
                enfermeros_retirados=configuracion.enfermeros_retirados,
                personal_adicional=configuracion.personal_adicional,
            )
        except ValueError as error:
            errores.append(str(error))
    if errores:
        for error in errores:
            st.error(error)
        return None
    st.success(
        f"{problema.numero_enfermeros} enfermeros y {problema.numero_servicios} servicios listos "
        f"para un periodo de {problema.dias} días ({configuracion.escenario.value.lower()})."
    )
    return problema


def _ejecutar(problema: Problema, configuracion: Configuracion, parametros: ParametrosAG) -> None:
    barra = st.sidebar.progress(0.0, text="Evolucionando...")
    total = parametros.generaciones

    def al_avanzar(registro: RegistroGeneracion) -> None:
        if registro.generacion % FRECUENCIA_ACTUALIZACION == 0 or registro.generacion == total:
            barra.progress(
                registro.generacion / total,
                text=f"Generación {registro.generacion} de {total} · mejor aptitud {registro.mejor:.4f}",
            )

    resultado = AlgoritmoGenetico(problema, parametros).ejecutar(al_avanzar)
    barra.empty()
    st.session_state[CLAVE_RESULTADO] = ResultadoSesion(
        problema=problema,
        escenario=configuracion.escenario,
        resultado=resultado,
        rotativo=evaluar_rol_rotativo(problema),
    )
    st.sidebar.success("Roles generados. Revisa la pestaña de resultados.")


def _mostrar_resultados() -> None:
    sesion: ResultadoSesion | None = st.session_state.get(CLAVE_RESULTADO)
    if sesion is None:
        st.info("Captura los datos y presiona **Generar roles** en la barra lateral.")
        return

    st.caption(f"Escenario: {sesion.escenario.value} · {sesion.problema.numero_enfermeros} enfermeros · {sesion.problema.dias} días")
    _mostrar_metricas(sesion)

    evolucion, roles, cobertura, horas, comparacion = st.tabs(
        ["Evolución", "Mejores roles", "Cobertura", "Horas por enfermero", "Comparación"]
    )
    with evolucion:
        _mostrar_evolucion(sesion)
    with roles:
        _mostrar_roles(sesion)
    with cobertura:
        _mostrar_cobertura(sesion)
    with horas:
        _mostrar_horas(sesion)
    with comparacion:
        _mostrar_comparacion(sesion)


def _mostrar_metricas(sesion: ResultadoSesion) -> None:
    mejor = sesion.resultado.mejores[0].evaluacion
    rotativo = sesion.rotativo.evaluacion
    columnas = st.columns(5)
    columnas[0].metric("Aptitud", f"{mejor.aptitud:.4f}", _diferencia(mejor.aptitud - rotativo.aptitud, "{:+.4f}"))
    columnas[1].metric(
        "Preferencias",
        f"{mejor.preferencias * 100:.1f} %",
        _diferencia((mejor.preferencias - rotativo.preferencias) * 100, "{:+.1f} pts"),
    )
    columnas[2].metric(
        "Cobertura",
        f"{mejor.cobertura * 100:.1f} %",
        _diferencia((mejor.cobertura - rotativo.cobertura) * 100, "{:+.1f} pts"),
    )
    columnas[3].metric(
        "Horas extra",
        f"{mejor.horas_extra:g}",
        _diferencia(mejor.horas_extra - rotativo.horas_extra, "{:+g}"),
        delta_color="inverse",
    )
    columnas[4].metric(
        "Horas mínimas",
        f"{mejor.horas_minimas * 100:.1f} %",
        _diferencia((mejor.horas_minimas - rotativo.horas_minimas) * 100, "{:+.1f} pts"),
    )
    st.caption("Las diferencias se calculan contra el rol rotativo tradicional.")


def _diferencia(valor: float, formato: str) -> str | None:
    if abs(valor) < 1e-9:
        return None
    return f"{formato.format(valor)} vs rotativo"


def _mostrar_evolucion(sesion: ResultadoSesion) -> None:
    historial = list(sesion.resultado.historial)
    st.markdown("**Evolución de la aptitud** (mejor, promedio y peor de la población antes de la poda)")
    st.plotly_chart(graficas.evolucion_aptitud(historial), width="stretch")
    st.markdown("**Evolución de las variables a optimizar** (mejor individuo de cada generación)")
    st.plotly_chart(graficas.evolucion_variables(historial), width="stretch")
    st.markdown("**Tabla de evolución por generación**")
    st.dataframe(
        pd.DataFrame(
            {
                "Generación": [registro.generacion for registro in historial],
                "Aptitud del mejor": [round(registro.mejor, 4) for registro in historial],
                "Aptitud promedio": [round(registro.promedio, 4) for registro in historial],
                "Aptitud del peor": [round(registro.peor, 4) for registro in historial],
                "Individuos antes de la poda": [registro.tamano_antes_de_poda for registro in historial],
                "O1 Preferencias (%)": [round(registro.preferencias * 100, 1) for registro in historial],
                "O2 Cobertura (%)": [round(registro.cobertura * 100, 1) for registro in historial],
                "O3 Horas extra": [registro.horas_extra for registro in historial],
                "O4 Horas mínimas (%)": [round(registro.horas_minimas * 100, 1) for registro in historial],
            }
        ),
        width="stretch",
        hide_index=True,
        height=300,
    )


def _seleccionar_rol(sesion: ResultadoSesion, clave: str, incluir_rotativo: bool = False) -> Solucion:
    opciones = sesion.roles_comparados if incluir_rotativo else sesion.roles_comparados[:-1]
    nombres = [nombre for nombre, _ in opciones]
    elegido = st.radio("Rol", nombres, horizontal=True, key=clave)
    return dict(opciones)[elegido]


def _mostrar_roles(sesion: ResultadoSesion) -> None:
    solucion = _seleccionar_rol(sesion, "rol_calendario", incluir_rotativo=True)
    calendario = presentacion.calendario(solucion, sesion.problema)
    columnas_dias = presentacion.encabezados_dias(sesion.problema.dias)
    st.dataframe(
        calendario.style.map(presentacion.color_celda, subset=columnas_dias),
        width="stretch",
        hide_index=True,
        height=min(38 * (len(calendario) + 1), 640),
    )
    abreviaturas = presentacion.abreviaturas_servicios(sesion.problema)
    servicios = ", ".join(f"{abreviatura} = {servicio.nombre}" for abreviatura, servicio in zip(abreviaturas, sesion.problema.servicios))
    st.caption(f"M = mañana, T = tarde, N = noche, D = descanso. {servicios}. «+n» indica horas extra.")


def _mostrar_cobertura(sesion: ResultadoSesion) -> None:
    solucion = _seleccionar_rol(sesion, "rol_cobertura", incluir_rotativo=True)
    tabla = presentacion.cobertura_por_servicio_y_turno(solucion, sesion.problema)
    st.plotly_chart(graficas.cobertura(tabla), width="stretch")
    st.dataframe(tabla, width="stretch", hide_index=True)


def _mostrar_horas(sesion: ResultadoSesion) -> None:
    solucion = _seleccionar_rol(sesion, "rol_horas", incluir_rotativo=True)
    st.plotly_chart(graficas.horas_por_enfermero(presentacion.horas_por_enfermero(solucion, sesion.problema)), width="stretch")


def _mostrar_comparacion(sesion: ResultadoSesion) -> None:
    roles = sesion.roles_comparados
    tabla = presentacion.indicadores(roles)
    st.markdown("**Indicadores de calidad**")
    st.dataframe(tabla, width="stretch", hide_index=True)
    st.markdown("**Incumplimientos de reglas laborales**")
    st.dataframe(presentacion.detalle_incumplimientos(roles), width="stretch", hide_index=True)

    columnas_graficas = [
        "Preferencias satisfechas (%)",
        "Cobertura de servicios (%)",
        "Horas extra",
        "Cumplimiento de horas mínimas (%)",
        "Aptitud",
    ]
    figuras = graficas.comparacion(tabla, columnas_graficas)
    columnas = st.columns(2)
    for indice, figura in enumerate(figuras):
        columnas[indice % 2].plotly_chart(figura, width="stretch")
