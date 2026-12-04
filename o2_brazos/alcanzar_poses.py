#!/usr/bin/env python3
"""
O2 – Brazos: lleva las muñecas del R1 A5 a una lista de poses usando la IK y el controlador
OFICIALES de xr_teleoperate (R1_A5_ArmIK + R1_A5_ArmController), el mismo código que usa la
teleoperación. Registra la pose pedida, la que calcula la IK y la alcanzada (cinemática directa
de los ángulos medidos), y nunca manda una pose fuera de rango.

El MISMO script corre en simulación y en el robot real:
  Simulación (con sim/r1_sim.py --arm A5 corriendo):
      python o2_brazos/alcanzar_poses.py --sim
  Robot real (COLGADO, en debug mode, con alguien en el control remoto):
      python o2_brazos/alcanzar_poses.py --iface enx7cc2c6437ca0

Dos modos de control (opción --motion):
  debug mode (por defecto)  publica rt/lowcmd con TODOS los motores; se apaga el control de
                            Unitree (equilibrio): el robot tiene que estar colgado.
  motion mode (--motion)    publica rt/arm_sdk solo para brazos, cabeza y cintura; Unitree sigue
                            manejando piernas y equilibrio (joystick y app funcionan). El campo
                            mode_pr es el peso 0..100 de nuestro comando sobre el de Unitree: se
                            sube en rampa al empezar y se baja en rampa al terminar o en una PARADA.

Seguridad:
  * Antes de mover, resuelve la IK de TODAS las poses y descarta las inalcanzables o pegadas a
    los límites articulares (no se mandan).
  * Trayectoria suave (mínimo jerk) en el espacio articular con velocidad máxima --vel [rad/s]
    (por defecto 0.5 en sim y 0.3 en real), con compensación de gravedad en cada punto.
    El controlador oficial además limita el salto del comando respecto de la posición medida
    (su "velocity_limit"); lo dejamos en --salto-max (por defecto 10 rad/s × 4 ms = 2.3°).
  * Ganancias escaladas (--kp-escala; por defecto 1.0 en sim y 0.5 en real).
  * Arranca desde la pose ACTUAL (el controlador oficial arrancaría yendo a cero de golpe).
  * Monitor a 100 Hz: si se corta rt/lowstate, si una articulación pasa su límite o si el brazo
    no sigue al objetivo (choque/bloqueo) → PARADA.
  * Teclado: p = pausa (congela), c = continuar, x = PARADA.  Ctrl+C = PARADA.
    PARADA en debug mode  = los brazos se congelan en la posición actual. Después: damping con el control remoto.
    PARADA en motion mode = se congelan y se le devuelven los brazos a Unitree (peso a 0 en rampa).

Salidas en o2_brazos/resultados/<fecha>_<sim|real>[_motion]/:
  resultados.csv  una fila por pose y brazo (pedido, IK, alcanzado, errores, margen a límites)
  serie.csv       serie temporal a 50 Hz (objetivo y medido de las 10 articulaciones)
  resumen.md      tabla para la documentación
"""
import argparse
import csv
import datetime
import math
import os
import select
import sys
import termios
import threading
import time
import tty

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
XR = os.path.join(REPO, "third_party", "xr_teleoperate")
TELEOP = os.path.join(XR, "teleop")

NOMBRES_ART = ["L_hombro_pitch", "L_hombro_roll", "L_hombro_yaw", "L_codo", "L_muneca_roll",
               "R_hombro_pitch", "R_hombro_roll", "R_hombro_yaw", "R_codo", "R_muneca_roll"]


# ---------------------------------------------------------------------------------------------
def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument("--sim", action="store_true", help="simulación (DDS dominio 1)")
    modo.add_argument("--iface", help="robot REAL: interfaz cableada al robot (DDS dominio 0)")
    ap.add_argument("--sim-iface", default=None, help="interfaz DDS en simulación (por defecto: autodetectar)")
    ap.add_argument("--motion", action="store_true",
                    help="motion mode: rt/arm_sdk sobre la locomoción de Unitree (si no: debug mode, rt/lowcmd)")
    ap.add_argument("--solo-sostener", type=float, default=0, metavar="SEG",
                    help="prueba: toma los brazos, los sostiene SEG segundos donde están y los suelta (no hace las poses)")
    ap.add_argument("--prueba-codo", type=float, default=0, metavar="GRADOS",
                    help="prueba (con --solo-sostener): mueve los dos codos GRADOS despacio, los sostiene ahí y vuelve. "
                         "Codo 0° = antebrazo hacia adelante; negativo = sube el antebrazo, positivo = lo baja/estira")
    ap.add_argument("--cintura", choices=["sostener", "liberar"], default="sostener",
                    help="motion mode: 'liberar' manda la cintura con mode=0 (prueba: ¿queda en manos de Unitree?)")
    ap.add_argument("--sin-gravedad", action="store_true",
                    help="prueba: no manda la compensación de gravedad (tau=0), para ver si el robot la respeta")
    ap.add_argument("--rampa", type=float, default=2.0,
                    help="[s] motion mode: duración de la rampa del peso mode_pr (0→100 al empezar, 100→0 al terminar)")
    ap.add_argument("--poses", default=os.path.join(AQUI, "poses_o2.yaml"))
    ap.add_argument("--vel", type=float, default=None, help="límite de velocidad articular [rad/s]")
    ap.add_argument("--salto-max", type=float, default=10.0,
                    help="'velocity_limit' del controlador oficial [rad/s]: salto máx. del comando sobre lo medido")
    ap.add_argument("--kp-escala", type=float, default=None, help="escala de las ganancias kp oficiales (0.2–1.0)")
    ap.add_argument("--tol-llegada", type=float, default=2.0, help="[°] error articular para considerar 'llegó'")
    ap.add_argument("--timeout", type=float, default=20.0, help="[s] tiempo máximo por pose")
    ap.add_argument("--espera", type=float, default=1.5, help="[s] quieto en cada pose (se promedia la medición)")
    ap.add_argument("--tol-ik", type=float, default=25.0, help="[mm] error de posición máximo aceptable de la IK")
    ap.add_argument("--margen", type=float, default=5.0, help="[°] margen mínimo a los límites articulares")
    ap.add_argument("--ciclos", type=int, default=1, help="repetir la secuencia N veces")
    ap.add_argument("--solo-verificar", action="store_true", help="solo resolver la IK de las poses (no mueve nada)")
    a = ap.parse_args()
    if a.vel is None:
        a.vel = 0.5 if a.sim else 0.3
    if a.kp_escala is None:
        a.kp_escala = 1.0 if a.sim else 0.5
    a.vel = float(np.clip(a.vel, 0.05, 1.0))
    a.kp_escala = float(np.clip(a.kp_escala, 0.2, 1.0))
    a.rampa = float(np.clip(a.rampa, 1.0, 5.0))
    return a


def rpy_a_rot(rpy_deg):
    r, p, y = np.radians(rpy_deg)
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def cargar_poses(ruta, rot0_l, rot0_r):
    import yaml
    datos = yaml.safe_load(open(ruta))
    poses = []
    for p in datos["poses"]:
        izq = p.get("izq")
        der = p.get("der")
        if izq is None and der is None:
            raise ValueError(f"pose {p.get('nombre')}: falta 'izq' o 'der'")
        if der is None:
            der = {"pos": [izq["pos"][0], -izq["pos"][1], izq["pos"][2]],
                   "rpy": [-v if i != 1 else v for i, v in enumerate(izq.get("rpy", [0, 0, 0]))]}
        if izq is None:
            izq = {"pos": [der["pos"][0], -der["pos"][1], der["pos"][2]],
                   "rpy": [-v if i != 1 else v for i, v in enumerate(der.get("rpy", [0, 0, 0]))]}
        T = {}
        for lado, d, rot0 in (("izq", izq, rot0_l), ("der", der, rot0_r)):
            M = np.eye(4)
            M[:3, :3] = rot0 @ rpy_a_rot(d.get("rpy", [0, 0, 0]))
            M[:3, 3] = d["pos"]
            T[lado] = M
        poses.append({"nombre": p["nombre"], "descripcion": p.get("descripcion", ""), "T": T})
    return poses


# ---------------------------------------------------------------------------------------------
class Teclado:
    """Lee teclas sin Enter (si hay terminal). p = pausa, c = continuar, x = parada."""
    def __init__(self):
        self.ok = sys.stdin.isatty()
        self.fd = sys.stdin.fileno() if self.ok else None
        self.viejo = termios.tcgetattr(self.fd) if self.ok else None
        if self.ok:
            # TCSANOW: sin descartar lo que ya se tecleó (p. ej. una "x" mandada mientras arrancaba)
            tty.setcbreak(self.fd, termios.TCSANOW)

    def leer(self):
        if self.ok and select.select([sys.stdin], [], [], 0)[0]:
            return os.read(self.fd, 1).decode(errors="ignore")
        return ""

    def restaurar(self):
        if self.ok:
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.viejo)


class Parada(Exception):
    pass


# ---------------------------------------------------------------------------------------------
def main():
    a = parse_args()
    modo = ("sim" if a.sim else "real") + ("_motion" if a.motion else "")
    nombre_modo = "motion mode (rt/arm_sdk)" if a.motion else "debug mode (rt/lowcmd)"

    # xr_teleoperate usa rutas relativas a teleop/ (URDF y caché de la IK)
    os.chdir(TELEOP)
    sys.path[:0] = [TELEOP, XR]

    import pinocchio as pin
    from teleop.robot_control.robot_arm_ik import R1_A5_ArmIK

    print("== Cargando la IK oficial R1_A5_ArmIK ...", flush=True)
    ik = R1_A5_ArmIK()
    m = ik.reduced_robot.model
    dpin = m.createData()
    lim_inf, lim_sup = m.lowerPositionLimit.copy(), m.upperPositionLimit.copy()

    def fk(q):
        pin.framesForwardKinematics(m, dpin, q)
        return dpin.oMf[ik.L_hand_id].copy(), dpin.oMf[ik.R_hand_id].copy()

    L0, R0 = fk(np.zeros(m.nq))
    poses = cargar_poses(a.poses, L0.rotation, R0.rotation)

    def margen_min_deg(q):
        return math.degrees(float(np.min(np.minimum(q - lim_inf, lim_sup - q))))

    def resolver(T, q_ini, iters=30):
        from teleop.utils.weighted_moving_filter import WeightedMovingFilter
        ik.smooth_filter = WeightedMovingFilter(np.array([0.4, 0.3, 0.2, 0.1]), m.nq)
        ik.init_data = q_ini.copy()
        q = q_ini.copy()
        tau = np.zeros(m.nq)
        for _ in range(iters):
            q, tau = ik.solve_ik(T["izq"], T["der"], q)
        return np.asarray(q), np.asarray(tau)

    def errores(T, q):
        Lr, Rr = fk(q)
        out = {}
        for lado, Mr in (("izq", Lr), ("der", Rr)):
            Tp = T[lado]
            out[lado] = (Mr.translation.copy(),
                         1000 * float(np.linalg.norm(Mr.translation - Tp[:3, 3])),
                         math.degrees(float(np.linalg.norm(pin.log3(Mr.rotation @ Tp[:3, :3].T)))))
        return out

    # ---- 1) verificar TODAS las poses con la IK antes de mover nada
    print(f"\n== Verificando {len(poses)} poses con la IK (tol {a.tol_ik} mm, margen {a.margen}°)")
    q_ref = np.zeros(m.nq)
    for p in poses:
        q_sol, tau = resolver(p["T"], q_ref)
        e = errores(p["T"], q_sol)
        mg = margen_min_deg(q_sol)
        p.update(q_sol=q_sol, tau=tau, ik_err=e, margen=mg)
        p["valida"] = max(e["izq"][1], e["der"][1]) <= a.tol_ik and mg >= a.margen
        estado = "OK" if p["valida"] else "DESCARTADA"
        print(f"   {p['nombre']:<12} IK err izq {e['izq'][1]:5.1f} mm / der {e['der'][1]:5.1f} mm, "
              f"orient. {e['izq'][2]:4.1f}°, margen a límites {mg:5.1f}°  → {estado}")
        q_ref = q_sol
    validas = [p for p in poses if p["valida"]]
    if a.solo_verificar:
        return
    if not validas:
        sys.exit("Ninguna pose es alcanzable con estos límites. No se mueve nada.")

    # ---- 2) DDS + modo de control
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    if a.sim:
        ChannelFactoryInitialize(1, a.sim_iface)
    elif not a.motion:
        print("\n!!! ROBOT REAL: se apaga el control de equilibrio (debug mode).")
        print("    ¿Robot COLGADO o sentado y sujeto?  ¿Alguien con el control remoto, sin otra tarea?")
        if input("    Escribí SI para continuar: ").strip() != "SI":
            sys.exit("Cancelado.")
        ChannelFactoryInitialize(0, a.iface)
        from teleop.utils.motion_switcher import MotionSwitcher
        status, _ = MotionSwitcher().Enter_Debug_Mode()
        print(f"   debug mode: status={status}")
    else:
        print("\n!!! ROBOT REAL en motion mode: Unitree mantiene piernas y equilibrio; nosotros, los brazos.")
        print("    ¿Robot en su modo de locomoción, colgado o con la grúa lista?  ¿Alguien con el control remoto?")
        print("    Mientras corre esto, NO caminar con el joystick salvo que la prueba lo indique.")
        if input("    Escribí SI para continuar: ").strip() != "SI":
            sys.exit("Cancelado.")
        ChannelFactoryInitialize(0, a.iface)
        # Si el robot quedó en debug mode (de una corrida anterior sin reiniciar), arm_sdk no hace nada.
        try:
            from unitree_sdk2py.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient
            msc = MotionSwitcherClient()
            msc.SetTimeout(2.0)
            msc.Init()
            status, res = msc.CheckMode()
            nombre = (res or {}).get("name", "")
            print(f"   modo del robot: '{nombre}' (status={status})")
            if status == 0 and not nombre:
                sys.exit("El robot está en debug mode (sin control de Unitree): reinicialo antes de usar --motion.")
        except SystemExit:
            raise
        except Exception as ex:
            print(f"   no se pudo consultar el modo del robot ({ex}).")
            if input("   ¿Seguro que está en su modo de locomoción? Escribí SI: ").strip() != "SI":
                sys.exit("Cancelado.")
        # Estado de locomoción: Unitree solo mezcla rt/arm_sdk con su control activo. En el G1 (README de
        # xr_teleoperate) solo en "Regular mode" (R1+X); en el R1, stance (4) no lo aplicó (prueba del 3/12).
        try:
            import json
            from unitree_sdk2py.r1.loco.r1_loco_client import LocoClient
            lc = LocoClient(); lc.SetTimeout(2.0); lc.Init()
            code, data = lc._Call(7001, json.dumps({}))
            fsm = json.loads(data).get("data") if code == 0 else None
            nombres = {0: "torque cero", 1: "damping", 4: "stance", 811: "locomoción"}
            print(f"   estado de locomoción: fsm_id={fsm} ({nombres.get(fsm, '?')})")
            if fsm in (0, 1):
                sys.exit("El robot está flojo (torque cero o damping): Unitree no sostiene nada y arm_sdk no se aplica. "
                         "Ponelo en locomoción con el control remoto (robot colgado).")
            if fsm == 4:
                print("   !!! En stance el robot ignoró arm_sdk (3/12). Probablemente no se mueva: probá en locomoción (811).")
        except SystemExit:
            raise
        except Exception as ex:
            print(f"   no se pudo consultar el estado de locomoción ({ex}).")

    from teleop.robot_control.robot_arm import R1_A5_ArmController, R1_A5_JointArmIndex, R1_A5_LowState, R1_A5_Num_Motors

    class ControladorSeguro(R1_A5_ArmController):
        """El controlador oficial, con estos cambios:
          * arranca sosteniendo la pose actual (el oficial va a cero de golpe);
          * su límite de salto por defecto es el nuestro (el oficial: 30 rad/s);
          * motion mode: el peso mode_pr sube 0→100 en rampa sosteniendo la pose actual (el oficial
            lo pone en 100 de una y lleva cabeza y cintura a cero)."""
        VEL = a.salto_max

        def ctrl_head_and_waist_go_home(self, duration=3.0):
            if not self.motion_mode:
                return super().ctrl_head_and_waist_go_home(duration)
            # self.msg ya tiene q = pose medida en todos los motores de arm_sdk
            if a.cintura == "liberar":
                for i in (12, 13):
                    mc = self.msg.motor_cmd[i]
                    mc.mode, mc.kp, mc.kd, mc.q, mc.dq, mc.tau = 0, 0.0, 0.0, 0.0, 0.0, 0.0
            pasos = max(1, int(a.rampa / self.control_dt))
            for k in range(pasos + 1):
                self.msg.mode_pr = int(round(100 * k / pasos))
                self.msg.crc = self.crc.Crc(self.msg)
                self.lowcmd_publisher.Write(self.msg)
                time.sleep(self.control_dt)

        def set_arm_velocity_limit(self, velocity_limit=None):
            super().set_arm_velocity_limit(self.VEL if velocity_limit is None else velocity_limit)

        def _subscribe_motor_state(self):
            # igual al oficial, pero anota cuándo llegó el último rt/lowstate (para el monitor)
            self.t_ultimo_estado = time.time()
            while True:
                msg = self.lowstate_subscriber.Read()
                if msg is not None:
                    ls = R1_A5_LowState()
                    for i in range(R1_A5_Num_Motors):
                        ls.motor_state[i].q = msg.motor_state[i].q
                        ls.motor_state[i].dq = msg.motor_state[i].dq
                    self.lowstate_buffer.SetData(ls)
                    self.mode_machine = msg.mode_machine
                    self.lowstate_sub_ready = True
                    self.t_ultimo_estado = time.time()
                time.sleep(0.002)

        def _ctrl_motor_state(self):
            with self.ctrl_lock:
                self.q_target = self.get_current_dual_arm_q()
                self.tauff_target = np.zeros(10)
            super()._ctrl_motor_state()

    print(f"\n== Inicializando el controlador oficial R1_A5_ArmController, {nombre_modo} ...", flush=True)
    if a.motion:
        print(f"   (tomando los brazos: peso de 0 a 100 en {a.rampa:.0f} s, sin moverlos)", flush=True)
    else:
        print("   (la cabeza y la cintura van a cero en 3 s)", flush=True)
    arm = ControladorSeguro(motion_mode=a.motion, simulation_mode=False)
    for idx in R1_A5_JointArmIndex:
        arm.msg.motor_cmd[idx].kp *= a.kp_escala
    print(f"   velocidad máx {a.vel:.2f} rad/s ({math.degrees(a.vel):.0f}°/s), kp × {a.kp_escala:.2f}, "
          f"salto máx {a.salto_max:.0f} rad/s")
    d_grav = m.createData()

    def gravedad(q):
        if a.sin_gravedad:
            return np.zeros(m.nv)
        return np.asarray(pin.rnea(m, d_grav, q, np.zeros(m.nv), np.zeros(m.nv)))

    # ---- 3) registro y monitor de seguridad
    sello = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    carpeta = os.path.join(AQUI, "resultados", f"{sello}_{modo}")
    os.makedirs(carpeta, exist_ok=True)
    f_serie = open(os.path.join(carpeta, "serie.csv"), "w", newline="")
    w_serie = csv.writer(f_serie)
    w_serie.writerow(["t", "fase"] + [f"obj_{n}" for n in NOMBRES_ART] + [f"med_{n}" for n in NOMBRES_ART])

    estado = {"fase": "inicio", "parada": None, "pausa": False, "obj": arm.get_current_dual_arm_q()}
    t0 = time.time()

    def mandar(q, tau=None):
        estado["obj"] = np.asarray(q).copy()
        arm.ctrl_dual_arm(estado["obj"], np.zeros(10) if tau is None else np.asarray(tau))

    def congelar():
        q = arm.get_current_dual_arm_q()
        mandar(q, gravedad(q))
        return q

    def volver_despacio(q_obj):
        """Trayectoria de mínimo jerk hasta q_obj sin atender teclas (después de una PARADA).
        Ctrl+C la corta."""
        estado["fase"] = "volver"
        q0 = arm.get_current_dual_arm_q()
        dur = max(1.0, 1.875 * float(np.max(np.abs(q_obj - q0))) / a.vel)
        ts = time.time()
        while True:
            s_ = min(1.0, (time.time() - ts) / dur)
            k = 10 * s_**3 - 15 * s_**4 + 6 * s_**5
            q_ref = q0 + k * (q_obj - q0)
            mandar(q_ref, gravedad(q_ref))
            if s_ >= 1.0:
                break
            time.sleep(0.01)
        time.sleep(0.5)

    def liberar():
        """motion mode: devolverle los brazos a Unitree bajando el peso en rampa (sostenidos mientras).
        Si quedaron lejos de la pose inicial (la de Unitree), primero vuelven despacio: si no, al bajar
        el peso Unitree los llevaría a su pose a la velocidad que él quiera."""
        if not a.motion or arm.msg.mode_pr == 0:
            return
        lejos = float(np.max(np.abs(arm.get_current_dual_arm_q() - q_inicio)))
        corte = time.time() - arm.t_ultimo_estado > 0.5
        if lejos > math.radians(5) and not corte:
            if not a.sim:
                print("\n>>> Los brazos quedan sostenidos donde están. Mirá que el camino de vuelta esté libre.")
                print(">>> Enter = volver despacio a la pose inicial y devolverlos a Unitree."
                      "  Ctrl+C = devolverlos ya (rampa de peso).")
            try:
                if not a.sim:
                    input(">>> ")
                print(f"   volviendo a la pose inicial ({math.degrees(lejos):.0f}° de distancia) ...", flush=True)
                volver_despacio(q_inicio)
            except (EOFError, KeyboardInterrupt):
                print("   sin volver: devolviendo ya.", flush=True)
        print(f"   devolviendo los brazos a Unitree (peso a 0 en {a.rampa:.0f} s) ...", flush=True)
        estado["fase"] = "liberar"
        congelar()
        w0 = arm.msg.mode_pr
        pasos = max(1, int(a.rampa / 0.01))
        for k in range(1, pasos + 1):
            arm.msg.mode_pr = int(round(w0 * (1 - k / pasos)))   # el hilo del controlador lo publica
            time.sleep(0.01)
        arm.msg.mode_pr = 0
        time.sleep(0.5)
        print("   brazos en manos de Unitree.", flush=True)

    def monitor():
        n = 0
        lejos_desde = None
        while not estado.get("fin"):          # registra también después de una PARADA (p. ej. la rampa de liberar)
            q = arm.get_current_dual_arm_q()
            ahora = time.time()
            motivo = None
            if ahora - arm.t_ultimo_estado > 0.5:
                motivo = "se cortó rt/lowstate (>0.5 s sin datos nuevos)"
            fuera = (q < lim_inf - math.radians(3)) | (q > lim_sup + math.radians(3))
            if fuera.any():
                motivo = "articulación fuera de rango: " + ", ".join(np.array(NOMBRES_ART)[fuera])
            seg = np.max(np.abs(estado["obj"] - q))
            if seg > math.radians(30):
                lejos_desde = lejos_desde or ahora
                if ahora - lejos_desde > 1.5:
                    motivo = f"el brazo no sigue al objetivo ({math.degrees(seg):.0f}° durante 1.5 s): ¿choque?"
            else:
                lejos_desde = None
            if motivo and estado["parada"] is None:
                estado["parada"] = motivo
                congelar()
            if n % 2 == 0:
                w_serie.writerow([f"{ahora - t0:.3f}", estado["fase"]]
                                 + [f"{v:.5f}" for v in estado["obj"]] + [f"{v:.5f}" for v in q])
            n += 1
            time.sleep(0.01)

    hilo_mon = threading.Thread(target=monitor, daemon=True)
    hilo_mon.start()
    teclado = Teclado()

    def atender_teclas():
        c = teclado.leer()
        if c == "x":
            estado["parada"] = "parada pedida por el operador (x)"
        elif c == "p" and not estado["pausa"]:
            estado["pausa"] = True
            q_pausa = congelar()
            print("\n   PAUSA: brazos congelados. c = continuar, x = parada", flush=True)
            while estado["pausa"] and estado["parada"] is None:
                c2 = teclado.leer()
                if c2 == "c":
                    estado["pausa"] = False
                elif c2 == "x":
                    estado["parada"] = "parada pedida por el operador (x)"
                mandar(q_pausa, gravedad(q_pausa))
                time.sleep(0.05)
            if estado["parada"] is None:
                print("   continuando", flush=True)
            if estado["parada"]:
                raise Parada(estado["parada"])
            return True
        if estado["parada"]:
            raise Parada(estado["parada"])
        return False

    def ir_a(q_obj, tau, nombre):
        """Trayectoria de mínimo jerk desde el objetivo actual hasta q_obj, a velocidad <= a.vel."""
        estado["fase"] = nombre
        t_ini = time.time()
        q0 = estado["obj"].copy()
        dur = max(0.5, 1.875 * float(np.max(np.abs(q_obj - q0))) / a.vel)   # pico de vel. = 1.875·Δ/T
        ts = time.time()
        while True:
            if atender_teclas():                          # hubo pausa: rehacer desde donde quedó
                q0 = estado["obj"].copy()
                dur = max(0.5, 1.875 * float(np.max(np.abs(q_obj - q0))) / a.vel)
                ts = time.time()
            s = min(1.0, (time.time() - ts) / dur)
            s = 10 * s**3 - 15 * s**4 + 6 * s**5
            q_ref = q0 + s * (q_obj - q0)
            mandar(q_ref, gravedad(q_ref))
            if s < 1.0:
                time.sleep(0.01)
                continue
            q = arm.get_current_dual_arm_q()
            dq = arm.get_current_dual_arm_dq()
            err = np.max(np.abs(q_obj - q))
            if err < math.radians(a.tol_llegada) and np.max(np.abs(dq)) < 0.05:
                return time.time() - t_ini, True
            if time.time() - t_ini > a.timeout:
                return time.time() - t_ini, False
            time.sleep(0.01)

    def medir(segundos):
        muestras = []
        t_fin = time.time() + segundos
        while time.time() < t_fin:
            atender_teclas()
            muestras.append(arm.get_current_dual_arm_q())
            time.sleep(0.01)
        return np.mean(muestras, axis=0)

    # ---- 4) secuencia
    filas = []
    q_inicio = arm.get_current_dual_arm_q()
    if not a.solo_sostener:
        print(f"\n== Secuencia: {' → '.join(p['nombre'] for p in validas)} → inicio  (×{a.ciclos})")
    print("   teclas: p = pausa, c = continuar, x = PARADA   (Ctrl+C = PARADA)\n", flush=True)
    try:
        if a.solo_sostener > 0:
            q_sost = q_inicio.copy()
            if a.prueba_codo:
                q_sost[[3, 8]] += math.radians(a.prueba_codo)          # codo izq y der
                q_sost = np.clip(q_sost, lim_inf + math.radians(a.margen), lim_sup - math.radians(a.margen))
                print(f"== Moviendo los codos {a.prueba_codo:+.0f}° ({'antebrazo hacia arriba' if a.prueba_codo < 0 else 'antebrazo hacia abajo/atrás'}) (de {math.degrees(q_inicio[3]):.0f}° / "
                      f"{math.degrees(q_inicio[8]):.0f}° a {math.degrees(q_sost[3]):.0f}° / {math.degrees(q_sost[8]):.0f}°) ...",
                      flush=True)
                t_lleg, llego = ir_a(q_sost, None, "prueba_codo")
                print(f"   {'llegó' if llego else 'NO llegó (TIMEOUT)'} en {t_lleg:.1f} s; codos medidos: "
                      f"{math.degrees(arm.get_current_dual_arm_q()[3]):.1f}° / {math.degrees(arm.get_current_dual_arm_q()[8]):.1f}°",
                      flush=True)
            estado["fase"] = "sostener"
            print(f"== Sosteniendo los brazos {a.solo_sostener:.0f} s (prueba) ...", flush=True)
            t_fin = time.time() + a.solo_sostener
            while time.time() < t_fin:
                atender_teclas()
                mandar(q_sost, gravedad(q_sost))
                time.sleep(0.05)
            q = arm.get_current_dual_arm_q()
            print(f"   desvío máximo respecto de lo pedido: {math.degrees(float(np.max(np.abs(q - q_sost)))):.1f}°",
                  flush=True)
            if a.prueba_codo:
                print("== Volviendo ...", flush=True)
                ir_a(q_inicio, None, "vuelta_inicio")
            a.ciclos = 0
        for ciclo in range(1, a.ciclos + 1):
            for p in validas:
                t_lleg, llego = ir_a(p["q_sol"], None, p["nombre"])
                q_med = medir(a.espera)
                e = errores(p["T"], q_med)
                for k, lado in enumerate(("izq", "der")):
                    pedido = p["T"][lado][:3, 3]
                    alc, e_pos, e_rot = e[lado]
                    filas.append({
                        "ciclo": ciclo, "pose": p["nombre"], "brazo": lado,
                        "pedido_x": pedido[0], "pedido_y": pedido[1], "pedido_z": pedido[2],
                        "alcanzado_x": alc[0], "alcanzado_y": alc[1], "alcanzado_z": alc[2],
                        "error_pos_mm": e_pos, "error_rot_deg": e_rot,
                        "error_ik_mm": p["ik_err"][lado][1],
                        "error_art_max_deg": math.degrees(float(np.max(np.abs(
                            (q_med - p["q_sol"])[5 * k:5 * k + 5])))),
                        "margen_limites_deg": margen_min_deg(q_med),
                        "tiempo_s": t_lleg, "llego": llego,
                    })
                    print(f"   [{ciclo}] {p['nombre']:<12} {lado}: pedido ({pedido[0]:+.3f},{pedido[1]:+.3f},{pedido[2]:+.3f}) "
                          f"alcanzado ({alc[0]:+.3f},{alc[1]:+.3f},{alc[2]:+.3f})  error {e_pos:5.1f} mm  "
                          f"orient. {e_rot:4.1f}°  {'OK' if llego else 'TIMEOUT'} en {t_lleg:4.1f} s", flush=True)
            ir_a(q_inicio, None, "vuelta_inicio")
            medir(0.5)
        if a.ciclos:
            print("\n== Secuencia terminada: brazos en la pose inicial.")
    except (Parada, KeyboardInterrupt) as ex:
        motivo = str(ex) if isinstance(ex, Parada) else "Ctrl+C"
        estado["parada"] = estado["parada"] or motivo
        congelar()
        print(f"\n!!! PARADA: {estado['parada']}. Brazos congelados en la posición actual.", flush=True)
    finally:
        teclado.restaurar()
        if estado["parada"] is None:
            estado["parada"] = "fin"
        liberar()
        estado["fin"] = True
        hilo_mon.join(timeout=0.5)
        f_serie.flush()

        # resultados
        if filas:
            with open(os.path.join(carpeta, "resultados.csv"), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(filas[0]))
                w.writeheader()
                for r in filas:
                    w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
            with open(os.path.join(carpeta, "resumen.md"), "w") as f:
                f.write(f"# Resultado alcanzar_poses ({modo}, {sello})\n\n")
                f.write(f"Modo: {nombre_modo} · velocidad máx {a.vel} rad/s · kp × {a.kp_escala} · tolerancia de llegada {a.tol_llegada}° · "
                        f"parada: {estado['parada']}\n\n")
                f.write("| ciclo | pose | brazo | pedido (m) | alcanzado (m) | error pos (mm) | error orient. (°) | "
                        "margen límites (°) | tiempo (s) | llegó |\n|---|---|---|---|---|---|---|---|---|---|\n")
                for r in filas:
                    f.write(f"| {r['ciclo']} | {r['pose']} | {r['brazo']} | "
                            f"({r['pedido_x']:.3f}, {r['pedido_y']:.3f}, {r['pedido_z']:.3f}) | "
                            f"({r['alcanzado_x']:.3f}, {r['alcanzado_y']:.3f}, {r['alcanzado_z']:.3f}) | "
                            f"{r['error_pos_mm']:.1f} | {r['error_rot_deg']:.1f} | {r['margen_limites_deg']:.1f} | "
                            f"{r['tiempo_s']:.1f} | {'sí' if r['llego'] else 'NO'} |\n")
            ep = [r["error_pos_mm"] for r in filas]
            print(f"\n   error de posición: medio {np.mean(ep):.1f} mm, máximo {np.max(ep):.1f} mm  "
                  f"({sum(r['llego'] for r in filas)}/{len(filas)} llegaron)")
        print(f"   registros en {os.path.relpath(carpeta, REPO)}/")

        if a.sim or a.motion:
            time.sleep(0.5)
        else:
            print("\n>>> Poné DAMPING con el control remoto. Mientras tanto los brazos se mantienen.")
            try:
                input(">>> Después presioná Enter para cerrar el programa: ")
            except (EOFError, KeyboardInterrupt):
                pass
        f_serie.close()
        os._exit(0)   # los hilos del controlador oficial no terminan solos


if __name__ == "__main__":
    main()
