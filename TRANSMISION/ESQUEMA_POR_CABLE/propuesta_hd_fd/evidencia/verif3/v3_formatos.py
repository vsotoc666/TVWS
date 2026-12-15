"""Compatibilidad cruzada B/D1 viejo<->nuevo (parser nuevo propio segun ESPEC §12) y ConfirmadorControl en FD."""
import sys; sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS")
from SDR.inband_control import InbandPacketBuilder as b, campos as campos_viejo, crc16, ConfirmadorControl
def w(p): return p | (crc16(p.to_bytes(2,'big'))<<16)
# --- nuevos constructores/parsers segun la espec
MCS_INI={0:0,1:1,2:3,3:4}
def b_nuevo(rank,ch,mcs_ini,power,quiet): return w(0b01|(rank<<2)|(ch<<4)|(mcs_ini<<10)|(power<<12)|(quiet<<13))
def d1_nuevo(mcs,at): return w(0b11|(0b01<<2)|(at<<7)|(mcs<<12))
def parse_nuevo(word):
    p=word&0xFFFF
    if p&3==1: return {"fmt":"B","mcs":MCS_INI[(p>>10)&3]}
    if p&3==3 and (p>>2)&3==1: return {"fmt":"D1","mcs":(p>>12)&0xF,"at":(p>>7)&0x1F,"res456":(p>>4)&7}
MOD_MCS_R12={0:0,1:1,2:3}   # modulacion vieja -> MCS de tasa 1/2 con esa modulacion
print("B viejo -> parser nuevo:")
for mod in (0,1,2): print(f"  mod {mod} -> MCS{parse_nuevo(b.build_format_b(0,5,mod,0,0))['mcs']} (misma mod, tasa 1/2 = MCS{MOD_MCS_R12[mod]})")
print("B nuevo -> parser viejo:")
for m in range(4): print(f"  mcs_ini {m} (MCS{MCS_INI[m]}) -> viejo mod {campos_viejo(b_nuevo(0,5,m,0,0))['mod']}")
print("D1 viejo -> parser nuevo:")
for mod in (0,1,2):
    for t in (0,1):
        r=parse_nuevo(b.build_format_d_ajuste_ul(mod,t,17)); print(f"  mod {mod} tasa34 {t} -> MCS{r['mcs']} at {r['at']} (bits4-6={r['res456']})")
print("D1 nuevo -> parser viejo:")
for m in (0,4,9):
    c=campos_viejo(d1_nuevo(m,17)); print(f"  MCS{m} -> viejo mod {c['mod']} tasa34 {c['tasa_34']} at {c['atenuacion']}")
# planificador viejo acepta mod 3 en B?
from SDR.inband_control import PlanificadorControl
try: PlanificadorControl().actualizar_respaldo(0,20,3,0,0); print("actualizar_respaldo mod3: aceptado")
except ValueError as e: print("actualizar_respaldo mod3: ValueError ->", e)
# --- ConfirmadorControl en FD: 2 tramas por ciclo con la misma palabra, ciclo = trama//2
def fd(conf, palabras_por_ciclo, filtro=True, perdidas=()):
    out=[]
    for c,word in palabras_por_ciclo:
        entregado=False
        for tr in (2*c,2*c+1):
            if tr in perdidas: continue
            if filtro and entregado: continue
            r=conf.recibir(word, tr//2); entregado=True
            if r: out.append((tr, r["fmt"], r.get("ciclo_evento"), r.get("next_ch"), r.get("mod")))
    return out
# A con t_hop descontado por ciclo (planificador llamado 1 vez por ciclo)
sec=[(100+i, b.build_format_a_canal(30, 21-i)) for i in range(20)]
for filtro in (True, False):
    print("FD A filtro" if filtro else "FD A sin filtro", fd(ConfirmadorControl(), sec, filtro))
# un solo ciclo recibido (las 2 tramas) no debe confirmar
print("FD A solo ciclo 100 (2 tramas):", fd(ConfirmadorControl(), sec[:1], False))
# D1 X->Y->X en FD
seqd=[(10+i, b.build_format_d_ajuste_ul(m,0,3)) for i,m in enumerate([1,1,2,2,1,1])]
print("FD D1 X-Y-X:", [r[4] for r in fd(ConfirmadorControl(), seqd, False)])
# VS1 FD: ciclos 102,103 sin recepcion
print("FD A con VS1 en ciclos 101-102:", fd(ConfirmadorControl(), [s for s in sec if s[0] not in (101,102)], True)[:2])
# si el RX usara el indice de trama como 'ciclo' (error): A con t_hop por ciclo
conf=ConfirmadorControl(); out=[]
for c,word in sec[:3]:
    for tr in (2*c,2*c+1):
        r=conf.recibir(word,tr)
        if r: out.append((tr,r["ciclo_evento"]))
print("Si se pasa trama en vez de ciclo:", out)
