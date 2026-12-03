"""Diagnóstico de por qué el robot no obedece rt/arm_sdk. SOLO LEE: no manda nada a los motores.

Responde cuatro preguntas:
  1. ¿En qué modo está el robot?            (MotionSwitcher: 'ai' = control de Unitree activo)
  2. ¿En qué estado de locomoción?          (LocoClient GetFsmId: amortiguado, de pie, caminando...)
  3. ¿Los brazos están sostenidos o flojos? (torque medido en hombros y codos)
  4. ¿Hay alguien más publicando rt/arm_sdk o rt/lowcmd? (correr con nuestro programa APAGADO)

Uso (en la Jetson):  bash ~/o2/o2_brazos/jetson/correr.sh robot_real/diagnostico_arm_sdk.py eth10
"""
import argparse
import json
import math
import time

from unitree_sdk2py.core.channel import ChannelSubscriber
from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_


# Estados conocidos de la máquina de estados de locomoción (los que usa LocoClient del R1)
FSM = {0: "torque cero (flojo)", 1: "amortiguado / damping (flojo, frena)", 4: "stance (parado firme, sin caminar)",
       811: "locomoción (camina con el joystick)", 701: "levantándose", 702: "acostándose"}
BRAZOS = {"L_hombro_pitch": 15, "L_codo": 18, "R_hombro_pitch": 22, "R_codo": 25}

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--seg", type=float, default=5.0, help="segundos escuchando (default 5)")
p.add_argument("--dominio", type=int, default=0, help="DDS domain (0 = robot real, 1 = simulador)")
a = p.parse_args()
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
ChannelFactoryInitialize(a.dominio, a.interfaz)

print("== 1. Modo del robot (MotionSwitcher)")
try:
    from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
    ms = MotionSwitcherClient(); ms.SetTimeout(3.0); ms.Init()
    st, res = ms.CheckMode()
    nombre = (res or {}).get("name", "") if isinstance(res, dict) else res
    if st != 0:
        print(f"   sin respuesta (código {st})")
    else:
        print(f"   modo='{nombre}'" + ("   ← vacío = debug mode: arm_sdk NO aplica" if not nombre else "   (bien)"))
except Exception as e:
    print(f"   no se pudo consultar: {e}")

print("== 2. Estado de locomoción (LocoClient, FSM)")
try:
    from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient
    lc = LocoClient(); lc.SetTimeout(3.0); lc.Init()
    code, data = lc._Call(7001, json.dumps({}))
    if code == 0:
        fsm = json.loads(data).get("data")
        print(f"   fsm_id={fsm}  → {FSM.get(fsm, 'desconocido')}")
    else:
        print(f"   sin respuesta (código {code})")
except Exception as e:
    print(f"   no se pudo consultar: {e}")

cuenta = {"rt/arm_sdk": 0, "rt/lowcmd": 0}
ultimo = {}
estados = []

def contar(topic):
    def h(msg):
        cuenta[topic] += 1
        ultimo[topic] = msg
    return h

subs = []
for t in cuenta:
    s = ChannelSubscriber(t, LowCmd_); s.Init(contar(t), 10); subs.append(s)
sl = ChannelSubscriber("rt/lowstate", LowState_)
sl.Init(lambda m: estados.append([(m.motor_state[i].q, m.motor_state[i].tau_est) for i in BRAZOS.values()]), 10)

print(f"== 3 y 4. Escuchando {a.seg:.0f} s (nuestro programa tiene que estar APAGADO) ...")
time.sleep(a.seg)

print("== 3. Brazos: ¿sostenidos o flojos?")
if not estados:
    print("   no llega rt/lowstate: revisar la interfaz")
else:
    for k, (nombre, _) in enumerate(BRAZOS.items()):
        qs = [e[k][0] for e in estados]; ts = [e[k][1] for e in estados]
        print(f"   {nombre:15s} ángulo {math.degrees(sum(qs)/len(qs)):7.1f}°  (se movió {math.degrees(max(qs)-min(qs)):4.1f}°)"
              f"   torque medio {sum(ts)/len(ts):+6.2f} N·m")
    print("   torques cerca de 0 → brazos flojos (nadie los sostiene); de 1 N·m o más → Unitree los está sosteniendo")

print("== 4. ¿Alguien más publicando?")
for t, n in cuenta.items():
    hz = n / a.seg
    extra = ""
    if n and t == "rt/arm_sdk":
        extra = f"   peso (mode_pr) del último: {ultimo[t].mode_pr}"
    print(f"   {t:11s} {hz:6.1f} msg/s{extra}" + ("   ← alguien publica (¿Unitree o otro programa? ver detalle)" if n else "   (nadie: bien)"))
    if n:
        m = ultimo[t]
        activos = [i for i in range(35) if m.motor_cmd[i].mode != 0 or m.motor_cmd[i].kp > 0]
        con_kp = [i for i in activos if m.motor_cmd[i].kp > 0]
        print(f"      último mensaje: mode_machine={m.mode_machine} mode_pr={m.mode_pr}; "
              f"{len(activos)} motores habilitados, {len(con_kp)} con rigidez (kp>0)")
        if con_kp:
            print("      con rigidez: " + ", ".join(f"{i}(kp {m.motor_cmd[i].kp:.0f})" for i in con_kp))
