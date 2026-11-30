# FerreChain — Inventario de ferretería con cadena de bloques

Proyecto final del módulo *Cadena de bloques* · **Modalidad B (prototipo en Python)**
Caso: **inventario de una ferretería en Sucre (Bolivia)** con tienda central, sucursal y auditor externo.
Manipulación que se detecta: **ocultar una salida de mercadería** (además de alterar cantidades y borrar bloques).

**Integrantes:** Camila Arando Guerra · Espinoza Cava Chelsea Melany  · Verduguez Choquevillca Shariel Aylin

## ¿Qué hace?

| Componente | Archivo | Descripción |
|---|---|---|
| Bloque + PoW | `src/bloque.py` | Cabecera (índice, marca de tiempo, hash anterior, raíz de Merkle, dificultad, nonce), SHA-256, minado |
| Cadena | `src/cadena.py` | Registro de movimientos, reglas de negocio (stock ≥ 0), validación completa, persistencia JSON |
| Extensión 1: firmas | `src/firmas.py` | ECDSA secp256k1; cada movimiento lo firma su responsable; respaldo PEM cifrado |
| Extensión 2: Merkle | `src/merkle.py` | Raíz de Merkle de los movimientos y prueba de inclusión |
| Extensión 3: red y consenso | `src/red.py` | 3 nodos, difusión de bloques, regla de mayor trabajo acumulado, detección del nodo divergente |
| Datos de ejemplo | `src/ejemplo.py` | 11 movimientos reales de una semana (cemento, fierro, clavos, tubos PVC) |

## Instalación y uso

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest -v                          # 25 pruebas automáticas
jupyter notebook demo.ipynb        # demostración completa (ya viene ejecutada)
```

Uso mínimo desde Python:

```python
from src.ejemplo import cadena_de_ejemplo
cadena, billeteras = cadena_de_ejemplo(dificultad=3)
cadena.bloques[3].movimientos.pop(1)   # ocultar una venta
print(cadena.validar())                # -> ['Bloque 3: la raíz de Merkle no coincide ...']
```

## Estructura

```
├── src/          código fuente
├── tests/        pruebas automáticas (pytest)
├── demo.ipynb    cuaderno de demostración ejecutado
├── datos/        cadena guardada en JSON
└── informe/      informe técnico (PDF) y gráfico de tiempos de minado
```

## Resultados principales

- La cadena íntegra pasa la validación; cada manipulación (borrar una salida, cambiar una cantidad, eliminar un bloque, editar el JSON) se detecta.
- Re-minar toda la cadena no basta: la firma digital delata la edición y la red deja al nodo alterado en minoría.
- Tiempo medio de minado: ~0,0001 s (dificultad 1) a ~5,7 s (dificultad 5); crece ≈16× por cada nivel.

## Limitaciones

Prototipo educativo: la red es simulada en memoria, sin red P2P real; si los datos se cargan mal en origen (conteo falso), la cadena los conserva igual. Ver la sección 7 del informe.
