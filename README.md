# TurnoGen

Sistema de generación y optimización de roles de turnos de enfermería mediante algoritmos genéticos.

Proyecto de la asignatura Inteligencia Artificial (aplicación de algoritmos genéticos).

## Descripción

TurnoGen genera el rol de turnos de un equipo de enfermería para un periodo configurable (14 días por defecto). Para cada enfermero y cada día decide:

- **Turno:** mañana, tarde, noche o descanso.
- **Servicio:** por ejemplo, Urgencias u Hospitalización.
- **Horas extra:** de 0 a 4.

Cada rol se evalúa con una función de aptitud que considera el cumplimiento de preferencias, la cobertura de los servicios, la cantidad de horas extra y el cumplimiento de horas de trabajo mínimas, respetando las reglas laborales.

## Instalación

Requiere Python 3.10 o superior.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

## Estructura

```
TurnoGen/
├── turnogen/
│   ├── dominio/       Modelo del problema
│   ├── evaluacion/    Objetivos, restricciones y aptitud
│   ├── ag/            Algoritmo genético
│   ├── datos/         Datos de ejemplo y conversión de entradas
│   └── ui/            Interfaz con Streamlit
└── tests/             Pruebas unitarias
```
