"""Pone al robot en TORQUE CERO o en DAMPING (amortiguado).

  cero  : motores sin fuerza. El robot queda totalmente flojo, como un muñeco: se puede mover a mano.
  damp  : motores amortiguados. Ceden si los empujás, pero frenan el movimiento (no caen de golpe).

!!! En los dos modos el robot NO se sostiene: tiene que estar COLGADO o acostado/sentado.

Dos caminos:
  (por defecto) alto nivel: le pide el modo al controlador de Unitree (servicio "loco", FSM 0 = cero, 1 = damp).
                Funciona si el control de movimiento de Unitree está activo (robot recién prendido).
  --bajo-nivel  publica en rt/lowcmd kp=0 en todos los motores (y kd según el modo) hasta Ctrl+C.
                Usar si el alto nivel no responde, p. ej. después de correr mover_codo.py.

Uso:
  python3 modo_seguro.py enx7cc2c6437ca0 cero
  python3 modo_seguro.py enx7cc2c6437ca0 damp
  python3 modo_seguro.py enx7cc2c6437ca0 cero --bajo-nivel
"""
import argparse
import sys
import time

from r1_comun import iniciar_dds

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("modo", choices=["cero", "damp"])
p.add_argument("--bajo-nivel", action="store_true")
p.add_argument("--kd", type=float, default=2.0, help="amortiguamiento para 'damp' en bajo nivel")
p.add_argument("--sim", action="store_true", help="simulación: sin confirmación ni MotionSwitcher")
a = p.parse_args()

if not a.sim:
    print(f"ATENCIÓN: modo '{a.modo}': el robot NO se va a sostener. ¿Está colgado o acostado?")
    if input("Escribí SI para continuar: ").strip() != "SI":
        sys.exit("Cancelado.")

iniciar_dds(a.interfaz)

if not a.bajo_nivel:
    from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient
    loco = LocoClient()
    loco.SetTimeout(5.0)
    loco.Init()
    fsm = 0 if a.modo == "cero" else 1
    code = loco.SetFsmId(fsm)
    if code == 0:
        print(f"OK: robot en modo '{a.modo}' (FSM {fsm}).")
    else:
        print(f"El servicio loco respondió code={code}. Probá con --bajo-nivel.")
    sys.exit(0 if code == 0 else 1)

# ---------- bajo nivel ----------
from unitree_sdk2py.core.channel import ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowCmd_
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
from unitree_sdk2py.utils.crc import CRC

if not a.sim:
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    msc = MotionSwitcherClient()
    msc.SetTimeout(5.0)
    msc.Init()
    while True:  # liberar el control de Unitree para que no pelee con nuestros comandos
        status, result = msc.CheckMode()
        if status != 0:
            sys.exit(f"No se pudo consultar el modo (status={status}).")
        if not result["name"]:
            break
        print(f"Liberando modo '{result['name']}' ...")
        msc.ReleaseMode()
        time.sleep(1)

estado = {"msg": None}
sub = ChannelSubscriber("rt/lowstate", LowState_)
sub.Init(lambda m: estado.__setitem__("msg", m), 10)
pub = ChannelPublisher("rt/lowcmd", LowCmd_)
pub.Init()
t0 = time.time()
while estado["msg"] is None:
    if time.time() - t0 > 5:
        sys.exit("No llega rt/lowstate en 5 s.")
    time.sleep(0.05)

kd = 0.0 if a.modo == "cero" else a.kd
cmd = unitree_hg_msg_dds__LowCmd_()
crc = CRC()
print(f"Bajo nivel: kp=0, kd={kd} en todos los motores. Ctrl+C para terminar.")
DT = 0.002
t_ini, k = time.perf_counter(), 0
try:
    while True:
        cmd.mode_pr = 0
        cmd.mode_machine = estado["msg"].mode_machine
        for mc in cmd.motor_cmd:
            mc.mode = 1
            mc.q = 0.0
            mc.dq = 0.0
            mc.tau = 0.0
            mc.kp = 0.0
            mc.kd = kd
        cmd.crc = crc.Crc(cmd)
        pub.Write(cmd)
        k += 1
        espera = t_ini + k * DT - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
except KeyboardInterrupt:
    print("\nTerminado. Al dejar de publicar, los motores dejan de recibir comandos: "
          "usá el control remoto (damping) o reiniciá el robot para volver al modo normal.")
