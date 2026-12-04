"""Analiza serie.csv de una corrida de alcanzar_poses.py: por articulación, cuánto se pidió mover,
cuánto se movió de verdad y el mayor atraso (objetivo − medido). Sirve para ver qué articulación
no sigue (p. ej. por falta de rigidez o porque el robot ignora la compensación de gravedad).

Uso:  python analizar_serie.py                       (la corrida más reciente de resultados/)
      python analizar_serie.py resultados/<carpeta>
"""
import csv
import glob
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) > 1:
    carpeta = sys.argv[1]
else:
    carpetas = sorted(glob.glob(os.path.join(AQUI, "resultados", "*")))
    carpetas = [c for c in carpetas if os.path.exists(os.path.join(c, "serie.csv"))]
    if not carpetas:
        sys.exit("No hay corridas con serie.csv en resultados/")
    carpeta = carpetas[-1]
filas = list(csv.DictReader(open(os.path.join(carpeta, "serie.csv"))))
if not filas:
    sys.exit("serie.csv vacío")
arts = [c[4:] for c in filas[0] if c.startswith("obj_")]
print(f"Corrida: {os.path.basename(carpeta)}   ({len(filas)} muestras, {float(filas[-1]['t']):.1f} s)")
fases = []
for f in filas:
    if not fases or fases[-1][0] != f["fase"]:
        fases.append((f["fase"], float(f["t"])))
print("Fases: " + "  →  ".join(f"{n} ({t:.1f} s)" for n, t in fases))
print()
print(f"{'articulación':15s} {'inicio':>7s} {'objetivo':>9s} {'medido':>8s} {'pidió mover':>12s} {'se movió':>9s} "
      f"{'atraso máx':>11s}  {'cuándo':>7s}  fase")
g = math.degrees
peor = (0, None)
for n in arts:
    obj = [float(f["obj_" + n]) for f in filas]
    med = [float(f["med_" + n]) for f in filas]
    i_ext = max(range(len(obj)), key=lambda i: abs(obj[i] - obj[0]))   # cuando más lejos se pidió ir
    atrasos = [o - m for o, m in zip(obj, med)]
    i_max = max(range(len(atrasos)), key=lambda i: abs(atrasos[i]))
    if abs(atrasos[i_max]) > peor[0]:
        peor = (abs(atrasos[i_max]), n)
    print(f"{n:15s} {g(obj[0]):6.1f}° {g(obj[i_ext]):8.1f}° {g(med[i_ext]):7.1f}° {g(obj[i_ext]-obj[0]):+11.1f}° "
          f"{g(med[i_ext]-med[0]):+8.1f}° {g(atrasos[i_max]):+10.1f}°  {float(filas[i_max]['t']):6.1f} s  "
          f"{filas[i_max]['fase']}")
print()
if peor[1]:
    print(f"Mayor atraso: {peor[1]} ({g(peor[0]):.0f}°).  Atraso positivo = el medido quedó por debajo del objetivo.")

# ¿Se movieron los brazos sin que lo pidiéramos? (objetivo quieto y medido moviéndose: otro programa
# mandando, un gesto de Unitree, alguien empujando...)
print()
print("Movimientos que NO pidió nuestro programa (objetivo quieto < 1°, medido se movió > 5°):")
hubo = False
for fase, _ in fases:
    sub = [f for f in filas if f["fase"] == fase]
    for n in arts:
        obj = [float(f["obj_" + n]) for f in sub]
        med = [float(f["med_" + n]) for f in sub]
        if g(max(obj) - min(obj)) < 1.0 and g(max(med) - min(med)) > 5.0:
            i_lo, i_hi = med.index(min(med)), med.index(max(med))
            print(f"   fase {fase:14s} {n:15s} objetivo fijo en {g(obj[0]):6.1f}°, medido entre {g(min(med)):6.1f}° "
                  f"y {g(max(med)):6.1f}° (t {float(sub[min(i_lo, i_hi)]['t']):.1f}–{float(sub[max(i_lo, i_hi)]['t']):.1f} s)")
            hubo = True
if not hubo:
    print("   ninguno")
