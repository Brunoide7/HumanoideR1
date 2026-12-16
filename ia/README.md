# IA propia en el R1

Exploración de IA propia en el Unitree R1, avanzando de a poco. Arrancamos por lo que no mueve el robot.

## Hardware
- **Robot:** Jetson Orin de 100 TOPS (Orin NX 16 GB, a confirmar con `diagnostico.sh`). Acá corre la inferencia en el borde.
- **PC:** GPU RTX 5070 Ti (16 GB, arquitectura Blackwell). Se usa para entrenar y para la inferencia pesada por red.
  - Requiere PyTorch con CUDA ≥ 12.8: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`
  - Las ruedas viejas (cu118/cu121) no soportan sm_120 y fallan con "no kernel image".

## Etapas
| # | Etapa | ¿Mueve el robot? | Estado |
|---|-------|------------------|--------|
| 0 | Conocer la máquina: cámara, micrófono, parlante | No | **en curso** |
| 1 | Ver: YOLO + TensorRT, VLM chico ("¿qué ves?") | No | |
| 2 | Hablar: Whisper → LLM local → Piper (español, sin nube) | No | |
| 3 | LLM elige acciones de un catálogo cerrado (alto nivel) | Sí, bajo | |
| 4 | Ver + decidir + actuar (seguir mirada, señalar) | Sí | |
| 5 | Imitación con LeRobot (ACT), entrenado en la 5070 Ti | Sí | |
| 6 | VLA (SmolVLA/π0), RL en sim, LLM + política | Sí | |

En todas las etapas, medir la latencia, los FPS y el consumo en el Orin. Ese es el material para la tesis.

## Etapa 0: cómo correrla (en la Jetson del robot)
```bash
cd ia/etapa0
bash diagnostico.sh | tee diagnostico_$(hostname).txt
python3 camara.py
python3 audio.py              # si falla: arecord -l y probar --mic plughw:X,Y --canales 4
```
Subir `diagnostico_*.txt` y las capturas al repo. Con eso se elige el stack de la etapa 1.

**Notas**
- Si no aparece ningún `/dev/video*`, la cámara puede publicarse por DDS/ROS 2: revisar `ros2 topic list`.
- El micrófono y el parlante pueden estar detrás de un servicio de audio de Unitree en lugar de ALSA. El diagnóstico lo va a mostrar.
