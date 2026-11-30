"""Extensión 3: red simulada de nodos con consenso por mayor trabajo acumulado.

Nodos del caso: la tienda central, la sucursal y el auditor/contador externo.
Cada nodo guarda su propia copia; un nodo que altera su copia queda en
minoría y es corregido por los demás.
"""
from __future__ import annotations

import copy

from .bloque import Bloque
from .cadena import Cadena


class Nodo:
    def __init__(self, nombre: str, cadena: Cadena):
        self.nombre = nombre
        self.cadena = copy.deepcopy(cadena)
        self.rechazados: list[str] = []

    def recibir_bloque(self, bloque: Bloque) -> bool:
        """Acepta un bloque difundido solo si es válido y extiende su punta."""
        b = copy.deepcopy(bloque)
        errores = self.cadena.validar_bloque(b, self.cadena.ultimo)
        if errores:
            self.rechazados += errores
            return False
        self.cadena.bloques.append(b)
        return True

    def resolver_conflictos(self, otras: list[Cadena]) -> bool:
        """Adopta la cadena válida con más trabajo acumulado. True si cambió."""
        mejor = self.cadena if self.cadena.es_valida() else None
        for c in otras:
            if c.es_valida() and (mejor is None or c.trabajo_acumulado() > mejor.trabajo_acumulado()):
                mejor = c
        if mejor is not None and mejor is not self.cadena:
            self.cadena = copy.deepcopy(mejor)
            return True
        return False


class Red:
    def __init__(self, cadena_base: Cadena, nombres: list[str]):
        self.nodos = {n: Nodo(n, cadena_base) for n in nombres}

    def difundir(self, origen: str, bloque: Bloque) -> dict[str, bool]:
        return {n: nodo.recibir_bloque(bloque) for n, nodo in self.nodos.items() if n != origen}

    def consenso(self) -> dict[str, bool]:
        cadenas = [n.cadena for n in self.nodos.values()]
        return {n: nodo.resolver_conflictos(cadenas) for n, nodo in self.nodos.items()}

    def huellas(self) -> dict[str, str]:
        """Hash de la punta de cada nodo: si coinciden, hay acuerdo."""
        return {n: nodo.cadena.ultimo.hash[:12] for n, nodo in self.nodos.items()}

    def mayoria(self) -> str:
        """Hash de punta que comparte la mayoría de nodos."""
        votos: dict[str, int] = {}
        for h in self.huellas().values():
            votos[h] = votos.get(h, 0) + 1
        return max(votos, key=votos.get)
