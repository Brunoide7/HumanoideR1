"""Paso 5: primer movimiento. Oscila los CODOS (o la articulación elegida) alrededor de
la posición ACTUAL, con amplitud chica y arranque/frenado suaves.

!!! En el robot real esto APAGA EL CONTROL DE EQUILIBRIO (ReleaseMode). Las piernas quedan
!!! flojas: el robot TIENE que estar colgado (pórtico/grúa) o sentado/acostado y sujeto.

Uso:
  Simulación:  python3 mover_codo.py lo --arm A7 --sim
  Robot real:  python3 mover_codo.py enp3s0 --arm A5

Ctrl+C en cualquier momento: vuelve suave a la pose inicial y termina.
"""
import argparse
import math
import sys
import time

from unitree_sdk2py.core.channel import ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

from r1_comun import BRAZOS, CABEZA, ganancias, iniciar_dds

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--arm", choices=["A5", "A7"], required=True)
p.add_argument("--sim", action="store_true", help="simulación: no usa MotionSwitcher ni pide confirmación")
p.add_argument("--joints", default="L_codo,R_codo", help="articulaciones a mover, separadas por coma")
p.add_argument("--amp", type=float, default=10.0, help="amplitud en grados (máx 20)")
p.add_argument("--periodo", type=float, default=4.0, help="segundos por oscilación")
p.add_argument("--ciclos", type=int, default=3)
a = p.parse_args()

if a.amp > 20:
    sys.exit("Amplitud limitada a 20° para esta primera prueba.")
brazos = BRAZOS[a.arm]
controlados = {**brazos, **CABEZA}
mover = [j.strip() for j in a.joints.split(",")]
for j in mover:
    if j not in brazos:
        sys.exit(f"'{j}' no es una articulación de brazo {a.arm}. Opciones: {', '.join(brazos)}")

if not a.sim:
    print("ATENCIÓN: se va a DESACTIVAR el control de equilibrio del robot.")
    print("  - ¿Robot colgado o sentado y sujeto?  - ¿Alguien con el control remoto listo para damping?")
    if input("Escribí SI para continuar: ").strip() != "SI":
        sys.exit("Cancelado.")

iniciar_dds(a.interfaz)

if not a.sim:
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    msc = MotionSwitcherClient()
    msc.SetTimeout(5.0)
    msc.Init()
    while True:  # igual que el ejemplo oficial: liberar el modo de movimiento de Unitree
        status, result = msc.CheckMode()
        if status != 0:
            sys.exit(f"No se pudo consultar el modo (status={status}). ¿Conexión OK?")
        if not result["name"]:
            break
        print(f"Liberando modo '{result['name']}' ...")
        msc.ReleaseMode()
        time.sleep(1)

estado = {"msg": None}
crc = CRC()


def cb(msg: LowState_):
    estado["msg"] = msg


sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(cb, 10)
pub = ChannelPublisher("rt/lowcmd", LowCmd_)
pub.Init()

print("Esperando rt/lowstate ...")
t0 = time.time()
while estado["msg"] is None:
    if time.time() - t0 > 5:
        sys.exit("No llega rt/lowstate en 5 s. Revisá interfaz/IP/firewall.")
    time.sleep(0.05)

q0 = {k: estado["msg"].motor_state[i].q for k, i in controlados.items()}
print("Pose inicial:", "  ".join(f"{k}={q0[k]:+.2f}" for k in mover))

cmd = unitree_hg_msg_dds__LowCmd_()
DT = 0.002  # 500 Hz
amp = math.radians(a.amp)
duracion = a.ciclos * a.periodo
RAMPA = 1.0  # s de arranque y frenado suave


def enviar(offset):
    m = estado["msg"]
    cmd.mode_pr = 0
    cmd.mode_machine = m.mode_machine
    for k, i in controlados.items():
        kp, kd = ganancias(k)
        mc = cmd.motor_cmd[i]
        mc.mode = 1
        mc.q = q0[k] + (offset if k in mover else 0.0)
        mc.dq = 0.0
        mc.tau = 0.0
        mc.kp = kp
        mc.kd = kd
    cmd.crc = crc.Crc(cmd)
    pub.Write(cmd)


def bucle(segundos, offset_fn):
    t_ini = time.perf_counter()
    k = 0
    while True:
        t = time.perf_counter() - t_ini
        if t >= segundos:
            return
        enviar(offset_fn(t))
        k += 1
        espera = t_ini + k * DT - time.perf_counter()
        if espera > 0:
            time.sleep(espera)


ultimo_offset = {"v": 0.0}


def oscilacion(t):
    env = min(1.0, t / RAMPA, max(0.0, (duracion - t) / RAMPA))
    v = env * amp * math.sin(2 * math.pi * t / a.periodo)
    ultimo_offset["v"] = v
    return v


try:
    print(f"Sosteniendo pose 1 s y luego oscilando {mover} ±{a.amp}° ({a.ciclos} ciclos) ...")
    bucle(1.0, lambda t: 0.0)
    bucle(duracion, oscilacion)
    bucle(1.0, lambda t: 0.0)
except KeyboardInterrupt:
    v0 = ultimo_offset["v"]
    print("\nCtrl+C: volviendo suave a la pose inicial ...")
    bucle(1.0, lambda t: v0 * (1 - t))

m = estado["msg"]
print("Pose final:  ", "  ".join(f"{k}={m.motor_state[controlados[k]].q:+.2f}" for k in mover))
print("Terminado. En el robot real: poné DAMPING con el control remoto ahora.")
