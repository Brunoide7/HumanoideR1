#!/usr/bin/env python3
"""Etapa 0 - Captura un cuadro de cada cámara V4L2 que encuentre.

Uso:  python3 camara.py            # prueba todos los /dev/video*
      python3 camara.py --dev 0    # solo /dev/video0
Guarda capturas en ./capturas/ y muestra resolución y FPS medidos.
"""
import argparse
import glob
import os
import re
import time

import cv2


def probar(idx: int, n_cuadros: int = 30) -> None:
    cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
    if not cap.isOpened():
        print(f"/dev/video{idx}: no se pudo abrir")
        return
    ok, frame = cap.read()
    if not ok or frame is None:
        # Muchos nodos /dev/video son de metadatos, no de imagen: es normal.
        print(f"/dev/video{idx}: abre pero no entrega imagen (posible nodo de metadatos)")
        cap.release()
        return
    t0 = time.time()
    for _ in range(n_cuadros):
        cap.read()
    fps = n_cuadros / (time.time() - t0)
    h, w = frame.shape[:2]
    os.makedirs("capturas", exist_ok=True)
    ruta = f"capturas/video{idx}.jpg"
    cv2.imwrite(ruta, frame)
    print(f"/dev/video{idx}: OK {w}x{h} ~{fps:.1f} FPS -> {ruta}")
    # Una cámara binocular suele llegar como UNA imagen ancha (izq|der):
    if w >= 2 * h:
        print("   ↳ imagen muy ancha: probablemente estéreo lado a lado")
    cap.release()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", type=int, help="índice de /dev/videoN")
    args = ap.parse_args()
    if args.dev is not None:
        indices = [args.dev]
    else:
        indices = sorted(int(re.findall(r"\d+", p)[-1]) for p in glob.glob("/dev/video*"))
    if not indices:
        print("No hay /dev/video*. La cámara puede publicarse por DDS/ROS 2 o ser RealSense:")
        print("  revisar `ros2 topic list` y `rs-enumerate-devices`.")
    for i in indices:
        probar(i)


if __name__ == "__main__":
    main()
