"""
CONTROL DE BANDA TRANSPORTADORA - VISION + IDEABOARD
Windows 10/11 | OpenCV | ESP32 IdeaBoard | Webcam USB

Funcionamiento:
- La webcam detecta el QR colocado en el cubo.
- La posicion horizontal del centro del QR determina la estacion.
- El ESP32 recibe D para avanzar y S para detener.
- El motor trabaja a la velocidad configurada en el firmware (actualmente PWM 100%).
- Inicio automatico por QR estable; avance por posicion y parada si no hay progreso.
  Completa las cuatro estaciones, descarga a la derecha y espera otra muestra.
  Reversa opcional: solo tras confirmar el comando del firmware.
  La descarga requiere calibrar el borde fisico y no confirma mecanicamente la caida.

IMPORTANTE:
1. CMD_AVANZAR y SERIAL_BAUDRATE deben coincidir con el sketch del ESP32.
2. Las lineas moradas de la imagen se consideran limites de las estaciones.
3. El punto objetivo es el centro de cada zona entre dos limites.
4. OFFSET_FRENADO_FRACCION_ESTACION es un valor inicial de calibracion. La inercia
   real del motor debe medirse en pruebas antes de confiar en la precision de parada.
5. Este programa detiene el motor si pierde el QR. El firmware del ESP32 deberia
   incorporar tambien un watchdog serial para detener el motor si se pierde el PC.
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
import threading
import uuid
import os
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None


# ============================================================
# 1. CONFIGURACION DEL PROYECTO
# ============================================================

# Webcam: indices habituales en Windows (0, 1, 2...).
MAX_CAMARAS_A_BUSCAR = 10

# Resoluciones que se prueban en orden.
# Se intenta primero una resolucion alta y luego alternativas.
RESOLUCIONES_CAMARA = [
    (1280, 720, 30, "MJPG"),
    (1920, 1080, 30, "MJPG"),
    (1600, 900, 30, "MJPG"),
    (1280, 720, 30, "YUY2"),
    (640, 480, 30, "MJPG"),
]

# Comunicacion con la IdeaBoard.
SERIAL_BAUDRATE = 115200
CMD_AVANZAR = "D"       # Orden confirmada para avanzar a la derecha.
CMD_RETROCEDER = "I"    # Firmware BandaIdeaBoard
CMD_PARAR = "S"         # Orden de parada.
SERIAL_AGREGAR_SALTO_LINEA = False
TIEMPO_INICIO_ESP32 = 2.0

# Direccion de movimiento en la imagen.
# "DERECHA": E1 -> E2 -> E3 -> E4, de izquierda a derecha.
DIRECCION_BANDA = "DERECHA"

# Limites relativos de las cuatro zonas.
# En la captura suministrada, las divisiones estan aproximadamente en
# 0 %, 25 %, 50 %, 75 % y 100 % del ancho de imagen.
FRONTERAS_ESTACIONES = (0.00, 0.25, 0.50, 0.75, 1.00)
NUM_ESTACIONES = 4

# Region vertical de interes para buscar el QR.
# Reduce falsos positivos del fondo (ventanas, rejillas, etc.).
ROI_X_INICIO = 0.00
ROI_X_FIN = 1.00
ROI_Y_INICIO = 0.20
ROI_Y_FIN = 0.70

# Seguimiento y deteccion.
ALFA_SUAVIZADO = 0.55
AREA_MIN_QR = 250
FOTOGRAMAS_PERDIDOS_MAX = 1  # detener al primer cuadro sin posicion fiable
FRAMES_QR_ESTABLE = 3
RECUPERACION_AUTO_S = 5.0  # solo interrupciones breves con el mismo QR
TIEMPO_RETIRO_S = 0.7
TIEMPO_SIN_AVANCE_S = 4.0
# Descarga: el borde fisico se calibra con un clic antes del primer ciclo.
TIEMPO_MAX_DESCARGA_S = 6.0
TIEMPO_COLA_DESCARGA_S = 0.35  # breve avance solo tras perdida junto al borde
TIEMPO_MAX_ESPERA_VACIA_S = 4.0


# Control de parada por posicion de camara.
# Se manda S un poco antes del centro para compensar la inercia.
# Valor inicial: 10 % del ancho de una estacion.
# Debe ajustarse experimentalmente segun el desplazamiento real al frenar.
OFFSET_FRENADO_FRACCION_ESTACION = 0.10

# Tolerancia para aceptar que el cubo quedo cerca del centro de la estacion.
TOLERANCIA_PARADA_FRACCION_ESTACION = 0.15

# Confirmacion visual de que el cubo ya esta quieto.
UMBRAL_VELOCIDAD_PARADO_PX_S = 35.0
FRAMES_CONSECUTIVOS_PARADO = 8

# Archivo CSV de visitas.
ARCHIVO_REGISTRO = Path(__file__).resolve().parent / "registro_estaciones_v2.csv"

# Mostrar la ventana maximizada (no exclusiva pantalla completa).
VENTANA = "Control de banda - Vision y IdeaBoard"
ANCHO_VENTANA = 1400
ALTO_VENTANA = 850


# ============================================================
# 2. UTILIDADES DE CONSOLA Y PUERTOS
# ============================================================

def pausar_con_error(mensaje: str) -> None:
    print(f"\n[ERROR] {mensaje}")
    try:
        input("Presiona Enter para cerrar...")
    except EOFError:
        pass


def listar_puertos_serial():
    if serial is None:
        raise RuntimeError(
            "Falta pyserial. Instala las dependencias con:\n"
            "python -m pip install opencv-python numpy pyserial"
        )

    puertos = list(list_ports.comports())

    if not puertos:
        raise RuntimeError(
            "Windows no muestra puertos COM disponibles. "
            "Conecta la IdeaBoard y revisa el Administrador de dispositivos."
        )

    print("\n========== PUERTOS COM ==========")
    for i, puerto in enumerate(puertos):
        descripcion = puerto.description or "Dispositivo serial"
        print(f"[{i}] {puerto.device} - {descripcion}")
    print("=================================")

    while True:
        opcion = input(
            f"Selecciona el puerto de la IdeaBoard [0-{len(puertos)-1}]: "
        ).strip()

        if opcion == "":
            opcion = "0"

        if opcion.isdigit() and 0 <= int(opcion) < len(puertos):
            return puertos[int(opcion)].device

        print("[ERROR] Seleccion no valida.")


class MotorSeguro:
    """Renueva el watchdog solo mientras vision entrega cuadros recientes."""
    def __init__(self, puerto):
        self.s = serial.Serial(puerto, SERIAL_BAUDRATE, timeout=0.12, write_timeout=0.08)
        self.lock = threading.Lock()
        self.fin = threading.Event()
        self.comando = CMD_PARAR
        self.error = None
        self.ultimo_frame = time.perf_counter()
        try:
            time.sleep(TIEMPO_INICIO_ESP32)
            self.s.reset_input_buffer()
            self.s.write(b"AUTO\n")
            if self.s.readline().strip() != b"BANDA_AUTO_V1":
                raise RuntimeError("Carga el nuevo firmware BandaIdeaBoard antes de ejecutar.")
            self._enviar(CMD_PARAR)
        except BaseException:
            self.s.close()
            raise
        self.hilo = threading.Thread(target=self._latido, daemon=True)
        self.hilo.start()

    def _enviar(self, c):
        self.s.write(c.encode("ascii"))
        if self.s.readline().strip() != ("OK,"+c).encode("ascii"):
            raise RuntimeError("ESP32 sin confirmacion de " + c + "; revisar watchdog/USB.")

    def _fallo(self, exc):
        self.error = exc
        self.comando = CMD_PARAR
        try:
            self._enviar(CMD_PARAR)
        except Exception:
            pass  # watchdog detiene si no hay comunicacion

    def _latido(self):
        while not self.fin.wait(0.045):
            with self.lock:
                if self.error or self.comando == CMD_PARAR:
                    continue
                try:
                    if time.perf_counter()-self.ultimo_frame > 0.35:
                        raise RuntimeError("Vision sin cuadros procesados recientes; motor detenido.")
                    self._enviar(self.comando)
                except Exception as exc:
                    self._fallo(exc)

    def renovar(self, t_captura):
        with self.lock:
            if self.error:
                raise self.error
            if self.comando != CMD_PARAR and time.perf_counter()-self.ultimo_frame > 0.35:
                self._fallo(RuntimeError("Procesamiento de vision demasiado lento."))
                raise self.error
            self.ultimo_frame = t_captura

    def enviar(self, c):
        with self.lock:
            if c != CMD_PARAR:
                if self.error:
                    raise self.error
                if time.perf_counter()-self.ultimo_frame > 0.35:
                    raise RuntimeError("Cuadro de vision demasiado antiguo para mover motor.")
            try:
                self._enviar(c)
                self.comando = c
            except Exception as exc:
                self._fallo(exc)
                raise

    def close(self):
        self.fin.set()
        self.hilo.join(timeout=0.5)
        try:
            self.enviar(CMD_PARAR)
        finally:
            self.s.close()


def conectar_ideaboard():
    puerto = listar_puertos_serial()
    placa = MotorSeguro(puerto)
    print(f"[OK] Firmware y watchdog confirmados en {puerto} (115200).")
    return placa, puerto


def enviar_comando(placa, comando: str) -> None:
    placa.enviar(comando)


# ============================================================
# 3. DETECCION Y APERTURA DE WEBCAM EN WINDOWS
# ============================================================

def probar_indice_camara(indice: int):
    backends = [
        ("DirectShow", cv2.CAP_DSHOW),
        ("Media Foundation", cv2.CAP_MSMF),
    ]

    for nombre_backend, backend in backends:
        camara = cv2.VideoCapture(indice, backend)

        if not camara.isOpened():
            camara.release()
            continue

        correcto, frame = camara.read()
        if correcto and frame is not None:
            alto, ancho = frame.shape[:2]
            camara.release()
            return {
                "indice": indice,
                "backend": backend,
                "backend_nombre": nombre_backend,
                "ancho": ancho,
                "alto": alto,
            }

        camara.release()

    return None


def seleccionar_camara():
    disponibles = []

    print("\nBuscando webcams...")
    for indice in range(MAX_CAMARAS_A_BUSCAR):
        info = probar_indice_camara(indice)
        if info is not None:
            disponibles.append(info)
            print(
                f"[{len(disponibles)-1}] Camara {indice} - "
                f"{info['ancho']}x{info['alto']} "
                f"({info['backend_nombre']})"
            )

    if not disponibles:
        raise RuntimeError(
            "No se encontro una webcam. Comprueba que Windows la reconoce "
            "y que ninguna otra aplicacion la esta utilizando."
        )

    while True:
        opcion = input(
            f"Selecciona la webcam [0-{len(disponibles)-1}] (Enter = 0): "
        ).strip()

        if opcion == "":
            opcion = "0"

        if opcion.isdigit() and 0 <= int(opcion) < len(disponibles):
            return disponibles[int(opcion)]

        print("[ERROR] Seleccion no valida.")


def abrir_camara(info_camara):
    indice = info_camara["indice"]
    backends = [
        ("DirectShow", cv2.CAP_DSHOW),
        ("Media Foundation", cv2.CAP_MSMF),
        ("Automatico", cv2.CAP_ANY),
    ]

    for nombre_backend, backend in backends:
        for ancho, alto, fps, formato in RESOLUCIONES_CAMARA:
            camara = cv2.VideoCapture(indice, backend)

            if not camara.isOpened():
                camara.release()
                continue

            if formato:
                fourcc = cv2.VideoWriter_fourcc(*formato)
                camara.set(cv2.CAP_PROP_FOURCC, fourcc)

            camara.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
            camara.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)
            camara.set(cv2.CAP_PROP_FPS, fps)
            camara.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            camara.set(cv2.CAP_PROP_AUTOFOCUS, 1)

            # Descartar fotogramas iniciales de la webcam.
            correcto = False
            frame = None
            for _ in range(8):
                correcto, frame = camara.read()
                if not correcto:
                    break

            if correcto and frame is not None:
                alto_real, ancho_real = frame.shape[:2]
                fps_real = camara.get(cv2.CAP_PROP_FPS)

                print("\n========== WEBCAM ==========")
                print(f"Indice: {indice}")
                print(f"Backend: {nombre_backend}")
                print(f"Resolucion real: {ancho_real}x{alto_real}")
                print(f"FPS informado: {fps_real:.1f}")
                print("============================")

                return camara

            camara.release()

    raise RuntimeError(
        "La webcam fue detectada, pero no se pudo iniciar la captura."
    )


# ============================================================
# 4. GEOMETRIA DE LAS ESTACIONES
# ============================================================

def obtener_geometria_estaciones(frame):
    alto, ancho = frame.shape[:2]

    fronteras = [
        int(round(fraccion * ancho))
        for fraccion in FRONTERAS_ESTACIONES
    ]

    centros = [
        int(round((fronteras[i] + fronteras[i + 1]) / 2))
        for i in range(NUM_ESTACIONES)
    ]

    anchos = [
        fronteras[i + 1] - fronteras[i]
        for i in range(NUM_ESTACIONES)
    ]

    return fronteras, centros, anchos


def dibujar_linea_vertical(frame, x, color, grosor=2, discontinua=False):
    alto = frame.shape[0]

    if not discontinua:
        cv2.line(frame, (x, 0), (x, alto - 1), color, grosor)
        return

    tramo = 18
    espacio = 12
    y = 0

    while y < alto:
        y_fin = min(y + tramo, alto - 1)
        cv2.line(frame, (x, y), (x, y_fin), color, grosor)
        y += tramo + espacio


def dibujar_estaciones(frame, fronteras, centros, visitadas, indice_objetivo):
    alto, ancho = frame.shape[:2]

    # Limites morados: fronteras entre las estaciones.
    for i, x in enumerate(fronteras):
        if i == 0 or i == len(fronteras) - 1:
            color = (255, 255, 0)  # cian BGR
        else:
            color = (255, 0, 255)  # magenta BGR
        dibujar_linea_vertical(frame, x, color, 2)

    # Centro objetivo de cada estacion.
    for i, centro in enumerate(centros):
        estacion = f"E{i + 1}"

        if estacion in visitadas:
            color = (0, 200, 0)
        elif i == indice_objetivo:
            color = (0, 220, 255)
        else:
            color = (180, 180, 180)

        dibujar_linea_vertical(frame, centro, color, 2, discontinua=True)

        cv2.putText(
            frame,
            estacion,
            (max(8, centro - 30), 38),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            color,
            2,
            cv2.LINE_AA
        )

        cv2.circle(frame, (centro, int(alto * 0.90)), 6, color, -1)


# ============================================================
# 5. DETECCION DEL QR Y DEL CENTRO DEL CUBO
# ============================================================

def detectar_cubo(frame, detector_qr):
    alto, ancho = frame.shape[:2]

    x0 = int(ancho * ROI_X_INICIO)
    x1 = int(ancho * ROI_X_FIN)
    y0 = int(alto * ROI_Y_INICIO)
    y1 = int(alto * ROI_Y_FIN)

    roi = frame[y0:y1, x0:x1]

    if roi.size == 0:
        return None

    texto_qr = ""
    gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    try:
        texto, puntos, _ = detector_qr.detectAndDecode(gris)
        if texto:
            texto_qr = texto
    except cv2.error:
        puntos = None

    # Si no se pudo localizar, intentar con imagen ecualizada.
    if puntos is None:
        try:
            clahe = cv2.createCLAHE(
                clipLimit=2.0,
                tileGridSize=(8, 8)
            )
            gris_mejorado = clahe.apply(gris)
            texto_alt, puntos, _ = detector_qr.detectAndDecode(gris_mejorado)
            if texto_alt:
                texto_qr = texto_alt
        except cv2.error:
            puntos = None

    if puntos is None:
        return None

    puntos = np.asarray(puntos, dtype=np.float32).reshape(-1, 2)

    if len(puntos) != 4:
        return None

    # Segundo intento de lectura con margen blanco alrededor del QR.
    if not texto_qr:
        xx, yy, ww, hh = cv2.boundingRect(puntos)
        margen = max(8, int(max(ww, hh) * 0.20))
        recorte = gris[max(0, yy-margen):min(gris.shape[0], yy+hh+margen),
                       max(0, xx-margen):min(gris.shape[1], xx+ww+margen)]
        if recorte.size:
            try:
                texto_qr, _, _ = detector_qr.detectAndDecode(recorte)
            except cv2.error:
                pass

    # Volver de coordenadas ROI a coordenadas de imagen completa.
    puntos[:, 0] += x0
    puntos[:, 1] += y0

    poligono = np.round(puntos).astype(np.int32).reshape((-1, 1, 2))

    if not cv2.isContourConvex(poligono):
        return None

    area = float(cv2.contourArea(poligono))
    if area < AREA_MIN_QR or area > alto * ancho * 0.25:
        return None

    x, y, w, h = cv2.boundingRect(poligono)
    if w <= 0 or h <= 0:
        return None

    relacion = w / h
    if not 0.45 <= relacion <= 2.2:
        return None

    centro = tuple(np.mean(puntos, axis=0).astype(int))

    return {
        "centro": centro,
        "caja": (x, y, w, h),
        "poligono": poligono,
        "area": area,
        "texto": texto_qr,
    }


def actualizar_centro(cubo, centro_anterior):
    detectado = cubo["centro"]

    if centro_anterior is None:
        return detectado

    return tuple(
        int(
            ALFA_SUAVIZADO * detectado[i]
            + (1.0 - ALFA_SUAVIZADO) * centro_anterior[i]
        )
        for i in range(2)
    )


# ============================================================
# 6. REGISTRO DE VISITAS
# ============================================================

def registrar_visita(estacion, cubo, x_final, x_objetivo, resolucion, recorrido):
    # Una visita solamente es válida si el QR se decodificó en esta estación.
    ahora = datetime.now().astimezone()
    muestra = cubo["texto"]
    campos = ["recorrido_id", "fecha", "hora", "fecha_hora", "estacion",
              "contenido_qr", "posicion_x_px", "objetivo_x_px", "error_px", "resolucion"]
    nuevo = not ARCHIVO_REGISTRO.exists() or ARCHIVO_REGISTRO.stat().st_size == 0
    with ARCHIVO_REGISTRO.open("a", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        if nuevo:
            escritor.writerow(campos)
        escritor.writerow([recorrido, ahora.date().isoformat(), ahora.strftime("%H:%M:%S"),
                           ahora.isoformat(timespec="seconds"), estacion, muestra,
                           int(x_final), int(x_objetivo), int(x_final-x_objetivo), resolucion])
    actualizar_resumen()


def actualizar_resumen():
    # El detalle es la fuente de verdad. Reconstruir una fila por recorrido.
    resumen = ARCHIVO_REGISTRO.with_name("resumen_estaciones.csv")
    filas = {}
    with ARCHIVO_REGISTRO.open(newline="", encoding="utf-8-sig") as archivo:
        for r in csv.DictReader(archivo, delimiter=";"):
            f = filas.setdefault(r["recorrido_id"], {"recorrido_id": r["recorrido_id"],
                "muestra": r["contenido_qr"], "secuencia": ""})
            f[r["estacion"]] = r["fecha"] + " " + r["hora"]
            # Dict conserva orden de insercion: registrar el orden real, no el numerico.
            f["secuencia"] = " -> ".join(e for e in f if e in ("E1", "E2", "E3", "E4"))
            f["estado"] = "COMPLETO" if all(e in f for e in ("E1","E2","E3","E4")) else "INCOMPLETO"
    tmp = resumen.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8-sig") as archivo:
        w = csv.DictWriter(archivo, fieldnames=["recorrido_id","muestra","E1","E2","E3","E4","secuencia","estado"], delimiter=";")
        w.writeheader()
        w.writerows(filas.values())
    os.replace(tmp, resumen)


# ============================================================
# 7. INTERFAZ Y CONTROL
# ============================================================

def configurar_ventana():
    cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(VENTANA, ANCHO_VENTANA, ALTO_VENTANA)


def texto(frame, contenido, posicion, escala=0.65, color=(255, 255, 255), grosor=2):
    cv2.putText(
        frame,
        contenido,
        posicion,
        cv2.FONT_HERSHEY_SIMPLEX,
        escala,
        color,
        grosor,
        cv2.LINE_AA
    )


def ruta_desde_estacion(indice):
    """Primera estacion elegida por la posicion inicial; luego E1..E4 pendientes."""
    return [indice] + [i for i in range(NUM_ESTACIONES) if i != indice]


def estacion_de_posicion(x, fronteras):
    return next((i for i in range(NUM_ESTACIONES)
                 if fronteras[i] <= x < fronteras[i+1]), None)


def main():
    parser = argparse.ArgumentParser(description="Control automatico con descarga a la derecha")
    parser.add_argument("--retroceso", default=CMD_RETROCEDER,
                        help="Caracter de reversa CONFIRMADO en el firmware")
    parser.add_argument("--salida-fraccion", type=float, default=None,
                        help="Borde fisico derecho, como fraccion del ancho de imagen; si se omite, calibrar con clic")
    args = parser.parse_args()
    if args.retroceso != CMD_RETROCEDER:
        parser.error("El firmware nuevo utiliza I para reversa")
    if args.retroceso is not None and (len(args.retroceso) != 1 or not args.retroceso.isascii()
            or not args.retroceso.isalnum() or args.retroceso.upper() in (CMD_AVANZAR, CMD_PARAR)):
        parser.error("El comando de reversa debe ser un caracter ASCII distinto de D y S")
    if args.salida_fraccion is not None and not (0.90 <= args.salida_fraccion < 1.0):
        parser.error("El borde derecho debe estar entre 0.90 y 1.0 (sin incluir 1.0); ajusta la vista si no es visible")
    print("\n================================================")
    print(" CONTROL DE BANDA - VISION + IDEABOARD")
    print("================================================")
    print("Inicio en cualquier estacion si la reversa esta habilitada; descarga tras 4/4.")
    print("Motor: PWM configurado en el ESP32 (100 %)")
    print("La posicion se determina con la webcam, no con temporizadores.")
    print("Inicio automatico | ESPACIO reanudar manual | P pausar | Q salir")
    print("================================================")

    placa = None
    camara = None
    motor_en_marcha = False

    try:
        placa, puerto = conectar_ideaboard()
        info_camara = seleccionar_camara()
        camara = abrir_camara(info_camara)

        detector_qr = cv2.QRCodeDetector()
        try:
            detector_qr.setEpsX(0.2)
            detector_qr.setEpsY(0.2)
        except AttributeError:
            pass

        configurar_ventana()

        calibracion = {"borde": args.salida_fraccion, "ancho": 0}
        def elegir_borde(evento, x, y, flags, param):
            if evento == cv2.EVENT_LBUTTONDOWN and calibracion["borde"] is None and calibracion["ancho"]:
                fraccion = x / calibracion["ancho"]
                if 0.90 <= fraccion < 1.0:
                    calibracion["borde"] = fraccion
                    print(f"[OK] Borde de descarga: {fraccion:.4f}; reutiliza --salida-fraccion {fraccion:.4f}")
        cv2.setMouseCallback(VENTANA, elegir_borde)
        estado = "ESPERA_INICIO"
        mensaje_estado = "Calibra el borde derecho de la banda con un clic."
        ruta = []
        sentido = 1
        descarga_inicio = None
        descarga_cola_inicio = None
        descarga_cerca = False
        descarga_espera_inicio = None
        modo_pausa = None
        indice_objetivo = 0
        visitadas = []
        recorrido = uuid.uuid4().hex[:12]
        muestra_id = None
        qr_candidato = None
        frames_qr = 0
        inicio_pausa = None
        retiro_desde = None
        progreso_x = None
        progreso_t = time.perf_counter()

        centro_suavizado = None
        centro_x_anterior = None
        tiempo_anterior_deteccion = None
        tiempo_anterior_frame = time.perf_counter()
        velocidad_x = 0.0

        fotogramas_perdidos = 0
        fotogramas_parado = 0
        ultimo_x_detectado = None

        fps = 0.0

        alto_real = int(camara.get(cv2.CAP_PROP_FRAME_HEIGHT))
        ancho_real = int(camara.get(cv2.CAP_PROP_FRAME_WIDTH))
        resolucion = f"{ancho_real}x{alto_real}"

        print("\n[OK] Sistema preparado. El motor permanece detenido.")
        print("[INFO] Calibra la salida haciendo clic sobre el extremo derecho real de la banda, no sobre el centro de E4.")
        if args.retroceso is None:
            print("[INFO] Reversa deshabilitada: inicia en E1 hasta confirmar el comando del ESP32.")
        else:
            print("[INFO] Reversa habilitada: inicio en cualquier estacion.")
        print("[INFO] El recorrido comienza automaticamente con un QR estable.")

        while True:
            correcto, frame = camara.read()

            if not correcto or frame is None:
                enviar_comando(placa, CMD_PARAR)
                motor_en_marcha = False
                raise RuntimeError("La webcam dejo de entregar imagenes. Motor detenido.")

            t_captura = time.perf_counter()
            alto, ancho = frame.shape[:2]
            calibracion["ancho"] = ancho
            borde_salida = round(calibracion["borde"] * ancho) if calibracion["borde"] is not None else None
            fronteras, centros, anchos_estacion = obtener_geometria_estaciones(frame)

            ancho_estacion = int(np.mean(anchos_estacion))
            offset_frenado = int(
                ancho_estacion * OFFSET_FRENADO_FRACCION_ESTACION
            )
            tolerancia_parada = int(
                ancho_estacion * TOLERANCIA_PARADA_FRACCION_ESTACION
            )

            cubo = detectar_cubo(frame, detector_qr)

            ahora = time.perf_counter()
            dt_deteccion = (
                ahora - tiempo_anterior_deteccion
                if tiempo_anterior_deteccion is not None
                else 0.0
            )
            dt_frame = ahora - tiempo_anterior_frame
            tiempo_anterior_frame = ahora

            qr_leido = cubo.get("texto", "") if cubo is not None else ""
            qr_visible = cubo is not None
            qr_distinto = bool(muestra_id and qr_leido and qr_leido != muestra_id)
            if qr_leido and qr_leido == qr_candidato:
                frames_qr += 1
            else:
                qr_candidato = qr_leido or None
                frames_qr = 1 if qr_leido else 0
            # Un QR diferente no puede sustituir la muestra activa.
            if estado not in ("ESPERA_INICIO", "FINALIZADO") and muestra_id and qr_leido and qr_leido != muestra_id:
                cubo = None
            if cubo is not None:
                fotogramas_perdidos = 0
                # Usar posicion sin filtro para el frenado (evita retardo extra).
                centro_suavizado = cubo["centro"]
                x_actual = int(centro_suavizado[0])
                ultimo_x_detectado = x_actual

                if dt_deteccion > 0 and centro_x_anterior is not None:
                    velocidad_inst = (x_actual - centro_x_anterior) / dt_deteccion
                    velocidad_x = 0.65 * velocidad_x + 0.35 * velocidad_inst

                centro_x_anterior = x_actual
                tiempo_anterior_deteccion = ahora

            else:
                fotogramas_perdidos += 1
                x_actual = ultimo_x_detectado

            if dt_frame > 0:
                fps_inst = 1.0 / dt_frame
                fps = fps_inst if fps == 0 else 0.85 * fps + 0.15 * fps_inst

            # ------------------------------------------------
            # MAQUINA DE ESTADOS DEL TRANSPORTADOR
            # ------------------------------------------------

            # Umbral de velocidad proporcional a la resolucion real.
            quieto = cubo is not None and abs(velocidad_x) <= UMBRAL_VELOCIDAD_PARADO_PX_S * ancho / 1920
            qr_estable = cubo is not None and bool(qr_leido) and frames_qr >= FRAMES_QR_ESTABLE
            if quieto:
                fotogramas_parado += 1
            else:
                fotogramas_parado = 0

            # Renovar permiso solo tras procesar el cuadro; el hilo no mueve por su cuenta.
            placa.renovar(t_captura)

            # El movimiento se decide por el signo del error de posicion.
            # Nunca se cambia de sentido con el motor en marcha.
            def ir_objetivo():
                nonlocal estado, sentido, motor_en_marcha, progreso_x, progreso_t, fotogramas_parado, mensaje_estado
                error = centros[indice_objetivo] - x_actual
                fotogramas_parado = 0
                if abs(error) <= tolerancia_parada:
                    estado = "ESPERANDO_PARADA"
                    mensaje_estado = f"Confirmando posicion en E{indice_objetivo+1}."
                    return
                sentido = 1 if error > 0 else -1
                comando = CMD_AVANZAR if sentido == 1 else args.retroceso
                if comando is None:
                    estado = "FALLO_BLOQUEADO"
                    mensaje_estado = "Se requiere reversa confirmada. Motor detenido."
                    return
                enviar_comando(placa, comando)
                motor_en_marcha = True
                estado = "MOVIENDO"
                progreso_x, progreso_t = x_actual, ahora
                mensaje_estado = f"{'Avanzando' if sentido == 1 else 'Retrocediendo'} hacia E{indice_objetivo+1}."

            def detener():
                nonlocal motor_en_marcha
                enviar_comando(placa, CMD_PARAR)
                motor_en_marcha = False

            def fallo(mensaje):
                nonlocal estado, mensaje_estado
                detener()
                estado = "FALLO_BLOQUEADO"
                mensaje_estado = mensaje + " Pulsa R tras revisar."

            def iniciar_descarga():
                nonlocal estado, sentido, motor_en_marcha, descarga_inicio, descarga_cerca, descarga_cola_inicio, progreso_x, progreso_t, mensaje_estado
                if len(visitadas) != NUM_ESTACIONES or borde_salida is None:
                    fallo("Descarga no autorizada.")
                    return
                sentido = 1
                descarga_inicio, descarga_cola_inicio, descarga_cerca = ahora, None, False
                progreso_x, progreso_t = x_actual, ahora
                enviar_comando(placa, CMD_AVANZAR)
                motor_en_marcha = True
                estado = "DESCARGANDO"
                mensaje_estado = "4/4: expulsando la muestra por la derecha."

            if estado == "ESPERA_INICIO":
                if borde_salida is None:
                    mensaje_estado = "Haz clic en el extremo fisico derecho de la banda (despues de E4)."
                elif qr_estable and fotogramas_parado >= FRAMES_QR_ESTABLE:
                    inicial = estacion_de_posicion(x_actual, fronteras)
                    if inicial is None or x_actual >= borde_salida - ancho * 0.035:
                        mensaje_estado = "Coloca la muestra dentro de la banda, lejos del borde de descarga."
                    elif args.retroceso is None and (inicial != 0 or x_actual > centros[0]+tolerancia_parada):
                        mensaje_estado = "Reversa no configurada: coloca la muestra antes o en E1."
                    else:
                        muestra_id = qr_leido
                        ruta = ruta_desde_estacion(inicial)
                        indice_objetivo = ruta.pop(0)
                        ir_objetivo()
                else:
                    mensaje_estado = "Esperando muestra estable" + (" en cualquier estacion." if args.retroceso else " en E1.")

            elif estado == "MOVIENDO":
                objetivo = centros[indice_objetivo]
                if qr_distinto:
                    fallo("QR distinto durante el movimiento.")
                elif cubo is None and fotogramas_perdidos >= FOTOGRAMAS_PERDIDOS_MAX:
                    detener()
                    estado = "PAUSA_SEGURIDAD"
                    inicio_pausa = ahora
                    fotogramas_parado = 0
                    mensaje_estado = "QR perdido: motor detenido. Esperando recuperar la misma muestra."
                elif cubo is not None:
                    if sentido * (objetivo - x_actual) <= offset_frenado:
                        detener()
                        estado = "ESPERANDO_PARADA"
                        fotogramas_parado = 0
                        mensaje_estado = f"Verificando parada en E{indice_objetivo+1}."
                    elif progreso_x is None or sentido * (x_actual - progreso_x) > max(2, ancho*0.003):
                        progreso_x, progreso_t = x_actual, ahora
                    elif ahora - progreso_t > TIEMPO_SIN_AVANCE_S:
                        fallo("Sin progreso hacia la estacion.")

            elif estado == "PAUSA_SEGURIDAD":
                if qr_distinto:
                    fallo("Se detecto una muestra distinta.")
                elif inicio_pausa is None or ahora - inicio_pausa > RECUPERACION_AUTO_S:
                    fallo("QR perdido demasiado tiempo.")
                elif qr_estable and qr_leido == muestra_id and fotogramas_parado >= FRAMES_QR_ESTABLE:
                    objetivo = centros[indice_objetivo]
                    if sentido * (x_actual - objetivo) > tolerancia_parada:
                        fallo("Estacion sobrepasada.")
                    else:
                        ir_objetivo()

            elif estado == "ESPERANDO_PARADA":
                if qr_distinto:
                    fallo("Muestra distinta durante la parada.")
                elif cubo is None:
                    estado = "PAUSA_SEGURIDAD"
                    inicio_pausa = ahora
                    mensaje_estado = "QR perdido con motor detenido. Esperando recuperacion."
                elif fotogramas_parado >= FRAMES_CONSECUTIVOS_PARADO:
                    objetivo = centros[indice_objetivo]
                    error_posicion = x_actual - objetivo
                    if abs(error_posicion) <= tolerancia_parada:
                        if not qr_estable or qr_leido != muestra_id:
                            mensaje_estado = "Motor detenido: esperando lectura del mismo QR."
                        else:
                            estacion = f"E{indice_objetivo + 1}"
                            registrar_visita(estacion, cubo, x_actual, objetivo, resolucion, recorrido)
                            visitadas.append(estacion)
                            print(f"[OK] {estacion} registrada: QR={muestra_id}, error={error_posicion:+d}px")
                            if not ruta:
                                indice_objetivo = NUM_ESTACIONES
                                iniciar_descarga()
                            else:
                                indice_objetivo = ruta.pop(0)
                                ir_objetivo()
                    else:
                        fallo(f"Parada fuera del objetivo ({error_posicion:+d}px).")

            elif estado == "DESCARGANDO":
                # Solo se permite la desaparicion esperada despues de verificar
                # que EL MISMO QR llego junto al extremo fisico de descarga.
                if qr_distinto:
                    fallo("Otra muestra detectada durante la descarga.")
                elif ahora - descarga_inicio >= TIEMPO_MAX_DESCARGA_S:
                    fallo("Tiempo maximo de descarga superado.")
                elif cubo is None:
                    if descarga_cerca:
                        descarga_cola_inicio = ahora
                        estado = "COLA_DESCARGA"
                        mensaje_estado = "QR desaparecio junto al borde: breve avance final."
                    else:
                        fallo("QR perdido antes del borde de descarga.")
                else:
                    margen = max(0.015 * ancho, 0.5 * cubo["caja"][2])
                    if qr_leido == muestra_id:
                        descarga_cerca = x_actual >= borde_salida - margen
                    elif x_actual < borde_salida - margen:
                        descarga_cerca = False
                    if x_actual > progreso_x + max(2, ancho*0.003):
                        progreso_x, progreso_t = x_actual, ahora
                    elif ahora - progreso_t > TIEMPO_SIN_AVANCE_S:
                        fallo("Muestra atascada durante descarga.")

            elif estado == "COLA_DESCARGA":
                if qr_distinto:
                    fallo("Otra muestra detectada durante la descarga.")
                elif qr_visible:
                    # Una perdida momentanea no equivale a una expulsion.
                    fallo("QR reaparecio durante el avance final.")
                elif (ahora - descarga_cola_inicio >= TIEMPO_COLA_DESCARGA_S
                        or ahora - descarga_inicio >= TIEMPO_MAX_DESCARGA_S):
                    detener()
                    estado = "FINALIZADO"
                    retiro_desde = ahora
                    descarga_espera_inicio = ahora
                    mensaje_estado = "Motor detenido: confirmando ausencia de QR."

            elif estado == "FINALIZADO":
                if qr_visible:
                    fallo("QR visible tras descarga: verifica la salida.")
                elif ahora - descarga_espera_inicio > TIEMPO_MAX_ESPERA_VACIA_S:
                    fallo("No se pudo confirmar el fin de descarga.")
                elif ahora - retiro_desde >= TIEMPO_RETIRO_S:
                    print("[OK] 4/4 y QR ausente tras descarga. Lista para otra muestra.")
                    estado = "ESPERA_INICIO"
                    indice_objetivo = 0
                    visitadas.clear()
                    ruta.clear()
                    recorrido = uuid.uuid4().hex[:12]
                    muestra_id = None
                    qr_candidato, frames_qr = None, 0
                    centro_x_anterior, tiempo_anterior_deteccion = None, None
                    velocidad_x, fotogramas_parado = 0.0, 0
                    retiro_desde = None
                    mensaje_estado = "Lista para la siguiente muestra."

            # ------------------------------------------------
            # DIBUJO DE LA IMAGEN
            # ------------------------------------------------

            dibujar_estaciones(
                frame,
                fronteras,
                centros,
                visitadas,
                indice_objetivo
            )

            if borde_salida is not None:
                dibujar_linea_vertical(frame, borde_salida, (0, 140, 255), 3)
                texto(frame, "SALIDA", (max(10, borde_salida-100), 80), 0.65, (0, 140, 255))

            if cubo is not None:
                cv2.polylines(
                    frame,
                    [cubo["poligono"]],
                    True,
                    (0, 255, 0),
                    3
                )
                cv2.circle(
                    frame,
                    centro_suavizado,
                    8,
                    (0, 0, 255),
                    -1
                )

                x, y, w, h = cubo["caja"]
                etiqueta = "QR DETECTADO"
                if cubo.get("texto"):
                    etiqueta += f": {cubo['texto'][:24]}"

                texto(
                    frame,
                    etiqueta,
                    (max(10, x), max(28, y - 12)),
                    0.65,
                    (0, 255, 0),
                    2
                )
            else:
                texto(
                    frame,
                    "QR NO DETECTADO",
                    (12, 35),
                    0.7,
                    (0, 165, 255),
                    2
                )

            objetivo_texto = (
                f"E{indice_objetivo + 1}"
                if indice_objetivo < NUM_ESTACIONES
                else "NINGUNO"
            )

            color_motor = (0, 220, 0) if motor_en_marcha else (0, 165, 255)
            texto(frame, f"ESTADO: {estado}", (12, alto - 100), 0.65, (255, 255, 255), 2)
            texto(frame, f"MOTOR: {('AVANZANDO' if sentido == 1 else 'RETROCEDIENDO') if motor_en_marcha else 'DETENIDO'}", (12, alto - 72), 0.65, color_motor, 2)
            texto(frame, f"OBJETIVO: {objetivo_texto} | VISITADAS: {len(visitadas)}/4", (12, alto - 44), 0.65, (255, 255, 255), 2)
            texto(frame, f"FPS: {fps:.1f} | {ancho}x{alto} | COM: {puerto}", (12, alto - 16), 0.55, (220, 220, 220), 1)

            # Mensaje de estado sobre una franja semitransparente.
            overlay = frame.copy()
            cv2.rectangle(
                overlay,
                (0, 0),
                (ancho, 58),
                (25, 25, 25),
                -1
            )
            cv2.addWeighted(overlay, 0.58, frame, 0.42, 0, frame)
            texto(frame, mensaje_estado[:130], (12, 40), 0.62, (255, 255, 255), 2)

            cv2.imshow(VENTANA, frame)
            tecla = cv2.waitKey(1) & 0xFF

            # ------------------------------------------------
            # TECLAS DEL OPERADOR
            # ------------------------------------------------

            if tecla in (ord("q"), ord("Q"), 27):
                enviar_comando(placa, CMD_PARAR)
                motor_en_marcha = False
                break

            elif tecla in (ord("p"), ord("P")) and estado != "PAUSA_MANUAL":
                modo_pausa = estado
                enviar_comando(placa, CMD_PARAR)
                motor_en_marcha = False
                estado = "PAUSA_MANUAL"
                fotogramas_parado = 0
                mensaje_estado = "Pausa manual. ESPACIO para reanudar, Q para salir."

            elif tecla == 32 and estado == "PAUSA_MANUAL":
                if muestra_id is None:
                    estado = "ESPERA_INICIO"
                elif indice_objetivo >= NUM_ESTACIONES or modo_pausa == "FALLO_BLOQUEADO":
                    estado = "FALLO_BLOQUEADO"
                    mensaje_estado = "Descarga o fallo interrumpido: revisa la banda antes de reiniciar."
                    continue
                else:
                    estado = "PAUSA_SEGURIDAD"
                    inicio_pausa = ahora
                mensaje_estado = "Reanudacion solicitada. Verificando QR y posicion."

            elif tecla in (ord("r"), ord("R")):
                enviar_comando(placa, CMD_PARAR)
                motor_en_marcha = False
                estado = "ESPERA_INICIO"
                indice_objetivo = 0
                visitadas.clear()
                ruta.clear()
                recorrido = uuid.uuid4().hex[:12]
                muestra_id = None
                qr_candidato, frames_qr = None, 0
                centro_suavizado = None
                centro_x_anterior = None
                tiempo_anterior_deteccion = None
                tiempo_anterior_frame = time.perf_counter()
                velocidad_x = 0.0
                fotogramas_perdidos = 0
                fotogramas_parado = 0
                mensaje_estado = "Reinicio. Esperando una muestra estable."

    except KeyboardInterrupt:
        print("\n[INFO] Interrupcion del operador.")

    except Exception as exc:
        print(f"\n[ERROR] {exc}")

    finally:
        # Intentar detener el motor antes de cerrar recursos.
        if placa is not None:
            try:
                enviar_comando(placa, CMD_PARAR)
            except Exception:
                pass

        if camara is not None:
            camara.release()

        cv2.destroyAllWindows()

        if placa is not None:
            try:
                placa.close()
            except Exception:
                pass

        print("\n[INFO] Recursos cerrados. Se envio orden de parada cuando fue posible.")
        if ARCHIVO_REGISTRO.exists():
            print(f"[INFO] Registro CSV: {ARCHIVO_REGISTRO}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        pausar_con_error(str(error))
        sys.exit(1)
