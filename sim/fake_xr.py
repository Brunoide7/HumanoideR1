#!/usr/bin/env python3
"""
Casco XR simulado para probar TODO el pipeline de xr_teleoperate sin Meta Quest.

Reemplaza únicamente la clase `TeleVuer` (la que habla WebXR con el casco) por
`FakeTeleVuer`, que genera poses de cabeza y controladores en convención OpenXR
(x derecha, y arriba, z hacia atrás) a partir de un guion de movimientos.
Todo lo demás es el código oficial: TeleVuerWrapper (cambios de base), IK
pinocchio/casadi del R1_A7 o R1_A5, R1_A7/A5_ArmController -> DDS -> simulador.

La imagen que xr_teleoperate le mandaría al casco se muestra en una ventana
OpenCV ("vista del casco") o se guarda en disco con --snapshot.

Uso:
    python fake_xr.py [--script reach|wave|idle] [--snapshot out.png] -- <args de teleop_hand_and_arm.py>
Ejemplo:
    python fake_xr.py -- --arm R1_A7 --sim --img-server-ip 127.0.0.1 --input-mode controller --headless
"""
import argparse
import os
import runpy
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TELEOP_DIR = os.path.join(os.path.dirname(HERE), "third_party", "xr_teleoperate", "teleop")

# Poses iniciales que usa televuer (OpenXR): cabeza a 1.5 m, controladores a 1.13 m
HEAD0 = np.array([0.0, 1.5, -0.2])
LEFT0 = np.array([-0.15, 1.13, -0.3])
RIGHT0 = np.array([0.15, 1.13, -0.3])


def _pose(p, R=None):
    T = np.eye(4)
    if R is not None:
        T[:3, :3] = R
    T[:3, 3] = p
    return T


def _rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def script_offsets(name, t):
    """Devuelve (offset_izq, offset_der, pitch_muñeca, trigger_izq, trigger_der) en OpenXR."""
    zero = np.zeros(3)
    if name == "idle":
        return zero, zero, 0.0, 0.0, 0.0
    if name == "wave":
        a = 0.08
        l = np.array([a * np.sin(t * 1.5), a * np.sin(t * 3.0) * 0.5 + 0.05, 0.0])
        r = np.array([a * np.sin(t * 1.5 + np.pi), 0.10 + a * np.sin(t * 3.0) * 0.5, -0.05])
        return l, r, 0.3 * np.sin(t), 0.0, 0.0
    # "reach": ciclo de 16 s -> extender ambas manos hacia la mesada, "agarrar", volver, círculo derecho
    T = t % 16.0
    fwd, down = 0.18, 0.10
    if T < 4:            # extender hacia adelante y abajo
        k = _smooth(T / 4)
        off = np.array([0, -down * k, -fwd * k])
        return off * [1, 1, 1], off, -0.3 * k, 0.0, 0.0
    if T < 6:            # cerrar (trigger)
        off = np.array([0, -down, -fwd])
        return off, off, -0.3, _smooth((T - 4) / 1), _smooth((T - 4) / 1)
    if T < 9:            # levantar
        k = _smooth((T - 6) / 3)
        off = np.array([0, -down + 0.15 * k, -fwd])
        return off, off, -0.3, 1.0, 1.0
    if T < 12:           # volver
        k = _smooth((T - 9) / 3)
        off = np.array([0, (-down + 0.15) * (1 - k), -fwd * (1 - k)])
        return off, off, -0.3 * (1 - k), 1.0 - k, 1.0 - k
    # círculo con la derecha (plano frontal)
    ph = (T - 12) / 4 * 2 * np.pi
    r = np.array([0.07 * np.sin(ph), 0.07 * (1 - np.cos(ph)), -0.05])
    return np.zeros(3), r, 0.0, 0.0, 0.0


class FakeTeleVuer:
    """Misma interfaz pública que televuer.TeleVuer."""

    def __init__(self, use_hand_tracking=False, binocular=True, img_shape=(480, 1280), display_fps=30.0,
                 display_mode="immersive", zmq=False, webrtc=False, webrtc_url=None,
                 cert_file=None, key_file=None, **_):
        if use_hand_tracking:
            print("[fake_xr] AVISO: usá --input-mode controller con el casco simulado (no genera 25 joints de mano)")
        self.script = os.environ.get("FAKE_XR_SCRIPT", "reach")
        self.snapshot = os.environ.get("FAKE_XR_SNAPSHOT")
        self.show = os.environ.get("FAKE_XR_SHOW", "1") == "1"
        self.t0 = time.time()
        self._img = None
        self._frames = 0
        self._last_snap = 0.0
        # controles
        for side in ("left", "right"):
            for k in ("trigger", "squeeze", "aButton", "bButton", "thumbstick"):
                setattr(self, f"{side}_ctrl_{k}", False)
            setattr(self, f"{side}_ctrl_triggerValue", 0.0)
            setattr(self, f"{side}_ctrl_squeezeValue", 0.0)
            setattr(self, f"{side}_ctrl_thumbstickValue", np.zeros(2))
            setattr(self, f"{side}_hand_positions", np.zeros((25, 3)))
            setattr(self, f"{side}_hand_orientations", np.tile(np.eye(3)[None], (25, 1, 1)))
            setattr(self, f"{side}_hand_pinch", False)
            setattr(self, f"{side}_hand_pinchValue", 10.0)
            setattr(self, f"{side}_hand_squeeze", False)
            setattr(self, f"{side}_hand_squeezeValue", 0.0)
        self.motion_data_ready = True
        print(f"[fake_xr] Casco simulado activo (guion='{self.script}'). Sin Quest: poses generadas por software.")

    # --- poses (se recalculan en cada lectura) ---
    def _offsets(self):
        return script_offsets(self.script, time.time() - self.t0)

    @property
    def head_pose(self):
        return _pose(HEAD0)

    @property
    def left_arm_pose(self):
        l, _, pitch, tl, _ = self._offsets()
        self.left_ctrl_triggerValue = tl
        self.left_ctrl_trigger = tl > 0.5
        return _pose(LEFT0 + l, _rot_x(pitch))

    @property
    def right_arm_pose(self):
        _, r, pitch, _, tr = self._offsets()
        self.right_ctrl_triggerValue = tr
        self.right_ctrl_trigger = tr > 0.5
        return _pose(RIGHT0 + r, _rot_x(pitch))

    # --- imagen hacia el casco ---
    def render_to_xr(self, img):
        self._img = img
        self._frames += 1
        now = time.time()
        if self.snapshot and now - self._last_snap > 1.0:
            import cv2
            cv2.imwrite(self.snapshot, img)
            self._last_snap = now
        if self.show:
            try:
                import cv2
                cv2.imshow("Vista del casco (simulada) - lo que ve el R1", img)
                cv2.waitKey(1)
            except Exception:
                self.show = False

    def close(self):
        try:
            import cv2
            cv2.destroyAllWindows()
        except Exception:
            pass


def _auto_start(delay):
    """Presiona 'r' vía IPC cuando el teleop está listo (equivale a tocar la tecla r)."""
    from teleop.utils.ipc import IPC_Client
    time.sleep(delay)
    c = IPC_Client()
    for _ in range(120):
        try:
            resp = c.send_data("CMD_START")
            if resp and resp.get("status") == "success":
                print(f"[fake_xr] start enviado (r): {resp}")
                return
        except Exception:
            pass
        time.sleep(1.0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--script", default="reach", choices=["reach", "wave", "idle"])
    ap.add_argument("--snapshot", default=None, help="guardar la vista del casco en este PNG (1 Hz)")
    ap.add_argument("--no-window", action="store_true")
    ap.add_argument("--no-auto-start", action="store_true", help="no presionar 'r' automáticamente")
    ap.add_argument("teleop_args", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    targs = [x for x in a.teleop_args if x != "--"]

    os.environ["FAKE_XR_SCRIPT"] = a.script
    os.environ["FAKE_XR_SHOW"] = "0" if a.no_window else "1"
    if a.snapshot:
        os.environ["FAKE_XR_SNAPSHOT"] = os.path.abspath(a.snapshot)

    sys.path.insert(0, os.path.dirname(TELEOP_DIR))
    sys.path.insert(0, TELEOP_DIR)
    import televuer.tv_wrapper as tvw
    tvw.TeleVuer = FakeTeleVuer          # <- único cambio: la entrada del casco

    if not a.no_auto_start:
        if "--ipc" not in targs:
            targs.append("--ipc")
        threading.Thread(target=_auto_start, args=(3.0,), daemon=True).start()

    os.chdir(TELEOP_DIR)
    sys.argv = [os.path.join(TELEOP_DIR, "teleop_hand_and_arm.py")] + targs
    runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()
