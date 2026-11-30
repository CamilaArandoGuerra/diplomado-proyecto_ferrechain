"""Extensión 1: firmas digitales ECDSA (curva secp256k1, la misma de Bitcoin)."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


class Billetera:
    """Par de claves de un responsable de la ferretería (almacenero, cajero, etc.)."""

    def __init__(self, clave_privada: ec.EllipticCurvePrivateKey | None = None):
        self._privada = clave_privada or ec.generate_private_key(ec.SECP256K1())

    @property
    def clave_publica(self) -> str:
        """Clave pública comprimida en hexadecimal (33 bytes)."""
        return self._privada.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
        ).hex()

    def firmar(self, mensaje: str) -> str:
        return self._privada.sign(mensaje.encode("utf-8"), ec.ECDSA(hashes.SHA256())).hex()

    def exportar_pem(self, contrasena: bytes) -> bytes:
        """Respaldo cifrado de la clave privada (política de custodia)."""
        return self._privada.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(contrasena),
        )

    @classmethod
    def importar_pem(cls, pem: bytes, contrasena: bytes) -> "Billetera":
        return cls(serialization.load_pem_private_key(pem, password=contrasena))


def verificar_firma(clave_publica_hex: str, mensaje: str, firma_hex: str) -> bool:
    try:
        publica = ec.EllipticCurvePublicKey.from_encoded_point(
            ec.SECP256K1(), bytes.fromhex(clave_publica_hex)
        )
        publica.verify(bytes.fromhex(firma_hex), mensaje.encode("utf-8"), ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False
