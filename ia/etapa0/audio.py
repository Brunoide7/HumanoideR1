#!/usr/bin/env python3
"""Etapa 0 - Prueba de micrófono y parlante con las herramientas ALSA.

Uso:  python3 audio.py                     # lista dispositivos y usa los por defecto
      python3 audio.py --mic hw:1,0 --spk hw:0,0 --seg 5
Graba N segundos en prueba.wav, muestra el nivel y lo reproduce.
"""
import argparse
import subprocess
import wave

import numpy as np


def correr(cmd):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, check=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mic", default="default", help="dispositivo ALSA de captura (ver arecord -l)")
    ap.add_argument("--spk", default="default", help="dispositivo ALSA de salida (ver aplay -l)")
    ap.add_argument("--seg", type=int, default=5)
    ap.add_argument("--canales", type=int, default=1, help="probar 4 para el arreglo de micrófonos")
    args = ap.parse_args()

    correr(["arecord", "-l"])
    correr(["aplay", "-l"])

    print(f"\nHablá ahora: grabando {args.seg} s...")
    r = correr(["arecord", "-D", args.mic, "-f", "S16_LE", "-r", "16000",
                "-c", str(args.canales), "-d", str(args.seg), "prueba.wav"])
    if r.returncode != 0:
        print("Falló la grabación: probá otro --mic (plughw:X,Y) o --canales.")
        return

    with wave.open("prueba.wav") as w:
        datos = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        datos = datos.reshape(-1, w.getnchannels()).astype(np.float32) / 32768
    rms = np.sqrt((datos ** 2).mean(axis=0))
    print("Nivel RMS por canal:", " ".join(f"{20*np.log10(x+1e-9):.1f} dBFS" for x in rms))
    print("(silencio ≈ -60 dBFS o menos; voz normal ≈ -30 a -15 dBFS)")

    print("\nReproduciendo...")
    correr(["aplay", "-D", args.spk, "prueba.wav"])


if __name__ == "__main__":
    main()
