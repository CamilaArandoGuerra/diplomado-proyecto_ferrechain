"""Extensión 2: árbol de Merkle para resumir los movimientos de un bloque."""
import hashlib


def sha256(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def raiz_merkle(hojas: list[str]) -> str:
    """Devuelve la raíz de Merkle de una lista de hashes (hex).

    Si un nivel tiene un número impar de nodos se duplica el último,
    igual que en Bitcoin. Una lista vacía da el hash de la cadena vacía.
    """
    if not hojas:
        return sha256("")
    nivel = list(hojas)
    while len(nivel) > 1:
        if len(nivel) % 2 == 1:
            nivel.append(nivel[-1])
        nivel = [sha256(nivel[i] + nivel[i + 1]) for i in range(0, len(nivel), 2)]
    return nivel[0]


def prueba_merkle(hojas: list[str], indice: int) -> list[tuple[str, str]]:
    """Camino de hermanos para demostrar que hojas[indice] está en el árbol.

    Cada paso es (hash_hermano, lado) con lado 'izq' o 'der'.
    """
    prueba, nivel, i = [], list(hojas), indice
    while len(nivel) > 1:
        if len(nivel) % 2 == 1:
            nivel.append(nivel[-1])
        hermano = i ^ 1
        prueba.append((nivel[hermano], "izq" if hermano < i else "der"))
        nivel = [sha256(nivel[k] + nivel[k + 1]) for k in range(0, len(nivel), 2)]
        i //= 2
    return prueba


def verificar_prueba(hoja: str, prueba: list[tuple[str, str]], raiz: str) -> bool:
    actual = hoja
    for hermano, lado in prueba:
        actual = sha256(hermano + actual) if lado == "izq" else sha256(actual + hermano)
    return actual == raiz
