import copy

import pytest

from src.bloque import Movimiento
from src.cadena import Cadena, ErrorMovimiento
from src.ejemplo import cadena_de_ejemplo
from src.firmas import Billetera


@pytest.fixture(scope="module")
def base():
    return cadena_de_ejemplo(dificultad=2)


@pytest.fixture
def cadena(base):
    return copy.deepcopy(base[0])


@pytest.fixture
def billeteras(base):
    return base[1]


# ---------------------------------------------------------------- núcleo
def test_cadena_integra_es_valida(cadena):
    assert cadena.es_valida()
    assert len(cadena.bloques) == 5  # génesis + 4


def test_hash_cumple_dificultad(cadena):
    for b in cadena.bloques:
        assert b.hash.startswith("0" * b.dificultad)
        assert b.hash == b.calcular_hash()


def test_encadenamiento(cadena):
    for ant, act in zip(cadena.bloques, cadena.bloques[1:]):
        assert act.hash_anterior == ant.hash


def test_stock_calculado(cadena):
    s = cadena.stock()
    assert s["CEM-IP30"] == 200 - 45 - 70 + 100
    assert s["FIE-12"] == 150 - 30 - 25
    assert s["TUB-PVC4"] == 52


# ---------------------------------------------------- manipulaciones del caso
def test_detecta_salida_oculta(cadena):
    """Manipulación principal del caso: borrar una salida de mercadería."""
    cadena.bloques[2].movimientos.pop(0)
    errores = cadena.validar()
    assert any("Merkle" in e for e in errores)


def test_detecta_cantidad_alterada(cadena):
    cadena.bloques[3].movimientos[1].cantidad = 7
    errores = cadena.validar()
    assert any("Merkle" in e for e in errores)
    assert any("firma" in e for e in errores)


def test_detecta_bloque_eliminado(cadena):
    del cadena.bloques[2]
    errores = cadena.validar()
    assert any("hash_anterior" in e for e in errores)


def test_detecta_hash_reemplazado_sin_minar(cadena):
    b = cadena.bloques[2]
    b.movimientos.pop(0)
    b.raiz_merkle = b.calcular_merkle()
    b.hash = b.calcular_hash()  # sin PoW
    errores = cadena.validar()
    assert errores  # falla PoW o enlace del bloque siguiente


def test_remina_todo_pero_firma_delata_edicion(cadena):
    """Aunque se re-mine toda la cadena, cambiar una cantidad rompe la firma."""
    b = cadena.bloques[2]
    b.movimientos[0].cantidad = 5
    for i in range(2, len(cadena.bloques)):
        cadena.bloques[i].hash_anterior = cadena.bloques[i - 1].hash
        cadena.bloques[i].minar()
    errores = cadena.validar()
    assert any("firma digital inválida" in e for e in errores)


# ------------------------------------------------------ reglas de negocio
def test_rechaza_salida_sin_stock(cadena, billeteras):
    m = Movimiento("CLA-3", "Clavo", "SALIDA", 999, "kg", "CAJ-01", "NV-X").firmar(billeteras["CAJ-01"])
    with pytest.raises(ErrorMovimiento, match="stock insuficiente"):
        cadena.agregar_movimiento(m)


def test_rechaza_responsable_no_autorizado(cadena):
    intruso = Billetera()
    m = Movimiento("CLA-3", "Clavo", "ENTRADA", 5, "kg", "EXT-99", "NR-X").firmar(intruso)
    with pytest.raises(ErrorMovimiento, match="no autorizado"):
        cadena.agregar_movimiento(m)


def test_rechaza_suplantacion(cadena):
    """Alguien firma con su clave pero dice ser el almacenero."""
    m = Movimiento("CLA-3", "Clavo", "ENTRADA", 5, "kg", "ALM-01", "NR-X").firmar(Billetera())
    with pytest.raises(ErrorMovimiento, match="clave pública"):
        cadena.agregar_movimiento(m)


def test_rechaza_cantidad_no_positiva(cadena, billeteras):
    m = Movimiento("CLA-3", "Clavo", "ENTRADA", -3, "kg", "ALM-01", "NR-X").firmar(billeteras["ALM-01"])
    with pytest.raises(ErrorMovimiento):
        cadena.agregar_movimiento(m)


def test_minar_sin_pendientes(cadena):
    with pytest.raises(ErrorMovimiento):
        cadena.minar_pendientes()


# ------------------------------------------------------------ persistencia
def test_guardar_y_cargar(cadena, tmp_path):
    ruta = tmp_path / "cadena.json"
    cadena.guardar(ruta)
    copia = Cadena.cargar(ruta)
    assert copia.es_valida()
    assert copia.ultimo.hash == cadena.ultimo.hash


def test_json_editado_se_detecta(cadena, tmp_path):
    ruta = tmp_path / "cadena.json"
    cadena.guardar(ruta)
    texto = ruta.read_text("utf-8").replace('"cantidad": 45', '"cantidad": 4', 1)
    ruta.write_text(texto, "utf-8")
    assert not Cadena.cargar(ruta).es_valida()
