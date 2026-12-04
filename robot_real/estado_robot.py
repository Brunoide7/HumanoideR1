"""Estado de locomoción del R1 (máquina de estados de Unitree) y botones del control remoto.

  ver     (default) Durante unos segundos muestra el estado (fsm_id) y los botones del control remoto
          que le llegan al robot. No mueve nada. Sirve para ver si el control está vinculado y qué
          combinación cambia el estado.
  damp    Pasa a damping (fsm 1): motores flojos que frenan. Es el estado "seguro".
  stance  Pasa a stance (fsm 4): el robot se pone firme (piernas y brazos). PRIMERO pasa por damping.
          Robot COLGADO, grúa lista, alguien con el control remoto. Es lo que hace el ejemplo oficial
          r1_loco_client_example.py (opciones "damp" y "stance").
  locomocion  Pasa a locomoción (fsm 811, la orden "start" del ejemplo oficial): piernas activas
          manteniendo el equilibrio, listo para caminar con el joystick. Solo desde stance (4).
          Robot COLGADO, palancas sin tocar.

Uso (en la Jetson):
  bash ~/o2/o2_brazos/jetson/correr.sh robot_real/estado_robot.py eth10 ver
  bash ~/o2/o2_brazos/jetson/correr.sh robot_real/estado_robot.py eth10 stance
"""
import argparse
import json
import struct
import sys
import time

from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowState_

FSM = {0: "torque cero (flojo)", 1: "damping (flojo, frena)", 4: "stance (firme)",
       811: "locomoción (camina con el joystick)", 701: "levantándose", 702: "acostándose"}
# Botones del control (16 bits a partir del byte 2 de wireless_remote, como en los ejemplos oficiales)
BOTONES = ["R1", "L1", "START", "SELECT", "R2", "L2", "F1", "F2",
           "A", "B", "X", "Y", "ARRIBA", "DERECHA", "ABAJO", "IZQUIERDA"]

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("orden", nargs="?", default="ver", choices=["ver", "damp", "stance", "locomocion"])
p.add_argument("--seg", type=float, default=15.0, help="segundos mirando en 'ver' (default 15)")
p.add_argument("--si", action="store_true", help="no preguntar (lo usa o2.sh, que ya preguntó)")
p.add_argument("--dominio", type=int, default=0)
a = p.parse_args()
ChannelFactoryInitialize(a.dominio, a.interfaz)

from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient
lc = LocoClient(); lc.SetTimeout(3.0); lc.Init()


def fsm():
    code, data = lc._Call(7001, json.dumps({}))
    return json.loads(data).get("data") if code == 0 else None


def poner(n):
    code, _ = lc._Call(7101, json.dumps({"data": n}))
    return code


def nombre(f):
    return f"{f} = {FSM.get(f, 'desconocido')}" if f is not None else "sin respuesta"


print(f"Estado actual: {nombre(fsm())}")

if a.orden == "ver":
    ultimo = {"btn": None, "palancas": (0, 0, 0, 0)}

    def h(m):
        r = bytes(m.wireless_remote)
        ultimo["btn"] = struct.unpack_from("<H", r, 2)[0]
        ultimo["palancas"] = struct.unpack_from("<4f", r, 4)
    s = ChannelSubscriber("rt/lowstate", LowState_); s.Init(h, 10)
    print(f"Mirando {a.seg:.0f} s: apretá botones del control remoto y movés las palancas ...")
    visto_algo, antes, f_antes = False, None, None
    t0 = time.time()
    while time.time() - t0 < a.seg:
        b = ultimo["btn"]
        if b is not None and b != antes:
            pres = [n for i, n in enumerate(BOTONES) if b & (1 << i)]
            print(f"   {time.time()-t0:5.1f} s  botones: {' + '.join(pres) if pres else '(ninguno)'}")
            visto_algo |= bool(pres); antes = b
        if any(abs(x) > 0.3 for x in ultimo["palancas"]):
            visto_algo = True
        f = fsm()
        if f != f_antes:
            if f_antes is not None:
                print(f"   {time.time()-t0:5.1f} s  ESTADO → {nombre(f)}")
            f_antes = f
        time.sleep(0.1)
    if ultimo["btn"] is None:
        print("No llega rt/lowstate: revisar la interfaz.")
    elif not visto_algo:
        print("No llegó ningún botón ni palanca: el control remoto no está vinculado o está apagado.")
    print(f"Estado final: {nombre(fsm())}")
    sys.exit(0)

if not a.si:
    efecto = {"stance": "se pone FIRME", "damp": "queda flojo", "locomocion": "piernas ACTIVAS, listo para caminar"}[a.orden]
    print(f"!!! Esto cambia el estado del robot ({efecto}).")
    print("    ¿Robot colgado, grúa lista, alguien con el control remoto?")
    if input("    Escribí SI para continuar: ").strip() != "SI":
        sys.exit("Cancelado.")

if a.orden == "stance" and fsm() not in (1, 4):
    print("Paso a damping primero ...")
    print(f"   código {poner(1)}"); time.sleep(2.0)
    print(f"   estado: {nombre(fsm())}")
if a.orden == "locomocion" and fsm() != 4:
    sys.exit("Para pasar a locomoción el robot tiene que estar en stance (4). Primero: robot stance.")
objetivo = {"damp": 1, "stance": 4, "locomocion": 811}[a.orden]
print(f"Paso a {FSM[objetivo]} ...")
print(f"   código {poner(objetivo)}")
for _ in range(10):
    time.sleep(0.5)
    if fsm() == objetivo:
        break
f = fsm()
print(f"Estado final: {nombre(f)}" + ("   OK" if f == objetivo else "   ← NO cambió"))
