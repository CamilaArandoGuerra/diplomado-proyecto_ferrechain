"""Núcleo: movimiento de inventario y bloque con prueba de trabajo (PoW)."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from .merkle import raiz_merkle

TIPOS_VALIDOS = ("ENTRADA", "SALIDA")


def ahora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def canonico(obj) -> str:
    """JSON determinista: mismas claves, mismo orden, mismo hash."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


@dataclass
class Movimiento:
    """Una entrada o salida de mercadería de la ferretería."""

    codigo_producto: str      # p. ej. "CEM-IP30" (cemento IP-30, bolsa 50 kg)
    producto: str
    tipo: str                 # ENTRADA | SALIDA
    cantidad: int
    unidad: str               # bolsa, pieza, metro, kg...
    responsable: str          # código interno (no el nombre: protección de datos)
    documento: str            # n.º de factura, nota de remisión o de venta
    fecha: str = field(default_factory=ahora_iso)
    clave_publica: str = ""
    firma: str = ""

    def contenido(self) -> str:
        """Lo que se firma: todo menos la propia firma."""
        datos = asdict(self)
        datos.pop("firma")
        return canonico(datos)

    def hash(self) -> str:
        return hashlib.sha256(canonico(asdict(self)).encode()).hexdigest()

    def firmar(self, billetera) -> "Movimiento":
        self.clave_publica = billetera.clave_publica
        self.firma = billetera.firmar(self.contenido())
        return self

    @classmethod
    def desde_dict(cls, d: dict) -> "Movimiento":
        return cls(**d)


@dataclass
class Bloque:
    indice: int
    movimientos: list[Movimiento]
    hash_anterior: str
    dificultad: int = 3
    marca_tiempo: str = field(default_factory=ahora_iso)
    nonce: int = 0
    raiz_merkle: str = ""
    hash: str = ""

    def __post_init__(self):
        if not self.raiz_merkle:
            self.raiz_merkle = self.calcular_merkle()

    def calcular_merkle(self) -> str:
        return raiz_merkle([m.hash() for m in self.movimientos])

    def cabecera(self) -> dict:
        return {
            "indice": self.indice,
            "marca_tiempo": self.marca_tiempo,
            "hash_anterior": self.hash_anterior,
            "raiz_merkle": self.raiz_merkle,
            "dificultad": self.dificultad,
            "nonce": self.nonce,
        }

    def calcular_hash(self) -> str:
        return hashlib.sha256(canonico(self.cabecera()).encode()).hexdigest()

    def minar(self) -> float:
        """Busca un nonce cuyo hash empiece con `dificultad` ceros. Devuelve segundos."""
        objetivo = "0" * self.dificultad
        self.raiz_merkle = self.calcular_merkle()
        self.nonce = 0
        inicio = time.perf_counter()
        self.hash = self.calcular_hash()
        while not self.hash.startswith(objetivo):
            self.nonce += 1
            self.hash = self.calcular_hash()
        return time.perf_counter() - inicio

    def a_dict(self) -> dict:
        d = asdict(self)
        return d

    @classmethod
    def desde_dict(cls, d: dict) -> "Bloque":
        d = dict(d)
        d["movimientos"] = [Movimiento.desde_dict(m) for m in d["movimientos"]]
        return cls(**d)
