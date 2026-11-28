"""Prueba breve y supervisada, sin cubo. No inicia sin confirmacion."""
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "python"))

from detector_banda_windows import conectar_ideaboard

def main():
    placa, _ = conectar_ideaboard()
    try:
        while True:
            c = input('Motor detenido. D=derecha, I=izquierda, Q=salir: ').strip().upper()
            if c == 'Q': break
            if c not in ('D','I'): continue
            try:
                placa.renovar(time.perf_counter())
                placa.enviar(c)
                fin = time.perf_counter()+0.35
                while time.perf_counter() < fin:
                    placa.renovar(time.perf_counter())
                    time.sleep(0.025)
            finally:
                placa.enviar('S')
    finally:
        placa.close()
if __name__ == '__main__': main()
