"""Cadena de bloques del inventario: registro, minado, validación y persistencia."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .bloque import TIPOS_VALIDOS, Bloque, Movimiento
from .firmas import verificar_firma

HASH_CERO = "0" * 64


class ErrorMovimiento(ValueError):
    """Movimiento rechazado antes de entrar a la cadena."""


class Cadena:
    def __init__(self, dificultad: int = 3, autorizados: dict[str, str] | None = None):
        self.dificultad = dificultad
        # Red permisionada: responsable -> clave pública registrada
        self.autorizados: dict[str, str] = dict(autorizados or {})
        self.pendientes: list[Movimiento] = []
        self.bloques: list[Bloque] = [self._genesis()]

    # ------------------------------------------------------------------ altas
    def _genesis(self) -> Bloque:
        g = Bloque(0, [], HASH_CERO, self.dificultad, marca_tiempo="2026-11-27T00:00:00+00:00")
        g.minar()
        return g

    def registrar_responsable(self, codigo: str, clave_publica: str) -> None:
        self.autorizados[codigo] = clave_publica

    @property
    def ultimo(self) -> Bloque:
        return self.bloques[-1]

    def stock(self, incluir_pendientes: bool = False) -> dict[str, int]:
        saldo: dict[str, int] = defaultdict(int)
        movs = [m for b in self.bloques for m in b.movimientos]
        if incluir_pendientes:
            movs += self.pendientes
        for m in movs:
            saldo[m.codigo_producto] += m.cantidad if m.tipo == "ENTRADA" else -m.cantidad
        return dict(saldo)

    def _revisar_movimiento(self, m: Movimiento) -> list[str]:
        """Reglas del caso. Devuelve la lista de problemas (vacía = correcto)."""
        errores = []
        if m.tipo not in TIPOS_VALIDOS:
            errores.append(f"tipo desconocido '{m.tipo}'")
        if not isinstance(m.cantidad, int) or m.cantidad <= 0:
            errores.append("la cantidad debe ser un entero positivo")
        registrada = self.autorizados.get(m.responsable)
        if registrada is None:
            errores.append(f"responsable '{m.responsable}' no autorizado")
        elif m.clave_publica != registrada:
            errores.append("la clave pública no corresponde al responsable")
        elif not verificar_firma(m.clave_publica, m.contenido(), m.firma):
            errores.append("firma digital inválida")
        return errores

    def agregar_movimiento(self, m: Movimiento) -> None:
        errores = self._revisar_movimiento(m)
        if m.tipo == "SALIDA" and not errores:
            disponible = self.stock(incluir_pendientes=True).get(m.codigo_producto, 0)
            if m.cantidad > disponible:
                errores.append(f"stock insuficiente de {m.codigo_producto} ({disponible})")
        if errores:
            raise ErrorMovimiento("; ".join(errores))
        self.pendientes.append(m)

    def minar_pendientes(self) -> tuple[Bloque, float]:
        if not self.pendientes:
            raise ErrorMovimiento("no hay movimientos pendientes")
        b = Bloque(len(self.bloques), self.pendientes, self.ultimo.hash, self.dificultad)
        segundos = b.minar()
        self.bloques.append(b)
        self.pendientes = []
        return b, segundos

    # ------------------------------------------------------------- validación
    def validar_bloque(self, b: Bloque, anterior: Bloque | None) -> list[str]:
        e = []
        p = f"Bloque {b.indice}:"
        if b.calcular_merkle() != b.raiz_merkle:
            e.append(f"{p} la raíz de Merkle no coincide (movimientos alterados)")
        if b.calcular_hash() != b.hash:
            e.append(f"{p} el hash guardado no coincide con su contenido")
        if not b.hash.startswith("0" * b.dificultad) or b.dificultad < self.dificultad:
            e.append(f"{p} no cumple la prueba de trabajo")
        if anterior is not None:
            if b.indice != anterior.indice + 1:
                e.append(f"{p} índice fuera de secuencia (¿bloque eliminado?)")
            if b.hash_anterior != anterior.hash:
                e.append(f"{p} hash_anterior no enlaza con el bloque {anterior.indice}")
        for m in b.movimientos:
            for problema in self._revisar_movimiento(m):
                e.append(f"{p} movimiento {m.documento}: {problema}")
        return e

    def validar(self) -> list[str]:
        """Validación completa. Devuelve todos los errores encontrados."""
        errores = []
        g = self.bloques[0]
        if g.indice != 0 or g.hash_anterior != HASH_CERO:
            errores.append("Bloque génesis alterado")
        for i, b in enumerate(self.bloques):
            errores += self.validar_bloque(b, self.bloques[i - 1] if i else None)
        # Regla de negocio: ningún producto puede quedar con stock negativo
        saldo: dict[str, int] = defaultdict(int)
        for b in self.bloques:
            for m in b.movimientos:
                saldo[m.codigo_producto] += m.cantidad if m.tipo == "ENTRADA" else -m.cantidad
                if saldo[m.codigo_producto] < 0:
                    errores.append(f"Bloque {b.indice}: stock negativo de {m.codigo_producto}")
        return errores

    def es_valida(self) -> bool:
        return not self.validar()

    def trabajo_acumulado(self) -> int:
        """Trabajo esperado total (16^dificultad por bloque): base de la regla de consenso."""
        return sum(16 ** b.dificultad for b in self.bloques)

    # ------------------------------------------------------------ persistencia
    def a_dict(self) -> dict:
        return {
            "dificultad": self.dificultad,
            "autorizados": self.autorizados,
            "bloques": [b.a_dict() for b in self.bloques],
        }

    def guardar(self, ruta: str | Path) -> None:
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        Path(ruta).write_text(json.dumps(self.a_dict(), indent=2, ensure_ascii=False), "utf-8")

    @classmethod
    def desde_dict(cls, d: dict) -> "Cadena":
        c = cls.__new__(cls)
        c.dificultad = d["dificultad"]
        c.autorizados = dict(d["autorizados"])
        c.pendientes = []
        c.bloques = [Bloque.desde_dict(b) for b in d["bloques"]]
        return c

    @classmethod
    def cargar(cls, ruta: str | Path) -> "Cadena":
        return cls.desde_dict(json.loads(Path(ruta).read_text("utf-8")))
