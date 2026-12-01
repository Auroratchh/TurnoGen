from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum, IntEnum

from turnogen.config import DIAS_PREDETERMINADOS, LIMITE_HORAS_EXTRA_PREDETERMINADO


class Turno(IntEnum):
    MANANA = 0
    TARDE = 1
    NOCHE = 2
    DESCANSO = 3

    @property
    def letra(self) -> str:
        return "MTND"[self.value]

    @property
    def nombre_visible(self) -> str:
        return ("Mañana", "Tarde", "Noche", "Descanso")[self.value]

    @classmethod
    def desde_letra(cls, letra: str) -> Turno:
        letras = {"M": cls.MANANA, "T": cls.TARDE, "N": cls.NOCHE, "D": cls.DESCANSO}
        clave = letra.strip().upper()[:1]
        if clave not in letras:
            raise ValueError(f"Turno no válido: '{letra}'")
        return letras[clave]


TURNOS_LABORALES: tuple[Turno, ...] = (Turno.MANANA, Turno.TARDE, Turno.NOCHE)


class Categoria(str, Enum):
    GENERAL = "General"
    ESPECIALISTA = "Especialista"


class Escenario(str, Enum):
    NORMAL = "Operación normal"
    FALTA_DE_PERSONAL = "Falta de personal"
    TEMPORADA_ALTA = "Temporada alta"


class EstrategiaEmparejamiento(str, Enum):
    TORNEO = "Torneo"
    RULETA = "Ruleta"


class EstrategiaCruza(str, Enum):
    UNIFORME = "Uniforme"
    BLOQUE_DE_DIAS = "Por bloque de días"
    POR_ENFERMERO = "Por enfermero"


class EstrategiaMutacion(str, Enum):
    GAUSSIANA = "Gaussiana"
    REINICIO_ALEATORIO = "Reinicio aleatorio"


class EstrategiaPoda(str, Enum):
    MEJORES = "Conservar a los mejores"
    ELITISMO_ALEATORIO = "Elitismo con selección aleatoria"


@dataclass(frozen=True)
class Enfermero:
    identificador: str
    categoria: Categoria
    horas_contratadas: float
    dias_no_disponibles: frozenset[int] = field(default_factory=frozenset)
    dias_descanso_solicitados: frozenset[int] = field(default_factory=frozenset)
    turno_preferido: Turno | None = None

    def __post_init__(self) -> None:
        if not self.identificador.strip():
            raise ValueError("El identificador del enfermero no puede estar vacío")
        if self.horas_contratadas <= 0:
            raise ValueError(f"{self.identificador}: las horas contratadas deben ser mayores que 0")
        if self.turno_preferido is Turno.DESCANSO:
            raise ValueError(f"{self.identificador}: el turno preferido debe ser mañana, tarde o noche")

    @property
    def es_especialista(self) -> bool:
        return self.categoria is Categoria.ESPECIALISTA


@dataclass(frozen=True)
class Servicio:
    nombre: str
    minimo_personal: tuple[int, int, int]
    minimo_especialistas: tuple[int, int, int] = (0, 0, 0)

    def __post_init__(self) -> None:
        if not self.nombre.strip():
            raise ValueError("El nombre del servicio no puede estar vacío")
        if len(self.minimo_personal) != len(TURNOS_LABORALES) or len(self.minimo_especialistas) != len(TURNOS_LABORALES):
            raise ValueError(f"{self.nombre}: se requiere un mínimo por cada turno (mañana, tarde y noche)")
        if any(valor < 0 for valor in (*self.minimo_personal, *self.minimo_especialistas)):
            raise ValueError(f"{self.nombre}: los mínimos no pueden ser negativos")
        if any(esp > total for esp, total in zip(self.minimo_especialistas, self.minimo_personal)):
            raise ValueError(f"{self.nombre}: el mínimo de especialistas no puede superar el mínimo de personal")


@dataclass(frozen=True)
class Problema:
    enfermeros: tuple[Enfermero, ...]
    servicios: tuple[Servicio, ...]
    dias: int = DIAS_PREDETERMINADOS
    limite_horas_extra: float = LIMITE_HORAS_EXTRA_PREDETERMINADO

    def __post_init__(self) -> None:
        if self.dias < 1:
            raise ValueError("El periodo debe tener al menos 1 día")
        if not self.enfermeros:
            raise ValueError("Debe haber al menos un enfermero")
        if not self.servicios:
            raise ValueError("Debe haber al menos un servicio")
        if self.limite_horas_extra < 0:
            raise ValueError("El límite de horas extra no puede ser negativo")
        identificadores = [enfermero.identificador for enfermero in self.enfermeros]
        if len(set(identificadores)) != len(identificadores):
            raise ValueError("Hay identificadores de enfermero repetidos")
        nombres = [servicio.nombre for servicio in self.servicios]
        if len(set(nombres)) != len(nombres):
            raise ValueError("Hay nombres de servicio repetidos")
        for enfermero in self.enfermeros:
            dias_fuera = [d for d in enfermero.dias_no_disponibles | enfermero.dias_descanso_solicitados if not 0 <= d < self.dias]
            if dias_fuera:
                raise ValueError(f"{enfermero.identificador}: hay días fuera del periodo de {self.dias} días")

    @property
    def numero_enfermeros(self) -> int:
        return len(self.enfermeros)

    @property
    def numero_servicios(self) -> int:
        return len(self.servicios)

    def con_enfermeros(self, enfermeros: tuple[Enfermero, ...]) -> Problema:
        return replace(self, enfermeros=enfermeros)


@dataclass(frozen=True)
class ParametrosAG:
    tamano_poblacion_inicial: int = 40
    tamano_poblacion_maxima: int = 80
    generaciones: int = 400
    probabilidad_cruza: float = 0.9
    probabilidad_mutacion: float = 0.005
    tamano_torneo: int = 3
    semilla: int | None = 42
    emparejamiento: EstrategiaEmparejamiento = EstrategiaEmparejamiento.TORNEO
    cruza: EstrategiaCruza = EstrategiaCruza.UNIFORME
    mutacion: EstrategiaMutacion = EstrategiaMutacion.GAUSSIANA
    poda: EstrategiaPoda = EstrategiaPoda.MEJORES

    def __post_init__(self) -> None:
        if self.tamano_poblacion_inicial < 2:
            raise ValueError("La población inicial debe tener al menos 2 individuos")
        if self.tamano_poblacion_maxima < self.tamano_poblacion_inicial:
            raise ValueError("La población máxima no puede ser menor que la población inicial")
        if self.generaciones < 1:
            raise ValueError("Debe haber al menos 1 generación")
        if not 0.0 <= self.probabilidad_cruza <= 1.0:
            raise ValueError("La probabilidad de cruza debe estar entre 0 y 1")
        if not 0.0 <= self.probabilidad_mutacion <= 1.0:
            raise ValueError("La probabilidad de mutación debe estar entre 0 y 1")
        if not 2 <= self.tamano_torneo <= self.tamano_poblacion_inicial:
            raise ValueError("El tamaño del torneo debe estar entre 2 y el tamaño de la población inicial")
