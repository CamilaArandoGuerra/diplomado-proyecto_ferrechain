"""Datos de ejemplo: ferretería en Sucre (Bolivia) con tienda central y sucursal."""
from .bloque import Movimiento
from .cadena import Cadena
from .firmas import Billetera

# Códigos internos de responsables (no se guardan nombres en la cadena)
RESPONSABLES = ("ALM-01", "CAJ-01", "CAJ-02")


def crear_billeteras() -> dict[str, Billetera]:
    return {r: Billetera() for r in RESPONSABLES}


def mov(b: Billetera, resp: str, cod, prod, tipo, cant, unidad, doc, fecha) -> Movimiento:
    return Movimiento(cod, prod, tipo, cant, unidad, resp, doc, fecha).firmar(b)


def lotes_de_ejemplo(bill: dict[str, Billetera]) -> list[list[Movimiento]]:
    a, c1, c2 = bill["ALM-01"], bill["CAJ-01"], bill["CAJ-02"]
    return [
        [  # Bloque 1: recepción de proveedores
            mov(a, "ALM-01", "CEM-IP30", "Cemento IP-30 bolsa 50 kg", "ENTRADA", 200, "bolsa", "NR-1041", "2026-11-23T08:10:00-04:00"),
            mov(a, "ALM-01", "FIE-12", "Fierro corrugado 12 mm x 12 m", "ENTRADA", 150, "barra", "NR-1042", "2026-11-23T08:40:00-04:00"),
            mov(a, "ALM-01", "CLA-3", "Clavo de 3 pulgadas", "ENTRADA", 80, "kg", "NR-1043", "2026-11-23T09:05:00-04:00"),
        ],
        [  # Bloque 2: ventas del día
            mov(c1, "CAJ-01", "CEM-IP30", "Cemento IP-30 bolsa 50 kg", "SALIDA", 45, "bolsa", "NV-5531", "2026-11-24T10:15:00-04:00"),
            mov(c1, "CAJ-01", "FIE-12", "Fierro corrugado 12 mm x 12 m", "SALIDA", 30, "barra", "NV-5532", "2026-11-24T11:02:00-04:00"),
            mov(c2, "CAJ-02", "CLA-3", "Clavo de 3 pulgadas", "SALIDA", 12, "kg", "NV-5533", "2026-11-24T15:30:00-04:00"),
        ],
        [  # Bloque 3: nuevo ingreso y más ventas
            mov(a, "ALM-01", "TUB-PVC4", "Tubo PVC 4 pulgadas x 6 m", "ENTRADA", 60, "pieza", "NR-1050", "2026-11-25T08:20:00-04:00"),
            mov(c2, "CAJ-02", "CEM-IP30", "Cemento IP-30 bolsa 50 kg", "SALIDA", 70, "bolsa", "NV-5540", "2026-11-25T09:45:00-04:00"),
            mov(c1, "CAJ-01", "TUB-PVC4", "Tubo PVC 4 pulgadas x 6 m", "SALIDA", 8, "pieza", "NV-5541", "2026-11-25T16:10:00-04:00"),
        ],
        [  # Bloque 4: cierre de semana
            mov(c1, "CAJ-01", "FIE-12", "Fierro corrugado 12 mm x 12 m", "SALIDA", 25, "barra", "NV-5560", "2026-11-26T10:00:00-04:00"),
            mov(a, "ALM-01", "CEM-IP30", "Cemento IP-30 bolsa 50 kg", "ENTRADA", 100, "bolsa", "NR-1061", "2026-11-26T14:30:00-04:00"),
        ],
    ]


def cadena_de_ejemplo(dificultad: int = 3) -> tuple[Cadena, dict[str, Billetera]]:
    bill = crear_billeteras()
    c = Cadena(dificultad, {r: b.clave_publica for r, b in bill.items()})
    for lote in lotes_de_ejemplo(bill):
        for m in lote:
            c.agregar_movimiento(m)
        c.minar_pendientes()
    return c, bill
