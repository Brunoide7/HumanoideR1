#!/usr/bin/env python3
"""
Simulador MuJoCo del Unitree R1 (brazos A7 o A5, opción --arm) que se comporta como el robot real
frente a xr_teleoperate:

  * DDS (unitree_sdk2py, dominio 1 = modo --sim de xr_teleoperate):
      - suscribe  rt/lowcmd   (unitree_hg LowCmd_, 35 motores)          -> debug mode
      - suscribe  rt/arm_sdk  (mismo mensaje, brazos/cabeza/cintura)   -> motion mode: se mezcla con
                  el control "de Unitree" según mode_pr (0..100). Como el torso del sim está fijo, el
                  control de Unitree se simula como un PD que sostiene la pose inicial (no hay equilibrio).
      - publica   rt/lowstate (unitree_hg LowState_)
  * Cámara de cabeza estéreo servida con teleimager (ZMQ :55555, config :60000),
    igual que el servidor de imágenes que corre en el robot.

Así el mismo `teleop_hand_and_arm.py --arm R1_A7` (o `R1_A5`) funciona contra este simulador
(con --sim) o contra el robot real (sin --sim) sin tocar código.

Solo CPU: corre en una workstation sin placa de video.
"""
import argparse
import os
import sys
import threading
import time

import numpy as np
import mujoco
import mujoco.viewer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
XR = os.path.join(REPO, "third_party", "xr_teleoperate")
URDF = {"A7": os.path.join(XR, "assets", "r1", "r1_a7.urdf"),
        "A5": os.path.join(XR, "assets", "r1", "r1_a5.urdf")}

# ---- índice DDS (R1_A7_JointIndex / R1_A5_JointIndex en xr_teleoperate/teleop/robot_control/robot_arm.py) -> joint MuJoCo
DDS_TO_JOINT = {
    13: "waist_yaw_joint",
    15: "left_shoulder_pitch_joint", 16: "left_shoulder_roll_joint", 17: "left_shoulder_yaw_joint",
    18: "left_elbow_joint", 19: "left_wrist_roll_joint", 20: "left_wrist_pitch_joint", 21: "left_wrist_yaw_joint",
    22: "right_shoulder_pitch_joint", 23: "right_shoulder_roll_joint", 24: "right_shoulder_yaw_joint",
    25: "right_elbow_joint", 26: "right_wrist_roll_joint", 27: "right_wrist_pitch_joint", 28: "right_wrist_yaw_joint",
    29: "head_pitch_joint", 30: "head_yaw_joint",
}
# En A5 no existen las muñecas pitch/yaw (20, 21, 27, 28): el puente usa solo las juntas que tenga el modelo.
NUM_MOTORS = 35
# Pose "colgado": brazos caídos a los costados, como arranca el R1 real.
# Ángulos medidos en el robot el 1/12/2026 (respaldo, rt/lowstate), índice DDS -> rad.
POSE_COLGADO = {15: -0.05, 16: 0.05, 17: 0.15, 18: 1.30, 19: 0.43,
                22: -0.03, 23: 0.06, 24: -0.13, 25: 1.26, 26: 0.09}
WAIST_HEIGHT = 0.78          # altura aprox. del eje de cintura del R1 parado (m)
EYE_HALF_BASELINE = 0.032    # media distancia entre cámaras estéreo (m)


# ---------------------------------------------------------------------------
# Escena: R1 (torso fijo) + mesada de laboratorio con material
# ---------------------------------------------------------------------------
def build_model(cam_fovy: float, cam_pitch_deg: float = 30.0, arm: str = "A7") -> mujoco.MjModel:
    # MuJoCo descarta los <visual> del URDF por defecto: forzamos discardvisual=false
    urdf = open(URDF[arm]).read()
    mj_tag = (f'<mujoco><compiler meshdir="{os.path.join(XR, "assets", "r1")}" '
              f'discardvisual="false" balanceinertia="true" fusestatic="false"/></mujoco>')
    i = urdf.index("<robot"); j = urdf.index(">", i) + 1
    urdf = urdf[:j] + mj_tag + urdf[j:]
    tmp = os.path.join(HERE, f".r1_{arm.lower()}_mujoco.urdf")
    with open(tmp, "w") as f:
        f.write(urdf)
    spec = mujoco.MjSpec.from_file(tmp)
    spec.option.timestep = 0.002
    spec.visual.global_.offwidth = 1920
    spec.visual.global_.offheight = 1080


    root = spec.body("waist_yaw_link")
    root.pos = [0, 0, WAIST_HEIGHT]
    for j in spec.joints:
        j.armature = 0.01
        j.damping = [0.3, 0, 0]
        j.frictionloss = 0.05

    # Colores tipo R1 (gris claro / gris oscuro)
    for g in spec.geoms:
        g.rgba = [0.75, 0.76, 0.78, 1]
        g.contype = 0       # sin auto-colisiones del robot (v0)
        g.conaffinity = 0
    # Pero sí colisión de antebrazos/muñecas con objetos (contype 2)
    for name in ["left_wrist_yaw_link", "right_wrist_yaw_link", "left_wrist_pitch_link", "right_wrist_pitch_link",
                 "left_wrist_roll_link", "right_wrist_roll_link"]:
        body = spec.body(name)
        if body is None:          # A5: no tiene muñeca pitch/yaw
            continue
        for g in body.geoms:
            g.contype = 2
            g.conaffinity = 1

    wb = spec.worldbody
    spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX,
                     builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
                     rgb1=[0.85, 0.88, 0.92], rgb2=[0.45, 0.5, 0.58], width=256, height=256)
    spec.visual.headlight.ambient = [0.35, 0.35, 0.35]
    spec.visual.headlight.diffuse = [0.4, 0.4, 0.4]

    # Piso, luces
    tex = spec.add_texture(name="grid", type=mujoco.mjtTexture.mjTEXTURE_2D,
                           builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
                           rgb1=[0.82, 0.84, 0.86], rgb2=[0.74, 0.76, 0.78], width=512, height=512)
    mat = spec.add_material(name="floor")
    mat.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "grid"
    mat.texrepeat = [8, 8]
    wb.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[5, 5, 0.05], material="floor",
                contype=1, conaffinity=3)
    wb.add_light(pos=[0.5, 0, 3.0], dir=[0, 0, -1], diffuse=[0.7, 0.7, 0.7], castshadow=True)
    wb.add_light(pos=[1.5, 1.5, 2.5], dir=[-0.5, -0.5, -1], diffuse=[0.35, 0.35, 0.35], castshadow=False)

    # Piernas/pedestal simplificados (solo visual: el modelo de brazos no trae piernas)
    wb.add_geom(type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.09, (WAIST_HEIGHT - 0.06) / 2, 0],
                pos=[0, 0, (WAIST_HEIGHT - 0.06) / 2], rgba=[0.25, 0.26, 0.28, 1], contype=0, conaffinity=0)

    # Mesada de laboratorio
    T_X, T_H = 0.30, 0.66            # distancia al robot / altura de mesada
    bench = wb.add_body(name="bench", pos=[T_X + 0.25, 0, 0])
    bench.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.3, 0.6, 0.02], pos=[0, 0, T_H - 0.02],
                   rgba=[0.93, 0.93, 0.95, 1], contype=1, conaffinity=3, friction=[1, 0.01, 0.001])
    for sx in (-1, 1):
        for sy in (-1, 1):
            bench.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.02, 0.02, (T_H - 0.04) / 2],
                           pos=[sx * 0.27, sy * 0.57, (T_H - 0.04) / 2], rgba=[0.3, 0.3, 0.32, 1])

    def free_obj(name, pos, geoms):
        b = wb.add_body(name=name, pos=pos)
        b.add_freejoint(name=name + "_free")
        for kw in geoms:
            kw = {**dict(contype=1, conaffinity=3, friction=[1.2, 0.01, 0.001]), **kw}
            b.add_geom(**kw)
        return b

    top = T_H
    # Vasos de precipitado (cilindros translúcidos con "líquido")
    for i, (y, col) in enumerate([(0.18, [0.2, 0.5, 1.0, 0.85]), (-0.18, [0.9, 0.3, 0.2, 0.85]),
                                  (0.0, [0.3, 0.85, 0.35, 0.85])]):
        free_obj(f"beaker_{i}", [T_X + 0.08, y, top + 0.05], [
            dict(type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.035, 0.05, 0], rgba=[0.85, 0.9, 0.95, 0.35], mass=0.12),
            dict(type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.032, 0.03, 0], pos=[0, 0, -0.018], rgba=col,
                 mass=0.05, contype=0, conaffinity=0),
        ])
    # Gradilla con tubos de ensayo
    rack = wb.add_body(name="rack", pos=[T_X + 0.22, 0.0, top + 0.03])
    rack.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.03, 0.12, 0.03], rgba=[0.95, 0.95, 0.97, 1],
                  contype=1, conaffinity=3)
    for k, y in enumerate([-0.08, -0.03, 0.03, 0.08]):
        free_obj(f"tube_{k}", [T_X + 0.22, y, top + 0.11], [
            dict(type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[0.008, 0.05, 0], rgba=[0.9, 0.95, 1, 0.5], mass=0.02),
        ])
    # Cubo "reactivo" para agarre fácil
    free_obj("cube", [T_X + 0.02, 0.32, top + 0.025], [
        dict(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.025, 0.025, 0.025], rgba=[1.0, 0.75, 0.1, 1], mass=0.05),
    ])

    # Cámaras de cabeza (estéreo). En MuJoCo la cámara mira a -z con +y arriba;
    # xyaxes = (0,-1,0),(0,0,1) => mira hacia +x del link (adelante).
    # cam_pitch inclina la vista hacia abajo (el controlador R1_A7 deja la cabeza fija en 0).
    head = spec.body("head_yaw_link")
    sp, cp = np.sin(np.radians(cam_pitch_deg)), np.cos(np.radians(cam_pitch_deg))
    for side, dy in (("left", EYE_HALF_BASELINE), ("right", -EYE_HALF_BASELINE)):
        head.add_camera(name=f"head_{side}", pos=[0.07, dy, 0.0], xyaxes=[0, -1, 0, sp, 0, cp], fovy=cam_fovy)
    # Cámara de "espectador" para el visor de escritorio / gemelo digital
    wb.add_camera(name="spectator", pos=[1.9, -1.3, 1.6], xyaxes=[0.57, 0.82, 0, -0.35, 0.24, 0.9])

    return spec.compile()


# ---------------------------------------------------------------------------
# Puente DDS: rt/lowcmd -> PD -> MuJoCo ; MuJoCo -> rt/lowstate
# ---------------------------------------------------------------------------
class DDSBridge:
    def __init__(self, model, data, domain_id, interface):
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
        from unitree_sdk2py.idl.unitree_hg.msg.dds_ import LowCmd_, LowState_
        from unitree_sdk2py.idl.default import unitree_hg_msg_dds__LowState_
        from unitree_sdk2py.utils.crc import CRC

        self.m, self.d = model, data
        self.lock = threading.Lock()
        self.crc = CRC()
        ChannelFactoryInitialize(domain_id, interface)

        # dds index -> (qposadr, dofadr, effort limit)
        self.map = {}
        for idx, jname in DDS_TO_JOINT.items():
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, jname)
            if jid < 0:           # junta que no existe en esta variante (A5)
                continue
            lim = model.jnt_actfrcrange[jid][1] if model.jnt_actfrclimited[jid] else 80.0
            self.map[idx] = (model.jnt_qposadr[jid], model.jnt_dofadr[jid], lim if lim > 0 else 80.0)

        # comando actual: por defecto mantener la pose inicial con PD suave
        self.q_des = np.zeros(NUM_MOTORS)
        self.dq_des = np.zeros(NUM_MOTORS)
        self.kp = np.zeros(NUM_MOTORS)
        self.kd = np.zeros(NUM_MOTORS)
        self.tau = np.zeros(NUM_MOTORS)
        for idx, (qa, _, _) in self.map.items():
            self.q_des[idx] = data.qpos[qa]
            self.kp[idx], self.kd[idx] = 60.0, 2.0
        self.last_cmd_time = None
        self.cmd_count = 0

        # motion mode (rt/arm_sdk): comando aparte + peso de mezcla (mode_pr / 100)
        self.sdk_q = self.q_des.copy()
        self.sdk_dq = np.zeros(NUM_MOTORS)
        self.sdk_kp = np.zeros(NUM_MOTORS)
        self.sdk_kd = np.zeros(NUM_MOTORS)
        self.sdk_tau = np.zeros(NUM_MOTORS)
        self.sdk_w = 0.0
        self.sdk_count = 0

        self.state = unitree_hg_msg_dds__LowState_()
        self.state.mode_machine = 1
        self.pub = ChannelPublisher("rt/lowstate", LowState_)
        self.pub.Init()
        self.sub = ChannelSubscriber("rt/lowcmd", LowCmd_)
        self.sub.Init(self._on_lowcmd, 10)
        self.sub_sdk = ChannelSubscriber("rt/arm_sdk", LowCmd_)
        self.sub_sdk.Init(self._on_arm_sdk, 10)

    def _on_arm_sdk(self, msg):
        with self.lock:
            for idx in self.map:
                mc = msg.motor_cmd[idx]
                if mc.mode == 0:
                    continue
                self.sdk_q[idx], self.sdk_dq[idx] = mc.q, mc.dq
                self.sdk_kp[idx], self.sdk_kd[idx], self.sdk_tau[idx] = mc.kp, mc.kd, mc.tau
            w = float(np.clip(msg.mode_pr / 100.0, 0.0, 1.0))
            if (w > 0) != (self.sdk_w > 0):
                print(f"[r1_sim] rt/arm_sdk: peso {'tomado' if w > 0 else 'liberado'} ({msg.mode_pr})", flush=True)
            self.sdk_w = w
            self.sdk_count += 1

    def _on_lowcmd(self, msg):
        with self.lock:
            for idx in self.map:
                mc = msg.motor_cmd[idx]
                if mc.mode == 0:
                    continue
                self.q_des[idx], self.dq_des[idx] = mc.q, mc.dq
                self.kp[idx], self.kd[idx], self.tau[idx] = mc.kp, mc.kd, mc.tau
            self.last_cmd_time = time.time()
            self.cmd_count += 1

    def apply_control(self):
        d = self.d
        d.qfrc_applied[:] = 0
        with self.lock:
            w = self.sdk_w
            for idx, (qa, da, lim) in self.map.items():
                t = self.tau[idx] + self.kp[idx] * (self.q_des[idx] - d.qpos[qa]) + self.kd[idx] * (self.dq_des[idx] - d.qvel[da])
                if w > 0:
                    t_sdk = (self.sdk_tau[idx] + self.sdk_kp[idx] * (self.sdk_q[idx] - d.qpos[qa])
                             + self.sdk_kd[idx] * (self.sdk_dq[idx] - d.qvel[da]))
                    t = (1 - w) * t + w * t_sdk
                d.qfrc_applied[da] = np.clip(t, -lim, lim)
            # gravedad compensada "de fábrica" como hace el firmware con tau ff ~0:
            # no la compensamos: el PD con kp alto de xr_teleoperate la absorbe (igual que en el real)

    def publish_state(self, tick):
        d, s = self.d, self.state
        for idx, (qa, da, _) in self.map.items():
            ms = s.motor_state[idx]
            ms.q = float(d.qpos[qa])
            ms.dq = float(d.qvel[da])
            ms.tau_est = float(d.qfrc_applied[da])
        s.imu_state.quaternion = [1.0, 0.0, 0.0, 0.0]
        s.tick = tick
        s.crc = self.crc.Crc(s)
        self.pub.Write(s)


# ---------------------------------------------------------------------------
# Cámara de cabeza servida por teleimager (mismo protocolo que el robot real)
# ---------------------------------------------------------------------------
def make_image_server(eye_h, eye_w, fps, webrtc):
    import teleimager.server as tis

    tis.reload_uvcvideo_module = lambda: None   # no tocar el driver de la webcam de la PC

    class SimCamera(tis.BaseCamera):
        """Cámara cuyo frame lo empuja el loop de simulación."""
        def __init__(self, cam_topic, cfg):
            super().__init__(cam_topic, cfg)
            self._new = threading.Event()
            self._bgr = None

        def __str__(self):
            return f"SimCamera({self._cam_topic})"

        def push(self, bgr):
            self._bgr = bgr
            self._new.set()

        def _update_frame(self):
            if not self._new.wait(timeout=0.5):
                return
            self._new.clear()
            bgr = np.ascontiguousarray(self._bgr)
            if self._enable_zmq:
                self._zmq_buffer.write(tis._turbojpeg.encode(bgr, quality=85))
            if self._enable_webrtc and self._webrtc_connected.is_set():
                self._webrtc_buffer.write(tis.av.VideoFrame.from_ndarray(bgr, format="bgr24"))
            self._ready.set()

        def release(self):
            pass

    cfg = {
        "webrtc": {"bitrate": {"min": 2_000_000, "default": 5_000_000, "max": 12_000_000}, "gop_length": None},
        "camera": {
            "head_camera": {
                "enable_zmq": True, "zmq_port": 55555,
                "enable_webrtc": bool(webrtc), "webrtc_port": 60001, "webrtc_codec": "h264",
                "type": "sim", "image_shape": [eye_h, eye_w * 2], "binocular": True, "fps": fps,
            },
            # xr_teleoperate espera estas claves aunque el R1 no tenga cámaras de muñeca
            "left_wrist_camera": {"enable_zmq": False, "zmq_port": 55556, "enable_webrtc": False,
                                  "webrtc_port": 60002, "type": "sim", "image_shape": [480, 640],
                                  "binocular": False, "fps": fps},
            "right_wrist_camera": {"enable_zmq": False, "zmq_port": 55557, "enable_webrtc": False,
                                   "webrtc_port": 60003, "type": "sim", "image_shape": [480, 640],
                                   "binocular": False, "fps": fps},
        },
    }
    server = tis.TeleImageServer(cfg)          # el tipo "sim" se saltea en __init__ ...
    cam = SimCamera("head_camera", cfg["camera"]["head_camera"])
    server._cameras["head_camera"] = cam       # ... y lo inyectamos acá
    return server, cam


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", choices=["A7", "A5"], default="A7", help="variante de brazo (nuestro R1 es A5)")
    ap.add_argument("--pose-inicial", choices=["cero", "colgado"], default="cero",
                    help="cero = todas las articulaciones en 0 (codo a 90°, mano adelante); "
                         "colgado = brazos caídos como arranca el robot real")
    ap.add_argument("--domain", type=int, default=1, help="DDS domain (1 = modo --sim de xr_teleoperate)")
    ap.add_argument("--iface", default=None, help="interfaz de red DDS (None = autodetectar; ojo: lo no tiene multicast)")
    ap.add_argument("--eye", default="480x640", help="resolución por ojo HxW")
    ap.add_argument("--fovy", type=float, default=75.0, help="FOV vertical de la cámara de cabeza (grados)")
    ap.add_argument("--cam-pitch", type=float, default=30.0, help="inclinación de la cámara de cabeza hacia abajo (grados)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--webrtc", action="store_true", help="publicar también por WebRTC (requiere certificados)")
    ap.add_argument("--no-viewer", action="store_true", help="sin ventanas (headless)")
    ap.add_argument("--mj-viewer", action="store_true",
                    help="visor interactivo de MuJoCo (desactiva la cámara: en GPUs integradas ambos se traban)")
    ap.add_argument("--no-camera", action="store_true", help="sin servidor de imágenes")
    args = ap.parse_args()
    eye_h, eye_w = map(int, args.eye.split("x"))
    if args.mj_viewer:
        args.no_camera = True

    model = build_model(args.fovy, args.cam_pitch, args.arm)
    data = mujoco.MjData(model)
    if args.pose_inicial == "colgado":
        for idx, q in POSE_COLGADO.items():
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, DDS_TO_JOINT[idx])
            if jid >= 0:
                data.qpos[model.jnt_qposadr[jid]] = q
    mujoco.mj_forward(model, data)
    qpos0 = data.qpos.copy()
    print(f"[r1_sim] R1 {args.arm}, pose inicial '{args.pose_inicial}': modelo OK: {model.nq} qpos, {model.nbody} cuerpos, dt={model.opt.timestep}", flush=True)

    bridge = DDSBridge(model, data, args.domain, args.iface)
    print(f"[r1_sim] DDS dominio {args.domain} en '{args.iface}': sub rt/lowcmd y rt/arm_sdk, pub rt/lowstate", flush=True)

    # Objetos libres (para resetear la mesada con la tecla 'o')
    free_q = [model.jnt_qposadr[j] for j in range(model.njnt) if model.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]
    free_v = [model.jnt_dofadr[j] for j in range(model.njnt) if model.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]

    def reset_objects():
        for qa, va in zip(free_q, free_v):
            data.qpos[qa:qa + 7] = qpos0[qa:qa + 7]
            data.qvel[va:va + 6] = 0
        print("[r1_sim] mesada reseteada", flush=True)

    server = cam = None
    renderer = None
    need_render = not args.no_camera or not args.no_viewer
    if need_render and not args.mj_viewer:
        renderer = mujoco.Renderer(model, eye_h, eye_w)     # UN solo contexto GL para todo
    cam_l = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "head_left")
    cam_r = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "head_right")
    cam_s = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "spectator")
    if not args.no_camera:
        server, cam = make_image_server(eye_h, eye_w, args.fps, args.webrtc)
        print(f"[r1_sim] cámara de cabeza estéreo {eye_h}x{eye_w * 2} @ {args.fps} fps -> teleimager ZMQ :55555 (config :60000)", flush=True)

    show_window = not args.no_viewer and not args.mj_viewer
    if show_window:
        import cv2
        print("[r1_sim] ventana: izquierda = espectador, derecha = ojo izq. del robot | teclas: o = resetear mesada, q/ESC = salir", flush=True)

    viewer = None
    if args.mj_viewer:
        viewer = mujoco.viewer.launch_passive(model, data, show_left_ui=False, show_right_ui=False)
        viewer.cam.lookat[:] = [0.45, 0, 0.8]
        viewer.cam.distance, viewer.cam.azimuth, viewer.cam.elevation = 2.4, 145, -20

    started = False
    dt = model.opt.timestep
    render_period = 1.0 / args.fps
    viewer_period = 1.0 / 60
    t0 = time.perf_counter()
    next_render = next_view = next_log = t0
    step = 0
    running = True
    try:
        while running and (viewer is None or viewer.is_running()):
            now = time.perf_counter()
            # física en tiempo real: ponerse al día con el reloj (el render no la frena)
            target = int((now - t0) / dt)
            if target - step > 250:       # atraso > 0.5 s: no intentar recuperar
                step = target - 250
                t0 = now - target * dt
            if step >= target:
                time.sleep(0.0005)
                continue
            while step < target:
                bridge.apply_control()
                mujoco.mj_step(model, data)
                step += 1
                bridge.publish_state(step)    # ~500 Hz
            sim_t = step * dt

            if renderer is not None and now >= next_render:
                next_render = now + render_period
                left = right = None
                if not args.no_camera:
                    renderer.update_scene(data, camera=cam_l)
                    left = renderer.render()
                    renderer.update_scene(data, camera=cam_r)
                    right = renderer.render()
                    bgr = np.concatenate([left, right], axis=1)[:, :, ::-1]
                    cam.push(bgr)
                    if not started:
                        server.start()    # requiere el primer frame
                        started = True
                frame_i = getattr(main, "_frame_i", 0) + 1
                main._frame_i = frame_i
                if show_window and (frame_i % 2 == 0 or args.no_camera):   # espectador a la mitad de fps
                    renderer.update_scene(data, camera=cam_s)
                    spec_img = renderer.render()
                    panel = spec_img if left is None else np.concatenate([spec_img, left], axis=1)
                    cv2.imshow("R1 sim - CUDAR", np.ascontiguousarray(panel[:, :, ::-1]))
                    k = cv2.waitKey(1) & 0xFF
                    if k in (ord("q"), 27):
                        running = False
                    elif k == ord("o"):
                        reset_objects()

            if viewer is not None and now >= next_view:
                next_view = now + viewer_period
                viewer.sync()

            if now >= next_log:
                next_log = now + 5.0
                age = "nunca" if bridge.last_cmd_time is None else f"hace {time.time() - bridge.last_cmd_time:.2f}s"
                print(f"[r1_sim] t={sim_t:7.1f}s  lowcmd recibidos={bridge.cmd_count} (último {age})  "
                      f"arm_sdk recibidos={bridge.sdk_count} (peso {bridge.sdk_w * 100:.0f})", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        if server is not None:
            server.stop()
        if viewer is not None:
            viewer.close()
        print("[r1_sim] fin", flush=True)


if __name__ == "__main__":
    main()
