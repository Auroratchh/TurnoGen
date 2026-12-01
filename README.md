# TurnoGen

Sistema de generación y optimización de roles de turnos de enfermería mediante algoritmos genéticos.

## Instalación y ejecución

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
streamlit run app.py
```

La interfaz se abre en el navegador. Para correr las pruebas:

```bash
python -m pytest
```

## Estructura del proyecto

```
turnogen/
├── app.py                      Punto de entrada de la interfaz (streamlit run app.py)
├── requirements.txt            Dependencias
├── pyproject.toml              Configuración del paquete y de pytest
├── .streamlit/config.toml      Tema de la interfaz
├── turnogen/
│   ├── config.py               Constantes del problema (8 h por turno, máx. 4 h extra, etc.)
│   ├── dominio/                Modelo del problema
│   │   ├── modelos.py          Turno, Categoria, Enfermero, Servicio, Problema, ParametrosAG
│   │   ├── rol.py              Rol decodificado (turno, servicio y horas extra por enfermero y día)
│   │   └── escenarios.py       Escenarios: operación normal, falta de personal y temporada alta
│   ├── evaluacion/             Función de aptitud
│   │   ├── contexto.py         Datos precalculados del problema (base de conocimiento)
│   │   ├── cobertura.py        Personal asignado por día, servicio y turno
│   │   ├── objetivos.py        O1, O2, O3 y O4
│   │   ├── restricciones.py    Conteo de incumplimientos de reglas laborales
│   │   └── aptitud.py          Aptitud = producto de los objetivos con penalización
│   ├── ag/                     Algoritmo genético
│   │   ├── codificacion.py     Cromosoma de números reales, decodificación y reparación
│   │   ├── operadores.py       Selección, cruza y mutación (varias estrategias)
│   │   └── algoritmo.py        Ciclo evolutivo, poda, historial y 3 mejores roles
│   ├── referencia.py           Rol rotativo tradicional para comparar
│   ├── datos/                  Entradas
│   │   ├── ejemplo.py          Datos de ejemplo (16 enfermeros, 2 servicios)
│   │   ├── parseo.py           Lectura de días como "3, 7-9"
│   │   └── tablas.py           Conversión entre tablas de la interfaz y el modelo
│   └── ui/                     Interfaz con Streamlit
│       ├── app.py              Pantallas, captura de datos y ejecución
│       ├── presentacion.py     Tablas de resultados (calendario, indicadores, cobertura, horas)
│       └── graficas.py         Gráficas con Plotly
└── tests/                      Pruebas unitarias con pytest
```

## Modelo

### Variables de decisión (por enfermero *e* y día *d*)

| Variable | Significado | Codificación en el cromosoma |
|---|---|---|
| t(e,d) | Turno: mañana, tarde, noche o descanso | Real en [0, 4): [0,1)=M, [1,2)=T, [2,3)=N, [3,4)=D |
| s(e,d) | Servicio asignado | Real en [0, 1) dividido entre el número de servicios |
| h(e,d) | Horas extra | Real en [0, 4], redondeado hacia abajo a medias horas |

El cromosoma es un arreglo de enfermeros × días × 3 genes.

### Variables a optimizar

| | Variable | Cálculo | Objetivo |
|---|---|---|---|
| O1 | Cumplimiento de preferencias | (descansos solicitados respetados + días trabajados en el turno preferido) / total de preferencias evaluadas | Maximizar |
| O2 | Cobertura de los servicios | puestos cubiertos / puestos requeridos, incluyendo el mínimo de especialistas. Las horas extra cubren una fracción del turno siguiente (4 h = medio puesto) | Maximizar |
| O3 | Cantidad de horas extra | suma de h(e,d) | Minimizar |
| O4 | Cumplimiento de horas mínimas | promedio de min(1, horas trabajadas / horas contratadas) | Maximizar |

### Función de aptitud

```
Aptitud = O1 × O2 × O4 × 1 / (1 + O3n) × 1 / (1 + 10 × incumplimientos)
```

- O1, O2 y O4 ya están entre 0 y 1.
- O3n = horas extra / horas requeridas por el hospital en el periodo (puestos requeridos × 8 h). Así el costo de una hora extra es comparable con el beneficio de la cobertura que aporta.
- El término "1 +" evita la división entre cero.
- La aptitud queda entre 0 y 1; mayor es mejor.

### Reglas laborales

| Regla | Cómo se garantiza |
|---|---|
| Después de una noche solo se descansa o se sigue en la noche | Reparación + penalización |
| Máximo 6 días consecutivos trabajados | Reparación + penalización |
| No trabajar en días no disponibles | Reparación + penalización |
| Horas ordinarias ≤ horas contratadas | Reparación + penalización |
| Horas extra por enfermero ≤ límite del periodo | Reparación + penalización |
| Horas extra entre 0 y 4 por día | Acotamiento de genes |
| Un enfermero no está en dos servicios en el mismo turno | Por diseño (un solo gen de servicio por día) |

Después de cruzar y mutar, cada hijo se repara para cumplir las reglas. La penalización solo afecta a soluciones que no pasaron por la reparación, como el rol rotativo de referencia.

### Algoritmo genético

1. **Inicialización:** se crea la población inicial con roles aleatorios y reparados.
2. **Generación de parejas:** cada padre se elige por torneo.
3. **Cruza uniforme:** cada asignación enfermero-día del hijo se toma completa de uno de los dos padres.
4. **Mutación gaussiana** sobre los genes reales.
5. **Reparación** de cada hijo para que cumpla las reglas laborales.
6. Los hijos se agregan a la población.
7. **Poda:** se eliminan los roles repetidos y se conservan los mejores hasta llegar a la población máxima.
8. Se repite durante las generaciones indicadas y se devuelven los 3 mejores roles distintos.

Parámetros predeterminados: población inicial 40, población máxima 80, 400 generaciones, cruza 0.9, mutación 0.005, torneo de 3, semilla 42.

#### Estrategias seleccionables

| Etapa | Estrategias | Predeterminada |
|---|---|---|
| Generación de parejas | Torneo: gana el más apto de un grupo al azar · Ruleta: probabilidad proporcional a la aptitud | Torneo |
| Cruza | Uniforme: cada asignación enfermero-día de uno de los padres · Por bloque de días: los días antes de un punto de corte de un padre y el resto del otro · Por enfermero: el rol completo de cada enfermero de uno de los padres | Uniforme |
| Mutación | Gaussiana: suma ruido normal al gen · Reinicio aleatorio: reemplaza el gen por un valor nuevo dentro de su rango | Gaussiana |
| Poda | Conservar a los mejores · Elitismo con selección aleatoria: conserva el 10 % mejor y elige al azar el resto | Conservar a los mejores |

### Entradas

- Días del periodo (14 por defecto, modificable).
- Enfermeros: identificador, categoría, horas contratadas, días no disponibles, descansos solicitados y turno preferido.
- Servicios: personal mínimo y especialistas mínimos por turno.
- Límite de horas extra por enfermero.
- Escenario: operación normal, falta de personal (se retiran enfermeros) o temporada alta (aumenta el personal mínimo del turno de mañana).
- Parámetros del algoritmo genético.

### Salidas

- Gráfica de evolución de la aptitud (mejor, promedio y peor, antes de la poda).
- Gráfica de evolución de cada variable a optimizar (O1 a O4) del mejor individuo por generación.
- Tabla de evolución por generación.
- Calendario de los 3 mejores roles y del rol rotativo.
- Gráfica de cobertura: requerido contra asignado por servicio y turno.
- Gráfica de horas ordinarias, horas extra y horas contratadas por enfermero.
- Indicadores de calidad, incumplimientos y comparación contra el rol rotativo.
