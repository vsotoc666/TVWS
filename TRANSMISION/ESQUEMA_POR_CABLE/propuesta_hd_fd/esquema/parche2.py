s=open("mk_v16b.py").read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]); s=s.replace(a,b)
def t(a,z,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:90]); i=s.index(a); j=s.index(z,i); s=s[:i]+b+s[j:]
r("con n ∈ 0..4 (H de 301 ms a 4.8 s). Cada salto por esta causa sube n en 1 (tope 4) después de calcular su H.","""con n ∈ 0..4. Cada salto por esta causa sube n en 1 (tope 4) después de calcular su H: 0.3, 0.6, 1.2 y 2.4 s.
   - **Tope: FD deshabilitado.** El salto que entra con n = 4 (le tocaría H = 4.8 s; es el 5.º si nada bajó n) deja **FD deshabilitado**: el enlace sigue en HD, también después de otros saltos, y el Gateway avisa al operador (evento `fd_deshabilitado`). FD solo se rearma a mano, y eso pone n = 0. El enlace no cesa.""")
t("   - [V `ESQ/ia18/back18.py` (B)",'\n""")',"""   - [V `ESQ/ia18/tope18.py`, `ESQ/ia18/logs/tope18.txt`, 400 corridas por celda; la última columna, `ESQ/ia18/back18.py`] Saltos en mediana (mín-máx si difieren):

     | Cliente | Saltos en 60 s / 10 min | Queda en HD a los | Tiempo en FD, 60 s / 10 min | Sin espera ni tope: saltos en 60 s / 10 min |
     |---|---|---|---|---|
     | Cumple | 0 / 0 | nunca | 99.8 / 100 % | 0 / 0 |
     | Nunca calla en FD, limpio en HD | **5 / 5** | **5.7 s** | 1.6 / 0.2 % | 203 / 2034 |
     | Falla 1 de cada 11 VS1 FD | **5 / 5** | **13.2 s** | 14.2 / 1.4 % | 33 / 332 |
     | Falla 1 de cada 30 VS1 FD | 5 / 5 | 27.5 s | 38 / 3.8 % | — |
     | **Falla 1 de cada 31 VS1 FD** | 11 (11-12) / **119** | **nunca** | 94 / 94 % | — |
     | Falla 1 de cada 40 VS1 FD | 9 / 93 (93-94) | nunca | 95 / 95 % | — |
     | Nunca calla, también en HD | 2 (2-3) / ídem | cese a los 0.5 s | ~0 % | 265 / 2648 |
     | 1 de cada 11, también en HD | 5 / 5 | 8.6 s, y cese a los 10.2 s | 8.5 / 0.9 % | 34 / 347 |

   - **El Cliente que cumple no llega al tope en 24 h:** 0 de 2000 corridas de 24 h, con Pfa de 10⁻⁴ por VS1 (la cota del detector) y suponiendo que toda falsa alarma arruina la extensión. n máximo: 2. Con ese supuesto pesimista hay 58 saltos por día (31-85). Con Pfa 10 veces mayor, 3 de 2000 llegan al tope.
   - **Lo que queda:** un Cliente que falla menos de 1 de cada 30 VS1 no llega al tope, porque cada racha de 30 limpias baja n: salta hasta ~12 veces por minuto sin fin. Se ve por la cuenta de eventos `extension_fallida`. La simulación supone que siempre hay un destino confirmado; si no lo hay, vale R13-3, y n, la espera y el estado de FD deshabilitado se conservan.
""")
r("espera de R11-5 en HD en el canal nuevo con n del par de nodos, cese","espera de R11-5 en HD en el canal nuevo con n del par de nodos, FD deshabilitado hasta rearme manual al llegar al tope, cese")
r("(referencia `ESQ/ia18/back18.py`):","(referencia `ESQ/ia18/tope18.py`):")
t("  - **Cliente que nunca calla en FD:** H = 70","  - **Cliente que cumple:**","""  - **Cliente que nunca calla en FD:** H = 70, 140, 280 y 560 ciclos, nunca menos, aunque cambie el canal. El 5.º salto deja FD deshabilitado en ≤ 6 s, con el evento `fd_deshabilitado`. **Exactamente 5 saltos en 60 s y en 10 min**, y el enlace sigue entregando datos en HD. En HD, 0 VS1 marcadas, también con 10 y 50 % de DL perdidos.
  - **Cliente que falla 1 de cada 11 VS1 FD:** 5 saltos y FD deshabilitado en ≤ 14 s.
  - **FD deshabilitado** se conserva en un salto por un primario y en un Targeted Rendezvous, y solo lo quita el rearme manual, que pone n = 0.
  - **Cliente que cumple, 24 h simuladas** con Pfa de 10⁻⁴ por VS1: nunca llega al tope (referencia: n máximo 2).
  - **Cliente que falla 1 de cada 31:** se reporta, sin exigir (referencia: 119 saltos en 10 min, sin llegar al tope).
""")
t("un Cliente que nunca calla en FD provoca 15 saltos","Si también contamina en HD","un Cliente que nunca calla en FD salta 5 veces y a los ~6 s queda en HD, con FD deshabilitado hasta el rearme manual y aviso al operador (`fd_deshabilitado`). **Queda:** uno que falla menos de 1 de cada 30 VS1 no llega al tope y salta hasta ~12 veces por minuto. Se vigila con `extension_fallida`. ")
r("n es del par de nodos. Con 3 eventos","n es del par de nodos. **En el tope de n, FD queda deshabilitado hasta el rearme manual y se avisa al operador; HD sigue.** Con 3 eventos")
t("[V] `back18.py`: Cliente que nunca calla",' |"',"[V] `tope18.py`: el que nunca calla y el que falla 1 de cada 11, 5 saltos y HD fijo a los 5.7 y 13.2 s; el que cumple, 0 de 2000 corridas de 24 h llegan al tope. El que falla 1 de cada 31 no llega nunca (119 saltos en 10 min)") if s.count('[V] `back18.py`: Cliente que nunca calla')==1 and ' |"' in s[s.index('[V] `back18.py`: Cliente que nunca calla'):][:260] else t("[V] `back18.py`: Cliente que nunca calla"," |\n","[V] `tope18.py`: el que nunca calla y el que falla 1 de cada 11, 5 saltos y HD fijo a los 5.7 y 13.2 s; el que cumple, 0 de 2000 corridas de 24 h llegan al tope. El que falla 1 de cada 31 no llega nunca (119 saltos en 10 min)")
r("(`back18.py` supone que siempre hay uno)","(`back18.py` y `tope18.py` suponen que siempre hay uno)"); r("18200 y 18300)","18200, 18300 y 18400)")
open("mk_v16b.py","w").write(s)
