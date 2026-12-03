"""¿Quién escucha y quién publica cada topic en la red del robot? SOLO ESCUCHA (descubrimiento DDS).

Sirve para saber si el firmware del robot tiene a alguien leyendo rt/arm_sdk: si nadie lo lee,
lo que publiquemos ahí se pierde. Muestra, para cada programa de la red (máquina y proceso),
qué topics lee y cuáles escribe.

Uso (en la Jetson):  bash ~/o2/o2_brazos/jetson/correr.sh robot_real/quien_escucha.py eth10
                     ... quien_escucha.py eth10 --todos     (todos los topics, no solo los de motores)
"""
import argparse
import time
from collections import defaultdict

from cyclonedds.builtin import (BuiltinDataReader, BuiltinTopicDcpsParticipant,
                                BuiltinTopicDcpsPublication, BuiltinTopicDcpsSubscription)
from cyclonedds.core import Policy
from unitree_sdk2py.core.channel import ChannelFactory, ChannelFactoryInitialize

p = argparse.ArgumentParser()
p.add_argument("interfaz")
p.add_argument("--seg", type=float, default=6.0)
p.add_argument("--todos", action="store_true", help="mostrar todos los topics")
p.add_argument("--dominio", type=int, default=0)
a = p.parse_args()
ChannelFactoryInitialize(a.dominio, a.interfaz)
dp = ChannelFactory()._ChannelFactory__participant

lectores = {
    "part": BuiltinDataReader(dp, BuiltinTopicDcpsParticipant),
    "pub": BuiltinDataReader(dp, BuiltinTopicDcpsPublication),
    "sub": BuiltinDataReader(dp, BuiltinTopicDcpsSubscription),
}
participantes, escribe, lee = {}, defaultdict(set), defaultdict(set)


def propiedades(qos):
    d = {}
    try:
        for pol in qos:
            if isinstance(pol, Policy.Property):
                d[pol.key] = pol.value
    except Exception:
        pass
    return d


print(f"Escuchando el descubrimiento DDS {a.seg:.0f} s ...")
t0 = time.time()
while time.time() - t0 < a.seg:
    for s in lectores["part"].take(N=200):
        pr = propiedades(s.qos)
        participantes[str(s.key)] = f"{pr.get('__Hostname', '?')}/{pr.get('__ProcessName', '?')} (pid {pr.get('__Pid', '?')})"
    for s in lectores["pub"].take(N=500):
        escribe[s.topic_name].add(str(s.participant_key))
    for s in lectores["sub"].take(N=500):
        lee[s.topic_name].add(str(s.participant_key))
    time.sleep(0.2)


def quien(k):
    return participantes.get(k, k[:13] + "…")


claves = ("arm", "sdk", "lowcmd", "lowstate", "motor", "hand", "dex", "sport", "loco")
topics = sorted(set(escribe) | set(lee))
print(f"\n{len(participantes)} programas en la red, {len(topics)} topics.\n")
print("Programas:")
for k, v in sorted(participantes.items(), key=lambda x: x[1]):
    print(f"   {v}" + ("   ← este diagnóstico" if k == str(dp.guid) else ""))
print()
for t in topics:
    if not a.todos and not any(c in t.lower() for c in claves):
        continue
    w = [quien(k) for k in escribe.get(t, ()) if k != str(dp.guid)]
    r = [quien(k) for k in lee.get(t, ()) if k != str(dp.guid)]
    print(f"{t}")
    print(f"   escriben: {', '.join(sorted(set(w))) or '(nadie)'}")
    print(f"   leen:     {', '.join(sorted(set(r))) or '(nadie)'}")

print()
if "rt/arm_sdk" not in topics or not [k for k in lee.get("rt/arm_sdk", ()) if k != str(dp.guid)]:
    print(">>> NADIE lee rt/arm_sdk: el firmware no lo está escuchando. Lo que publiquemos ahí se pierde.")
else:
    print(">>> Alguien lee rt/arm_sdk (ver arriba quién).")
