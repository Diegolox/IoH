"""Formato del mensaje de gesto que envía la placa. Es lo ÚNICO que hay que
cambiar si el firmware acaba usando otro formato.

El firmware que clasifica todavía no existe; esto es la propuesta (ver README).
"""
from dataclasses import dataclass
import struct

NOMBRE_BLE = "XIAO-IMU"
# Mismo servicio que los prototipos, pero otra característica: la 0002 envía
# datos crudos de la IMU y la 0003 enviaría gestos ya clasificados.
UUID_GESTOS = "ac450003-8c4d-4e82-a36d-2715dca20104"

# Little-endian, 8 bytes: uint32 placa_ms, uint16 contador, uint8 gesto, uint8 confianza
PAQUETE = struct.Struct("<IHBB")
MODULO_CONTADOR = 1 << 16

GESTOS = {0: "undefined", 1: "pase", 2: "recepcion", 3: "tiro", 4: "manejo", 5: "reposo"}
CODIGOS = {nombre: codigo for codigo, nombre in GESTOS.items()}


@dataclass(frozen=True)
class Mensaje:
    gesto: str       # uno de GESTOS
    confianza: int   # 0-100 %
    contador: int    # sube de 1 en 1 y vuelve a 0 tras 65535
    placa_ms: int    # millis() de la placa al acabar la ventana clasificada


def leer(datos):
    """Convierte los bytes recibidos en Mensaje. Lanza ValueError si no encajan."""
    if len(datos) != PAQUETE.size:
        raise ValueError(f"longitud {len(datos)}, se esperaban {PAQUETE.size} bytes")
    placa_ms, contador, codigo, confianza = PAQUETE.unpack(datos)
    if codigo not in GESTOS:
        raise ValueError(f"gesto desconocido: {codigo}")
    if confianza > 100:
        raise ValueError(f"confianza fuera de rango: {confianza}")
    return Mensaje(GESTOS[codigo], confianza, contador, placa_ms)


def escribir(mensaje):
    """Inverso de leer(). Lo usan el modo simulado y las pruebas."""
    return PAQUETE.pack(mensaje.placa_ms & 0xFFFFFFFF, mensaje.contador % MODULO_CONTADOR,
                        CODIGOS[mensaje.gesto], mensaje.confianza)
