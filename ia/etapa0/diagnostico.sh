#!/usr/bin/env bash
# Etapa 0 - Diagnóstico de la Jetson del R1.
# Uso:  bash diagnostico.sh | tee diagnostico_$(hostname).txt
# No modifica nada: solo lee información del sistema.

sec() { printf '\n===== %s =====\n' "$1"; }
try() { "$@" 2>/dev/null || echo "(no disponible: $1)"; }

sec "Sistema"
uname -a
try cat /etc/os-release | grep -E '^(NAME|VERSION)='
try cat /etc/nv_tegra_release
try dpkg-query -W -f='JetPack: ${Version}\n' nvidia-jetpack

sec "Modelo de módulo / modo de energía"
try cat /proc/device-tree/model; echo
try sudo -n nvpmodel -q

sec "CPU / RAM / disco"
nproc
free -h
df -h / | tail -1

sec "CUDA / TensorRT / cuDNN"
try nvcc --version | tail -2
try dpkg -l | grep -E 'tensorrt|cudnn' | awk '{print $2, $3}' | head -n 10

sec "Python y librerías de IA"
python3 --version
python3 - <<'PY'
import importlib
for m in ["numpy", "cv2", "torch", "torchvision", "tensorrt", "onnxruntime", "sounddevice", "pyrealsense2"]:
    try:
        mod = importlib.import_module(m)
        extra = ""
        if m == "torch":
            extra = f" | CUDA disponible: {mod.cuda.is_available()}"
        print(f"  {m:14s} {getattr(mod, '__version__', '?')}{extra}")
    except Exception as e:
        print(f"  {m:14s} NO ({type(e).__name__})")
PY

sec "Cámaras (V4L2)"
ls -l /dev/video* 2>/dev/null || echo "Sin /dev/video*"
try v4l2-ctl --list-devices
try lsusb

sec "Audio (ALSA)"
try arecord -l
try aplay -l

sec "Red"
ip -brief addr
try ros2 --help >/dev/null && echo "ROS 2 presente: ${ROS_DISTRO:-sin source}"
