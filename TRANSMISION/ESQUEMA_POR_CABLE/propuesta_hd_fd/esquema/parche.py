s=open("mk_v16b.py").read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
r('"**(§30-5: el backoff se retira; ya no hay caída a HD por contaminación)**"','"**(§30-5: la espera vale, pero ahora se cumple en HD en el canal nuevo, después del salto; reglas en §9.2, punto 8)**"')
r('"**(§30-5: retirado)**"','"**(§30-5: vigente; la espera se cumple en HD en el canal nuevo y n sobrevive al salto)**"')
i=s.index("  - **Riesgo que queda declarado:** un Cliente que nunca calla"); j=s.index('""")',i)
s=s[:i]+"""  - **Después del salto por extensión fallida, el enlace arranca en HD en el canal nuevo y espera antes de habilitar FD** (R11-5, punto 8 de abajo). Cada extensión fallida registra un evento `extension_fallida`."""+s[j:]
i=s.index('tramo("8. **(v10, R10-5; corregido en la v11'); j=s.index("# --- L_p y tabla")
s=s[:i]+'''tramo("8. **(v10, R10-5; corregido en la v11 como R11-5) Vuelta a FD","   - **(v11) n baja de 1 en 1:**","""8. **(R11-5, restaurado en §30-5) Vuelta a FD después de un salto por extensión fallida.**
   - La extensión fallida dispara D1 directo. En el canal nuevo el enlace arranca en **HD** y no habilita FD durante **H = 70·2^n ciclos** desde el primer DL en ese canal, con n ∈ 0..4 (H de 301 ms a 4.8 s). Cada salto por esta causa sube n en 1 (tope 4) después de calcular su H.
   - **n es del par de nodos, no del canal:** lo lleva el Gateway y sobrevive al salto y al Targeted Rendezvous. Solo vuelve a 0 al bajar de a 1 (punto siguiente) o al reiniciar la sesión a mano. Un salto por un primario no cambia n.
""")
rep("Qué corta la racha:** cualquier VS1 FD marcada por el detector, la resuelva o no la extensión.","Qué corta la racha:** cualquier VS1 FD marcada por el detector, la resuelva o no la extensión. Un salto por un primario no la corta.")
rep("Las caídas a HD por otras causas (gate de FD, §9.6; re-estimación)","Los pasos a HD por otras causas (gate de FD, §9.6; re-estimación)")
rep("no es una caída por contaminación, no cambia n,","no cambia n,")
rep("   - Pasado H, vuelve a FD con la secuencia normal:","   - Pasado H, y si cumple el gate de §9.6, vuelve a FD con la secuencia normal:")
tramo("   - [V `ESQ/modo12.py` (copia","**Evacuación con el cambio de modo (R9-8;","""   - **En HD el mismo Cliente no contamina** si respeta "UL k solo tras DL k": la VS1 HD omite los 2 DL, así que no hay UL que transmitir aunque ignore el calendario. [V `ESQ/ia18/back18.py` (A)] 0 de 4000 VS1 con UL dentro del silencio, con 0, 10 y 50 % de DL perdidos. En FD, 4000 de 4000.
   - **Final para el que también contamina en HD.** Hay dos formas: transmite sin haber recibido DL (extensión fallida en HD), o deja el TX habilitado y su fuga da L_DC > 20 dB (A no libre solo por la guarda, con la CNN en libre). El Gateway cuenta m = eventos de estas dos clases **en HD**; 30 VS1 HD limpias seguidas ponen m = 0. **Con m = 3 no salta: deja de emitir, no entra en Targeted Rendezvous y avisa al operador** (evento `enlace_detenido_contaminacion`). Solo se rearma a mano. El Gateway calla, pero no puede callar a un Cliente que transmite sin recibir DL: por eso el aviso pide apagarlo.
   - [V `ESQ/ia18/back18.py` (B), `ESQ/ia18/logs/back18.txt`, 400 corridas por celda] Saltos (mediana, y mín-máx si difieren) y tiempo en FD:

     | Cliente | Saltos en 60 s | Saltos en 10 min | Tiempo en FD, 60 s / 10 min | Sin la espera: saltos en 60 s / 10 min |
     |---|---|---|---|---|
     | Cumple | 0 | 0 | 99.8 / 100 % | 0 / 0 |
     | Cumple, con falsas alarmas de 10⁻⁴ por VS1 y suponiendo que toda falsa alarma arruina la extensión | 0 (0-1) | 0 (0-4) | 99.8 / 100 % | 0 / 0 |
     | Falla 1 de cada 11 VS1 FD | 12 | 94 | 34 / 27 % | 33 / 332 |
     | Nunca calla en FD, limpio en HD | **15** | **123** | 4.9 / 4.0 % | 203 / 2034 |
     | Nunca calla, también en HD | 2 (2-3) y cese a los 0.6 s (máx 1.0) | ídem | ~0 % | 265 / 2648 |
     | 1 de cada 11, también en HD | 5 y cese a los 10.2 s (máx 10.6) | ídem | 8.5 / 0.9 % | 34 / 347 |

   - **Lo que queda:** con el Cliente que nunca calla en FD, los saltos no se agotan: siguen a ~12 por minuto (uno cada ~5 s, con n en el tope), y en HD entre medio hay ~32 VS1 limpias que sensan el canal. La simulación supone que siempre hay un destino confirmado. Si no lo hay, vale R13-3 y la espera H se cumple igual en el canal donde se reencuentren.

""")

'''+s[j:]
r('y vuelta a FD en la Prueba 18 (la VS1 HD en j+18 se retira, §30-5) |','y vuelta a FD en la Prueba 18 (la VS1 HD en j+18 se retira, §30-5) |')
r("captura con el TX deshabilitado en HD (el backoff de R11-5 se retira, §30-5) |","captura con el TX deshabilitado en HD, backoff de R11-5 (la espera se cumple en el canal nuevo, §30-5) |")
r("D1 directo con la extensión fallida, sin backoff ni VS1 HD repetida;","D1 directo con la extensión fallida, espera de R11-5 en HD en el canal nuevo con n del par de nodos, cese con 3 eventos en HD, sin VS1 HD repetida;")
r("en la VS1 FD, R8-4 (extensión y, si falla, **(§30-5)** D1 directo),\")","en la VS1 (FD o HD), R8-4 (extensión y, si falla, **(§30-5)** D1 directo),\")")
i=s.index('linea("- **(v10) Vuelta a FD sin oscilación (R10-5):**"'); j=s.index("\n",i)
s=s[:i]+'''linea("- **(v10) Vuelta a FD sin oscilación (R10-5):**","""- **(R11-5, §30-5) Vuelta a FD sin oscilación, con salto.** Cada extensión fallida termina en D1 en ≤ 277.0 ms y el enlace arranca en HD en el canal nuevo. Se corren 60 s y 10 min (referencia `ESQ/ia18/back18.py`):
  - **Cliente que nunca calla en FD:** H = 70, 140, 280, 560 y 1120 ciclos, nunca menos, aunque cambie el canal. ≤ 16 saltos en 60 s y ≤ 125 en 10 min. En HD, 0 VS1 marcadas, también con 10 y 50 % de DL perdidos.
  - **Cliente que falla 1 de cada 11 VS1 FD:** ≤ 13 saltos en 60 s y ≤ 100 en 10 min.
  - **Cliente que cumple:** 0 saltos por esta causa y FD en ≥ 99 % del tiempo.
  - **Cliente que también contamina en HD** (UL sin DL, o fuga con L_DC > 20 dB y la CNN en libre): al 3.er evento en HD sin 30 VS1 HD limpias seguidas entre medio, el Gateway deja de emitir en ≤ 277 ms desde la VS1 programada, no entra en Targeted Rendezvous y emite `enlace_detenido_contaminacion`. Con un Cliente que contamina siempre, ≤ 3 saltos antes del cese.
  - **n sobrevive** al salto y a un Targeted Rendezvous intermedio. Un salto por un primario no cambia n ni corta la racha. Cada 30 VS1 FD limpias seguidas bajan n en 1.
  - La prueba falla si se quita la espera: tiene que verse ~200 saltos en 60 s.""")'''+s[j:]
i=s.index('linea("  - **(v12)** El paso a HD planificado y la vuelta a FD no cambian n"'); j=s.index("\n",i); s=s[:i]+s[j+1:]
i=s.index("| Saltos por extensión fallida |"); j=s.index('")',i)
s=s[:i]+"| Saltos por extensión fallida | **(§30-5)** Con la espera de R11-5, un Cliente que nunca calla en FD provoca 15 saltos en 60 s y 123 en 10 min (203 y 2034 sin ella). No cesan solos: ~12 por minuto mientras siga el defecto. Se vigila con `extension_fallida`. Si también contamina en HD, el Gateway deja de emitir al 3.er evento y avisa al operador. Un par TVWS ajeno con la misma numerología, presente en 3 canales seguidos, también llevaría al cese |"+s[j:]
r("Se retiran la VS1 HD en j+18, la regla de R12-2 y el backoff.","Se retiran la VS1 HD en j+18 y la regla de R12-2. **La espera de R11-5 se mantiene** (la primera redacción de este punto la retiraba): después del salto el enlace arranca en HD en el canal nuevo y espera H = 70·2^n ciclos antes de FD; n es del par de nodos. Con 3 eventos en HD, cese y aviso al operador.")
r("[C] `evac18.py`; coincide con el verificador en las 12 filas |","[C] `evac18.py`; coincide con el verificador en las 12 filas. [V] `back18.py`: Cliente que nunca calla, 15 saltos en 60 s y 123 en 10 min (sin la espera, 203 y 2034); 1 de cada 11, 12 y 94; el que cumple, 0 |")
r("y los saltos seguidos de un Cliente que nunca calla (punto 5).","y la disponibilidad de destinos confirmados durante los saltos seguidos del punto 5 (`back18.py` supone que siempre hay uno).")
r("con semillas nuevas (bases 1801, 18100 y 18200)","con semillas nuevas (bases 1801, 18100, 18200 y 18300)")
open("mk_v16b.py","w").write(s)
