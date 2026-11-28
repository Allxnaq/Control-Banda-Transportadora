import csv
import hashlib
import os
import re
import time
import uuid

from collections import deque
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import serial

from openpyxl import Workbook, load_workbook

try:
    import zxingcpp
except ImportError:
    zxingcpp = None


# ============================================================
# 1. CONFIGURACION GENERAL
# ============================================================

BASE = Path(__file__).resolve().parent

ROOT = BASE.parent.parent
CAL = ROOT / "results" / "calibracion_banda.npz"
EXCEL = ROOT / "results" / "registro_por_QR.xlsx"

COM = "COM3"
CAM = 1

KP = 0.5
TOL = 0.8
LARGO = 54.0

PWM_MIN = 217
PWM_MAX = 255

EDAD_MAX = 0.14

VENTANA = "Control P - Banda automatica"


# ============================================================
# 2. CONTROLADOR PROPORCIONAL
# ============================================================

def duty_p(error, sin_avance):

    if abs(error) <= TOL:
        return 0

    d = PWM_MIN + round(
        38 * KP * (abs(error) - TOL) / 2.6
    )

    piso = min(
        243,
        PWM_MIN + 13 * int(sin_avance / 0.65)
    )

    return (
        (1 if error > 0 else -1)
        * min(PWM_MAX, max(piso, d))
    )


# ============================================================
# 3. COMUNICACION CON ESP32
# ============================================================

class Motor:

    def __init__(self):

        self.s = serial.Serial(
            COM,
            115200,
            timeout=0.015,
            write_timeout=0.05
        )

        self.d = 0
        self.seq = 0
        self.t = 0.0
        self.buf = b""

        try:

            time.sleep(2)

            self.s.reset_input_buffer()

            self.hello()
            self.orden(0)

            self.s.write(b"S\n")

        except BaseException:

            self.close()
            raise

    def esperar(self, prefijo):

        fin = time.perf_counter() + 0.075

        while time.perf_counter() < fin:

            self.buf += self.s.read(
                self.s.in_waiting or 1
            )

            while b"\n" in self.buf:

                linea, self.buf = self.buf.split(
                    b"\n", 1
                )

                if linea.strip().startswith(prefijo):
                    return

        raise RuntimeError(
            "ESP32 sin confirmacion. Motor detenido."
        )

    def hello(self):

        self.s.write(b"HELLO\n")

        self.esperar(b"BANDA_PWM_V1")

    def orden(self, d):

        self.seq += 1

        self.s.write(
            f"P,{self.seq},{d}\n".encode("ascii")
        )

        self.esperar(
            f"ACK,{self.seq},{d},".encode("ascii")
        )

        self.d = d
        self.t = time.perf_counter()

    def parar(self):

        if self.d:
            self.s.write(b"S\n")

        self.d = 0

    def mover(self, d, captura):

        if not d:

            self.parar()
            return False

        if time.perf_counter() - captura > EDAD_MAX:

            self.parar()
            return False

        # Detener antes de invertir el sentido.

        if self.d and ((d > 0) != (self.d > 0)):

            self.parar()
            return False

        if self.d and time.perf_counter() - self.t > EDAD_MAX:

            self.parar()
            return False

        if not self.d:
            self.hello()

        if time.perf_counter() - captura > EDAD_MAX:

            self.parar()
            return False

        # Renovar el watchdog con cada cuadro reciente.

        self.orden(d)

        return True

    def close(self):

        try:

            self.s.write(b"S\n")

        finally:

            self.s.close()


# ============================================================
# 4. CONFIGURACION DE WEBCAM
# ============================================================

def abrir_camara():

    for backend in (
        cv2.CAP_DSHOW,
        cv2.CAP_MSMF
    ):

        for formato in ("MJPG", "YUY2"):

            cap = cv2.VideoCapture(CAM, backend)

            if cap.isOpened():

                cap.set(
                    cv2.CAP_PROP_FOURCC,
                    cv2.VideoWriter_fourcc(*formato)
                )

                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_FPS, 30)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)

                ok, frame = cap.read()

                if ok and frame.shape[:2] == (480, 640):
                    return cap

            cap.release()

    raise RuntimeError(
        "No se pudo abrir la webcam 1 a 640x480."
    )


# ============================================================
# 5. DETECCION GEOMETRICA
# NO DECODIFICA EL QR DURANTE EL MOVIMIENTO
# ============================================================

def localizar(frame, det, y0, y1):

    gris = cv2.cvtColor(
        frame[y0:y1],
        cv2.COLOR_BGR2GRAY
    )

    for img in (
        gris,
        cv2.equalizeHist(gris)
    ):

        try:

            ok, p = det.detect(img)

        except cv2.error:

            continue

        if not ok or p is None:
            continue

        p = np.asarray(
            p,
            np.float32
        ).reshape(-1, 2).copy()

        if len(p) != 4:
            continue

        if not np.isfinite(p).all():
            continue

        p[:, 1] += y0

        pol = np.round(p).astype(
            np.int32
        ).reshape(-1, 1, 2)

        x, y, w, h = cv2.boundingRect(pol)

        if (
            cv2.isContourConvex(pol)
            and 250 <= cv2.contourArea(pol) <= 76800
            and h > 0
            and 0.45 <= w / h <= 2.2
            and x > 0
            and x + w < 640
            and y > y0
            and y + h < y1
        ):

            return (
                float(p[:, 0].mean()),
                pol,
                (x, y, w, h)
            )

    return None


# ============================================================
# 6. LECTURA DEL QR
# SOLO CUANDO LA CAJA ESTA DETENIDA EN UNA ESTACION
# ============================================================

def leer_qr(frame, det, marca):

    x, y, w, h = marca[2]

    m = max(
        8,
        round(max(w, h) * 0.25)
    )

    img = frame[
        max(0, y-m):y+h+m,
        max(0, x-m):x+w+m
    ]

    if zxingcpp is not None:

        try:

            codigos = zxingcpp.read_barcodes(
                img,
                formats=zxingcpp.BarcodeFormat.QRCode
            )

            if len(codigos) > 1:
                return ""

            if len(codigos) == 1 and codigos[0].text:

                return codigos[0].text

        except RuntimeError:

            pass

    borde = cv2.copyMakeBorder(
        img,
        12, 12, 12, 12,
        cv2.BORDER_CONSTANT,
        value=(255, 255, 255)
    )

    for imagen in (img, borde):

        try:

            qr, _, _ = det.detectAndDecode(imagen)

            if qr:
                return qr

        except cv2.error:

            pass

    return ""


# ============================================================
# 7. REGISTRO EXCEL
# UNA PESTANA POR CADA QR DIFERENTE
# ============================================================

def guardar_excel(
    qr,
    recorrido,
    inicio,
    visitas,
    estado,
    final=False
):

    nuevo = not EXCEL.exists()

    wb = (
        Workbook()
        if nuevo
        else load_workbook(EXCEL)
    )

    tmp = BASE / ".registro_temporal.xlsx"

    try:

        if nuevo:
            wb.remove(wb.active)

        if re.fullmatch(r"[0-9]{1,28}", qr):

            nombre = "QR_" + qr

        else:

            nombre = (
                "QR_"
                + re.sub(
                    r"[^A-Za-z0-9_-]",
                    "_",
                    qr
                )[:15]
                + "_"
                + hashlib.sha256(
                    qr.encode()
                ).hexdigest()[:10]
            )

        if nombre not in wb.sheetnames:

            ws = wb.create_sheet(nombre)

            ws.append([
                "QR",
                "Recorrido",
                "Inicio",
                "E1",
                "E2",
                "E3",
                "E4",
                "Secuencia",
                "Estado",
                "Fin"
            ])

            ws.freeze_panes = "C2"

            for col in "CDEFGJ":

                ws.column_dimensions[col].width = 23

            ws.column_dimensions["H"].width = 28
            ws.column_dimensions["I"].width = 48

        else:

            ws = wb[nombre]

        fila = next(
            (
                i for i in range(2, ws.max_row+1)
                if ws.cell(i, 2).value == recorrido
            ),
            ws.max_row + 1
        )

        datos = [
            qr,
            recorrido,
            inicio,
            *[
                visitas.get(f"E{i}")
                for i in range(1, 5)
            ],
            " -> ".join(visitas),
            estado,
            datetime.now() if final else None
        ]

        for i, v in enumerate(datos, 1):

            c = ws.cell(fila, i)
            c.value = v

            if isinstance(v, str):
                c.data_type = "s"

            if isinstance(v, datetime):

                c.number_format = (
                    "dd/mm/yyyy hh:mm:ss"
                )

        wb.save(tmp)

        os.replace(tmp, EXCEL)

    finally:

        wb.close()


# ============================================================
# 8. CALIBRACION PERMANENTE
# ============================================================

def calibracion_valida(p):

    return (
        p.shape == (3, 2)
        and 0 <= p[0, 0] < p[1, 0] < p[2, 0] < 624
        and p[1, 0] - p[0, 0] >= 224
        and p[2, 0] - p[1, 0] >= 3
        and np.all(
            (p[:, 1] >= 0)
            & (p[:, 1] < 480)
        )
    )


def calibrar(cap, det):

    # Si ya existe calibracion, utilizarla.

    if CAL.exists():

        with np.load(
            CAL,
            allow_pickle=False
        ) as c:

            p = c["pts"]
            fondo = c["fondo"]

        if (
            not calibracion_valida(p)
            or fondo.shape != (480, 640)
        ):

            raise RuntimeError(
                "Calibracion incompatible: revisar antes de mover."
            )

        print("[OK] Calibracion recuperada.")

        return p, fondo

    # Solo se ejecuta si no existe calibracion.

    pts = []

    def clic(ev, x, y, flags, param):

        if (
            ev == cv2.EVENT_LBUTTONDOWN
            and len(pts) < 3
        ):

            pts.append((x, y))

    cv2.setMouseCallback(VENTANA, clic)

    mensajes = [
        "Clic centro izquierdo",
        "Clic centro derecho",
        "Clic borde salida",
        "Retira la caja y pulsa ESPACIO"
    ]

    while True:

        ok, frame = cap.read()

        if not ok:

            raise RuntimeError(
                "Camara sin imagen."
            )

        vista = frame.copy()

        for p in pts:

            cv2.circle(
                vista,
                p,
                4,
                (0, 255, 255),
                -1
            )

        cv2.putText(
            vista,
            mensajes[len(pts)],
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 255),
            2
        )

        cv2.imshow(VENTANA, vista)

        k = cv2.waitKey(1) & 255

        if (
            k in (27, ord("q"), ord("Q"))
            or cv2.getWindowProperty(
                VENTANA,
                cv2.WND_PROP_VISIBLE
            ) < 1
        ):

            raise KeyboardInterrupt

        if len(pts) == 3:

            p = np.array(pts)

            if not calibracion_valida(p):

                print(
                    "Puntos invalidos: repite los tres clics."
                )

                pts.clear()

            elif k == 32:

                if localizar(frame, det, 0, 480) is not None:

                    print("Retira la caja.")
                    continue

                fondo = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2GRAY
                )

                np.savez_compressed(
                    CAL,
                    pts=p,
                    fondo=fondo
                )

                print("[OK] Calibracion guardada.")

                return p, fondo


# ============================================================
# 9. VERIFICACION DE BANDA VACIA
# ============================================================

def banda_vacia(frame, fondo, roi, escala):

    x0, y0, y1 = roi

    g = cv2.cvtColor(
        frame[y0:y1, x0:],
        cv2.COLOR_BGR2GRAY
    )

    g = cv2.GaussianBlur(g, (5, 5), 0)

    diferencia = (
        g.astype(np.float32)
        - fondo.astype(np.float32)
    )

    ajuste = float(np.median(diferencia))

    # Compensar cambios generales de iluminacion.
    if (
        abs(ajuste) <= 20
        and np.mean(
            np.abs(diferencia-ajuste) <= 5
        ) >= 0.70
    ):
        diferencia -= ajuste

    mascara = (
        np.abs(diferencia) >= 25
    ).astype(np.uint8)

    mascara = cv2.morphologyEx(
        mascara,
        cv2.MORPH_OPEN,
        np.ones((3, 3), np.uint8)
    )

    # Ignorar cambios pequenos del fondo.
    # Buscar regiones del tamano de una caja.
    ancho = max(5, round(4/escala))

    columnas = mascara.sum(
        axis=0,
        dtype=np.int32
    )

    acumulado = np.convolve(
        columnas,
        np.ones(ancho, dtype=np.int32),
        mode="same"
    )

    limite = max(
        60,
        round(0.12*ancho*mascara.shape[0])
    )

    return bool(np.max(acumulado) < limite)


def main():

    cap = None
    motor = None

    try:

        motor = Motor()

        cap = abrir_camara()

        det = cv2.QRCodeDetector()

        det.setEpsX(0.2)
        det.setEpsY(0.2)

        cv2.namedWindow(
            VENTANA,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            VENTANA,
            1200,
            800
        )

        pts, fondo = calibrar(cap, det)

        a, b, salida = pts[:, 0].astype(float)

        escala = LARGO / (b-a)

        centros = [
            a + (b-a) * (i+0.5) / 4
            for i in range(4)
        ]

        margen = max(
            480 * 0.18,
            7 / escala
        )

        y0 = max(
            0,
            round(min(pts[:2, 1]) - margen)
        )

        y1 = min(
            480,
            round(max(pts[:2, 1]) + margen)
        )

        # Quinta estacion: parada segura antes del borde.
        salida_obj = min(
            b - TOL/escala,
            salida - 4.0/escala
        )

        TIEMPO_PAUSA_SALIDA = 2.0
        TIEMPO_EXPULSION = 1.5

        esperar_ausencia = False

        fase = "ESPERA"

        ruta = []
        visitas = {}

        qr = None
        recorrido = None
        inicio = None

        hist = deque(maxlen=8)

        candidato = ""
        lecturas = 0

        destino = "MOVER"
        pendiente = None

        ultimo = None
        vacia_t = None

        desc_t = 0.0
        cola_t = 0.0
        parada_t = 0.0

        cerca = False

        progreso = None

        sin_avance = 0.0
        tiempo_mov = 0.0

        t0 = time.perf_counter()
        anterior = t0

        reintento = 0.0

        logpath = BASE / (
            "control_P_"
            + datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )
            + ".csv"
        )

        print("[OK] Sistema automatico iniciado.")
        print("[OK] Esperando muestra.")
        print("[INFO] Q o ESC para detener y salir.")

        with logpath.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as f:

            log = csv.writer(
                f,
                delimiter=";"
            )

            log.writerow([
                "t_s",
                "recorrido",
                "QR",
                "estado",
                "x_cm",
                "referencia_cm",
                "duty",
                "valido"
            ])

            # ================================================
            # BUCLE DE CONTROL AUTOMATICO
            # ================================================

            while True:

                ok, frame = cap.read()

                captura = time.perf_counter()

                if not ok or frame is None:

                    motor.parar()

                    raise RuntimeError(
                        "Camara desconectada."
                    )

                marca = (
                    None
                    if fase == "EXPULSAR"
                    else localizar(frame, det, y0, y1)
                )

                ahora = time.perf_counter()

                dt = min(
                    0.15,
                    ahora-anterior
                )

                anterior = ahora

                x = (
                    marca[0]
                    if marca is not None
                    else None
                )

                # Rechazar cambios demasiado bruscos.
                # Una perturbacion provoca una pausa,
                # pero no elimina las estaciones visitadas.

                if (
                    motor.d
                    and fase in ("MOVER", "DESCARGA")
                    and x is not None
                    and ultimo is not None
                    and abs(x-ultimo)*escala > 2.5
                ):

                    x = None
                    marca = None

                if x is None:

                    hist.clear()

                else:

                    hist.append(x)
                    ultimo = x

                quieto = (
                    len(hist) == 8
                    and (
                        max(hist)-min(hist)
                    )*escala <= 0.4
                )

                seguro = (
                    x is not None
                    and a <= x <= b
                )

                reciente = (
                    ahora-captura <= EDAD_MAX
                )

                # La ausencia de marca solo permite preparar
                # la siguiente muestra. No confirma la caida.

                if (
                    fase == "ESPERA"
                    and esperar_ausencia
                    and x is None
                    and reciente
                ):
                    if vacia_t is None:
                        vacia_t = ahora
                else:
                    vacia_t = None

                libre = (
                    vacia_t is not None
                    and ahora-vacia_t >= 0.6
                )

                # Solo contabilizar tiempo de movimiento.
                # Las pausas de vision no consumen el
                # tiempo disponible para llegar al objetivo.

                if fase == "MOVER" and motor.d:

                    tiempo_mov += dt
                    sin_avance += dt

                elif fase in (
                    "DESCARGA",
                    "COLA"
                ) and motor.d:

                    desc_t += dt
                    sin_avance += dt

                if motor.d and (
                    not reciente
                    or ahora-motor.t > EDAD_MAX
                ):

                    motor.parar()

                    if fase == "EXPULSAR":
                        fase = "ATASCO"
                    else:
                        destino = (
                            "DESCARGA"
                            if fase == "DESCARGA"
                            else "MOVER"
                        )

                        fase = "RECUPERAR"

                    hist.clear()

                if fase == "ESPERA":

                    motor.parar()

                    if esperar_ausencia:

                        if libre:
                            esperar_ausencia = False
                            hist.clear()

                    elif seguro and quieto and reciente:

                        i = min(
                            3,
                            int(4*(x-a)/(b-a))
                        )

                        ruta = [i] + [
                            j for j in range(4)
                            if j != i
                        ]

                        qr = None
                        visitas = {}

                        recorrido = uuid.uuid4().hex[:12]
                        inicio = datetime.now()

                        candidato = ""
                        lecturas = 0

                        sin_avance = 0.0
                        tiempo_mov = 0.0
                        desc_t = 0.0

                        progreso = None
                        cerca = False

                        fase = "MOVER"

                elif fase == "MOVER":

                    if not seguro or not reciente:

                        motor.parar()

                        destino = "MOVER"
                        fase = "RECUPERAR"

                        hist.clear()

                    else:

                        error = (
                            centros[ruta[0]]-x
                        )*escala

                        if (
                            progreso is None
                            or abs(error) < progreso-0.2
                        ):

                            progreso = abs(error)
                            sin_avance = 0.0

                        if (
                            abs(error) <= TOL
                            or (
                                motor.d
                                and (
                                    motor.d > 0
                                ) != (error > 0)
                            )
                        ):

                            motor.parar()

                            fase = "LEER"

                            parada_t = ahora

                            hist.clear()

                            candidato = ""
                            lecturas = 0

                        elif (
                            tiempo_mov > 20
                            or sin_avance > 4
                        ):

                            motor.parar()

                            fase = "ATASCO"

                        elif not motor.mover(
                            duty_p(error, sin_avance),
                            captura
                        ):

                            destino = "MOVER"

                            fase = "RECUPERAR"

                            hist.clear()

                # ============================================
                # ESTADO 3: RECUPERACION AUTOMATICA
                #
                # No hay limite de 5 segundos.
                # No exige presionar R.
                # No pierde la ruta ni las visitas.
                # ============================================

                elif fase == "RECUPERAR":

                    motor.parar()

                    if quieto and reciente and seguro:

                        fase = destino

                        progreso = None
                        sin_avance = 0.0

                elif fase == "LEER":

                    motor.parar()

                    if not seguro:

                        destino = "MOVER"

                        fase = "RECUPERAR"

                        hist.clear()

                        candidato = ""
                        lecturas = 0

                    elif (
                        quieto
                        and reciente
                        and ahora-parada_t >= 0.25
                    ):

                        # Si una perturbacion movio la caja,
                        # regresar automaticamente al objetivo.

                        if abs(
                            x-centros[ruta[0]]
                        )*escala > TOL:

                            fase = "MOVER"

                            candidato = ""
                            lecturas = 0

                        else:

                            leido = leer_qr(
                                frame,
                                det,
                                marca
                            )

                            lecturas = (
                                lecturas+1
                                if leido and leido == candidato
                                else int(bool(leido))
                            )

                            candidato = leido

                            # Dos lecturas nuevas coincidentes.

                            if lecturas >= 2:

                                # Nunca mezclar dos QR.

                                if (
                                    qr is not None
                                    and leido != qr
                                ):

                                    pendiente = (
                                        "INCOMPLETO - QR CAMBIO",
                                        "ESPERA",
                                        True
                                    )

                                else:

                                    qr = leido

                                    estacion = (
                                        f"E{ruta.pop(0)+1}"
                                    )

                                    visitas[estacion] = (
                                        datetime.now()
                                    )

                                    print(
                                        estacion,
                                        "registrada:",
                                        qr
                                    )

                                    pendiente = (
                                        (
                                            "EN PROCESO",
                                            "MOVER",
                                            False
                                        )
                                        if ruta
                                        else (
                                            "4/4 - DESCARGA PENDIENTE",
                                            "DESCARGA",
                                            False
                                        )
                                    )

                                fase = "GUARDAR"

                                reintento = 0.0

                    else:

                        candidato = ""
                        lecturas = 0

                # ============================================
                # ESTADO 5: REGISTRAR EN EXCEL
                # ============================================

                elif fase == "GUARDAR":

                    motor.parar()

                    if ahora >= reintento:

                        try:

                            guardar_excel(
                                qr,
                                recorrido,
                                inicio,
                                visitas,
                                pendiente[0],
                                pendiente[2]
                            )

                        except PermissionError:

                            reintento = ahora + 1
                            print("Excel ocupado. Reintentando automaticamente.")

                        else:

                            fase = pendiente[1]
                            pendiente = None

                            hist.clear()
                            candidato = ""
                            lecturas = 0

                            sin_avance = 0.0
                            tiempo_mov = 0.0
                            progreso = None

                            if fase == "ESPERA":

                                print("[OK] Recorrido guardado:", qr)
                                print("[OK] Esperando una nueva muestra.")

                                # Limpiar TODAS las variables de la caja anterior.
                                qr = None
                                recorrido = None
                                inicio = None

                                ruta = []
                                visitas = {}

                                ultimo = None
                                cerca = False

                                vacia_t = None
                                desc_t = 0.0
                                cola_t = 0.0
                                parada_t = 0.0

                                destino = "MOVER"
                                reintento = 0.0

                            else:

                                if fase == "DESCARGA":

                                    desc_t = 0.0
                                    cerca = False
                                    progreso = x

                                destino = fase
                                fase = "RECUPERAR"

                elif fase == "DESCARGA":

                    # Solo se autoriza la quinta estacion
                    # si las cuatro anteriores estan registradas.

                    if len(visitas) != 4:

                        motor.parar()
                        fase = "ATASCO"

                    elif not seguro or not reciente:

                        motor.parar()

                        destino = "DESCARGA"
                        fase = "RECUPERAR"

                        hist.clear()

                    elif desc_t > 8 or sin_avance > 4:

                        motor.parar()
                        fase = "ATASCO"

                    else:

                        error_salida = (
                            salida_obj-x
                        )*escala

                        if (
                            progreso is None
                            or abs(error_salida) < progreso-0.2
                        ):

                            progreso = abs(error_salida)
                            sin_avance = 0.0

                        if abs(error_salida) <= TOL:

                            motor.parar()

                            fase = "PAUSA_SALIDA"
                            parada_t = ahora

                            hist.clear()

                        elif (
                            motor.d
                            and (motor.d > 0) != (error_salida > 0)
                        ):

                            motor.parar()

                            destino = "DESCARGA"
                            fase = "RECUPERAR"

                            hist.clear()

                        elif not motor.mover(
                            duty_p(error_salida, sin_avance),
                            captura
                        ):

                            destino = "DESCARGA"
                            fase = "RECUPERAR"

                            hist.clear()

                # ==========================================
                # QUINTA ESTACION: PAUSA DE DOS SEGUNDOS
                # ==========================================

                elif fase == "PAUSA_SALIDA":

                    motor.parar()

                    if not seguro or not reciente:

                        destino = "DESCARGA"
                        fase = "RECUPERAR"

                        hist.clear()

                    elif abs(x-salida_obj)*escala > TOL:

                        fase = "DESCARGA"
                        progreso = None

                    elif not quieto:

                        parada_t = ahora

                    elif ahora-parada_t >= TIEMPO_PAUSA_SALIDA:

                        if len(visitas) == 4:

                            cola_t = time.perf_counter()

                            if motor.mover(PWM_MAX, captura):

                                fase = "EXPULSAR"

                            else:

                                fase = "ATASCO"

                        else:

                            fase = "ATASCO"

                # ==========================================
                # EXPULSION TEMPORIZADA
                # No depende de leer el QR ni del fondo.
                # ==========================================

                elif fase == "EXPULSAR":

                    if ahora-cola_t >= TIEMPO_EXPULSION:

                        motor.parar()

                        pendiente = (
                            "4/4 - DESCARGA TEMPORIZADA",
                            "ESPERA",
                            True
                        )

                        esperar_ausencia = True

                        fase = "GUARDAR"
                        reintento = 0.0

                        print("[OK] Descarga temporizada terminada.")
                        print("[OK] Preparando siguiente muestra.")

                    elif not reciente:

                        motor.parar()
                        fase = "ATASCO"

                    elif not motor.mover(PWM_MAX, captura):

                        motor.parar()
                        fase = "ATASCO"

                # ==========================================
                # PARADA POR FALLO REAL
                # ==========================================

                elif fase == "ATASCO":

                    motor.parar()

                log.writerow([

                    round(ahora-t0, 4),

                    recorrido,

                    qr,

                    fase,

                    (x-a)*escala
                    if x is not None
                    else "",

                    (centros[ruta[0]]-a)*escala
                    if ruta
                    else "",

                    motor.d,

                    int(x is not None)

                ])

                # ============================================
                # INTERFAZ VISUAL
                # ============================================

                vista = frame.copy()

                for i, c in enumerate(centros):

                    c = round(c)

                    if f"E{i+1}" in visitas:

                        color = (0, 220, 0)

                    elif ruta and ruta[0] == i:

                        color = (0, 220, 255)

                    else:

                        color = (180, 180, 180)

                    for yy in range(0, 480, 24):

                        cv2.line(
                            vista,
                            (c, yy),
                            (c, min(479, yy+14)),
                            color,
                            2
                        )

                    cv2.putText(
                        vista,
                        f"E{i+1}",
                        (c-12, 55),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        color,
                        2
                    )

                # Divisiones entre estaciones.

                for i in range(5):

                    c = round(
                        a+(b-a)*i/4
                    )

                    cv2.line(
                        vista,
                        (c, 0),
                        (c, 479),
                        (255, 0, 255),
                        1
                    )

                # Borde fisico de descarga.

                cv2.line(
                    vista,
                    (round(salida_obj), 0),
                    (round(salida_obj), 479),
                    (0, 140, 255),
                    2
                )

                # Contorno y centro del marcador.

                if marca is not None:

                    cv2.polylines(
                        vista,
                        [marca[1]],
                        True,
                        (0, 255, 0),
                        2
                    )

                    centro = tuple(
                        np.mean(
                            marca[1].reshape(-1, 2),
                            axis=0
                        ).astype(int)
                    )

                    cv2.circle(
                        vista,
                        centro,
                        4,
                        (0, 0, 255),
                        -1
                    )

                mensaje = {

                    "RECUPERAR":
                        "Esperando vision; conserva recorrido",

                    "LEER":
                        "Motor parado: leyendo QR",

                    "ATASCO":
                        "Motor parado: atasco o limite",

                    "GUARDAR":
                        "Guardando Excel"

                }.get(fase, fase)

                if fase == "ESPERA":
                    mensaje = "LISTO: esperando nueva caja"

                elif fase == "CONFIRMAR":
                    mensaje = "Verificando salida y banda vacia"

                elif fase == "ATASCO":
                    mensaje = "Motor detenido: salida no confirmada"

                if fase == "DESCARGA":
                    mensaje = "4/4 - Avanzando hacia SALIDA"

                elif fase == "PAUSA_SALIDA":
                    mensaje = "SALIDA - Pausa de 2 segundos"

                elif fase == "EXPULSAR":
                    mensaje = "Expulsando muestra"

                elif fase == "ESPERA":
                    mensaje = (
                        "Preparando siguiente muestra"
                        if esperar_ausencia
                        else "LISTO: esperando nueva caja"
                    )

                elif fase == "ATASCO":
                    mensaje = "Parada de seguridad: revisar banda"

                cv2.putText(
                    vista,
                    mensaje,
                    (8, 23),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.52,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    vista,
                    f'QR: {qr or "-"} | '
                    f'{len(visitas)}/4 | '
                    f'PWM {abs(motor.d)*100/255:.0f}%',
                    (8, 465),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.52,
                    (255, 255, 255),
                    2
                )

                cv2.imshow(
                    VENTANA,
                    vista
                )

                # Q y ESC son las unicas teclas de salida.
                # No existe reinicio manual mediante R.

                if (
                    cv2.waitKey(1) & 255
                    in (27, ord("q"), ord("Q"))
                    or cv2.getWindowProperty(
                        VENTANA,
                        cv2.WND_PROP_VISIBLE
                    ) < 1
                ):

                    break

    finally:

        if motor is not None:

            try:

                motor.close()

            except Exception as e:

                print(
                    "Error al cerrar motor:",
                    e
                )

        if cap is not None:

            cap.release()

        cv2.destroyAllWindows()


# ============================================================
# 11. EJECUCION
# ============================================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print("Sistema detenido.")

    except Exception as e:

        print("[ERROR]", e)