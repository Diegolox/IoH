"""Fuentes de gestos: la placa por Bluetooth o el modo simulado.

Las dos llaman, desde su propio hilo, a:
  al_recibir(datos: bytes, t: float)   t = time.perf_counter() a la llegada
  al_cambiar(estado: str, detalle: str)
"""
import asyncio
import random
import threading
import time

import protocolo

BUSCANDO, OK, MAL = "buscando", "ok", "mal"
REINTENTO_S = 2


class SensorBLE(threading.Thread):
    simulado = False
    nombre = protocolo.NOMBRE_BLE

    def __init__(self, al_recibir, al_cambiar):
        super().__init__(daemon=True, name="sensor-ble")
        self.al_recibir, self.al_cambiar = al_recibir, al_cambiar
        self.bucle = None
        self.tarea = None
        self.parar = threading.Event()

    def run(self):
        try:
            asyncio.run(self._principal())
        except asyncio.CancelledError:
            pass

    async def _principal(self):
        self.bucle, self.tarea = asyncio.get_running_loop(), asyncio.current_task()
        self.al_cambiar(BUSCANDO, "buscando…")
        while not self.parar.is_set():
            try:
                detalle = await self._sesion()
            except asyncio.CancelledError:
                raise
            except Exception as error:  # Bluetooth apagado, emparejamiento, etc.
                detalle = f"error: {error or type(error).__name__}"
            self.al_cambiar(MAL, detalle)
            await asyncio.sleep(REINTENTO_S)

    async def _sesion(self):
        """Una conexión completa. Devuelve el motivo por el que ha terminado."""
        from bleak import BleakClient, BleakScanner

        placa = await BleakScanner.find_device_by_filter(
            lambda _, anuncio: anuncio.local_name == protocolo.NOMBRE_BLE, timeout=10)
        if placa is None:
            return "no encontrada"
        cortado = asyncio.Event()

        def al_cortar(_):
            # Avisa en el acto, sin esperar a que se cierre la conexión.
            self.al_cambiar(MAL, "desconectado")
            cortado.set()

        # Sin caché: la misma placa pudo conectarse antes con otro firmware.
        async with BleakClient(placa, disconnected_callback=al_cortar,
                               winrt={"use_cached_services": False}) as cliente:
            if cliente.services.get_characteristic(protocolo.UUID_GESTOS) is None:
                return "firmware sin gestos"
            await cliente.start_notify(
                protocolo.UUID_GESTOS,
                lambda _, datos: self.al_recibir(bytes(datos), time.perf_counter()))
            if not cortado.is_set():
                self.al_cambiar(OK, "conectado")
            await cortado.wait()
        return "desconectado"

    def detener(self):
        self.parar.set()
        if self.bucle and self.tarea:
            try:
                self.bucle.call_soon_threadsafe(self.tarea.cancel)
            except RuntimeError:
                pass  # El bucle ya estaba cerrado.


class SensorSimulado(threading.Thread):
    """Inventa gestos a intervalos irregulares: no se sabe la cadencia real."""
    simulado = True
    nombre = "simulado"

    def __init__(self, al_recibir, al_cambiar, semilla=None):
        super().__init__(daemon=True, name="sensor-simulado")
        self.al_recibir, self.al_cambiar = al_recibir, al_cambiar
        self.azar = random.Random(semilla)
        self.parar = threading.Event()

    def run(self):
        self.al_cambiar(OK, "simulado")
        inicio, contador = time.perf_counter(), 0
        gesto, cambio = "reposo", inicio
        while not self.parar.wait(self.azar.uniform(0.15, 0.7)):
            ahora = time.perf_counter()
            if ahora >= cambio:
                gesto = self.azar.choice([g for g in protocolo.CODIGOS if g != gesto])
                largo = gesto in ("manejo", "reposo")
                cambio = ahora + self.azar.uniform(*((2, 5) if largo else (0.6, 1.5)))
            contador += 2 if self.azar.random() < 0.02 else 1  # A veces se pierde uno.
            mensaje = protocolo.Mensaje(gesto, self.azar.randint(55, 99), contador,
                                        int((ahora - inicio) * 1000))
            self.al_recibir(protocolo.escribir(mensaje), ahora)

    def detener(self):
        self.parar.set()
