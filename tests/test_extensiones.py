import copy

from src.bloque import Movimiento
from src.ejemplo import cadena_de_ejemplo
from src.firmas import Billetera, verificar_firma
from src.merkle import prueba_merkle, raiz_merkle, sha256, verificar_prueba
from src.red import Red

NODOS = ["central", "sucursal", "auditor"]


# ---------------------------------------------------------------- firmas
def test_firma_valida_y_alterada():
    b = Billetera()
    f = b.firmar("hola")
    assert verificar_firma(b.clave_publica, "hola", f)
    assert not verificar_firma(b.clave_publica, "hola!", f)
    assert not verificar_firma(Billetera().clave_publica, "hola", f)


def test_respaldo_pem_cifrado():
    b = Billetera()
    pem = b.exportar_pem(b"clave-segura")
    assert b"ENCRYPTED" in pem
    assert Billetera.importar_pem(pem, b"clave-segura").clave_publica == b.clave_publica


def test_movimiento_firmado():
    b = Billetera()
    m = Movimiento("X", "x", "ENTRADA", 1, "u", "R", "D").firmar(b)
    assert verificar_firma(m.clave_publica, m.contenido(), m.firma)


# ---------------------------------------------------------------- merkle
def test_merkle_impar_y_prueba():
    hojas = [sha256(str(i)) for i in range(5)]
    raiz = raiz_merkle(hojas)
    for i, h in enumerate(hojas):
        assert verificar_prueba(h, prueba_merkle(hojas, i), raiz)
    assert not verificar_prueba(sha256("falso"), prueba_merkle(hojas, 0), raiz)


def test_merkle_cambia_con_orden():
    a, b = sha256("a"), sha256("b")
    assert raiz_merkle([a, b]) != raiz_merkle([b, a])


# ------------------------------------------------------------------ red
def _red():
    c, bill = cadena_de_ejemplo(dificultad=2)
    return Red(c, NODOS), bill


def test_difusion_de_bloque_valido():
    red, bill = _red()
    central = red.nodos["central"].cadena
    central.agregar_movimiento(
        Movimiento("CLA-3", "Clavo", "SALIDA", 2, "kg", "CAJ-01", "NV-9").firmar(bill["CAJ-01"])
    )
    bloque, _ = central.minar_pendientes()
    assert all(red.difundir("central", bloque).values())
    assert len(set(red.huellas().values())) == 1


def test_red_rechaza_bloque_manipulado():
    red, bill = _red()
    central = red.nodos["central"].cadena
    central.agregar_movimiento(
        Movimiento("CLA-3", "Clavo", "SALIDA", 2, "kg", "CAJ-01", "NV-9").firmar(bill["CAJ-01"])
    )
    bloque, _ = central.minar_pendientes()
    falso = copy.deepcopy(bloque)
    falso.movimientos[0].cantidad = 1
    assert not any(red.difundir("central", falso).values())


def test_nodo_manipulado_se_corrige_por_consenso():
    red, _ = _red()
    red.nodos["sucursal"].cadena.bloques[2].movimientos.pop(0)
    assert not red.nodos["sucursal"].cadena.es_valida()
    cambios = red.consenso()
    assert cambios["sucursal"] is True
    assert red.nodos["sucursal"].cadena.es_valida()
    assert len(set(red.huellas().values())) == 1


def test_cadena_reminada_queda_en_minoria():
    """Re-minar una cadena alterada no basta: no supera el trabajo de la honesta."""
    red, _ = _red()
    c = red.nodos["sucursal"].cadena
    c.bloques[2].movimientos.pop(0)  # oculta una salida (no rompe firmas)
    for i in range(2, len(c.bloques)):
        c.bloques[i].hash_anterior = c.bloques[i - 1].hash
        c.bloques[i].minar()
    assert c.es_valida()  # localmente parece válida...
    red.consenso()
    assert red.nodos["central"].cadena.ultimo.hash != c.ultimo.hash  # ...pero nadie la adopta
    assert red.huellas()["sucursal"] != red.mayoria()  # y se ve que difiere de la mayoría
