"""Prueba supervisada de PWM de IdeaBoard. Mantiene watchdog y verifica ACK."""
import time
import serial
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "python"))

PORT = 'COM3'
DURACION = 3.0  # segundos por prueba; banda vacia

def enviar(p, texto):
    p.write((texto + '\n').encode('ascii'))
    p.flush()

def detener(p):
    enviar(p, 'S')

def prueba(p, porcentaje):
    duty = round(255 * porcentaje / 100)
    try:
        detener(p)
        p.reset_input_buffer()
        enviar(p, 'HELLO')
        if p.readline().decode('ascii', errors='replace').strip() != 'BANDA_PWM_V1':
            raise RuntimeError('El ESP32 no confirmo HELLO. Motor detenido.')
        inicio = time.perf_counter()
        seq = 0
        while time.perf_counter() - inicio < DURACION:
            t = time.perf_counter()
            seq += 1
            enviar(p, f'P,{seq},{duty}')
            respuesta = p.readline().decode('ascii', errors='replace').strip().split(',')
            if len(respuesta) != 4 or respuesta[:3] != ['ACK', str(seq), str(duty)]:
                raise RuntimeError('ACK incorrecto o ausente. Motor detenido.')
            time.sleep(max(0, 0.05 - (time.perf_counter() - t)))
    finally:
        detener(p)


def main():
    print('Banda vacia, puntas del multimetro fijadas y manos alejadas.')
    print('Ctrl+C detiene; cada ensayo dura 3 segundos.')
    with serial.Serial(PORT, 115200, timeout=0.10, write_timeout=0.10) as p:
        try:
            time.sleep(2)
            detener(p)
            while True:
                s = input('PWM (75, 80, 85, 90, 95, 100) o Q para salir: ').strip().upper()
                if s == 'Q': break
                if s not in ('75','80','85','90','95','100'):
                    print('Opcion no valida.'); continue
                input('Despeje la banda. Pulse ENTER para iniciar la prueba: ')
                print('Midiendo...')
                prueba(p, int(s))
                print('Motor detenido.')
        except KeyboardInterrupt:
            print('\nPrueba cancelada.')
        finally:
            detener(p)

if __name__ == '__main__':
    main()
