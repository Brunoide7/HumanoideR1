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
    PARADA = los brazos se congelan en la posición actual. Después: damping con el control remoto.

Salidas en o2_brazos/resultados/<fecha>_<sim|real>/:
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
            tty.setcbreak(self.fd)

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
    modo = "sim" if a.sim else "real"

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

    # ---- 2) DDS + modo debug
    from unitree_sdk2py.core.channel import ChannelFactoryInitialize
    if a.sim:
        ChannelFactoryInitialize(1, a.sim_iface)
    else:
        print("\n!!! ROBOT REAL: se apaga el control de equilibrio (debug mode).")
        print("    ¿Robot COLGADO o sentado y sujeto?  ¿Alguien con el control remoto, sin otra tarea?")
        if input("    Escribí SI para continuar: ").strip() != "SI":
            sys.exit("Cancelado.")
        ChannelFactoryInitialize(0, a.iface)
        from teleop.utils.motion_switcher import MotionSwitcher
        status, _ = MotionSwitcher().Enter_Debug_Mode()
        print(f"   debug mode: status={status}")

    from teleop.robot_control.robot_arm import R1_A5_ArmController, R1_A5_JointArmIndex, R1_A5_LowState, R1_A5_Num_Motors

    class ControladorSeguro(R1_A5_ArmController):
        """El controlador oficial, con 2 cambios: arranca sosteniendo la pose actual (no va a cero)
        y su límite de salto por defecto es el nuestro (el oficial: 30 rad/s)."""
        VEL = a.salto_max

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

    print("\n== Inicializando el controlador oficial R1_A5_ArmController (debug mode) ...", flush=True)
    print("   (la cabeza y la cintura van a cero en 3 s)", flush=True)
    arm = ControladorSeguro(motion_mode=False, simulation_mode=False)
    for idx in R1_A5_JointArmIndex:
        arm.msg.motor_cmd[idx].kp *= a.kp_escala
    print(f"   velocidad máx {a.vel:.2f} rad/s ({math.degrees(a.vel):.0f}°/s), kp × {a.kp_escala:.2f}, "
          f"salto máx {a.salto_max:.0f} rad/s")
    d_grav = m.createData()

    def gravedad(q):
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

    def monitor():
        n = 0
        lejos_desde = None
        while estado["parada"] is None:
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
            if motivo:
                estado["parada"] = motivo
                congelar()
                return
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
    print(f"\n== Secuencia: {' → '.join(p['nombre'] for p in validas)} → inicio  (×{a.ciclos})")
    print("   teclas: p = pausa, c = continuar, x = PARADA   (Ctrl+C = PARADA)\n", flush=True)
    try:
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
                f.write(f"Velocidad máx {a.vel} rad/s · kp × {a.kp_escala} · tolerancia de llegada {a.tol_llegada}° · "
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

        if a.sim:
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
