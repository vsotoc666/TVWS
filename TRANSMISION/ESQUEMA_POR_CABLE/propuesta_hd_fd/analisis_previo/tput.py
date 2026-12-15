import math
FS=6.144e6; N=512
def datos_por_n(n): return 399 if (n-1)%8==0 else 400
def cap_bits(nsym_total):  # data region n=2..nsym_total-1
    return sum(datos_por_n(n) for n in range(2,nsym_total))
MODS={"BPSK":1,"QPSK":2,"16QAM":4,"64QAM":6}
RATES={"1/2":0.5,"2/3":2/3,"3/4":0.75,"5/6":5/6}
VS=0.035
def info_bytes(coded, r):  # max bytes (frame+pad) fitting
    return math.floor(coded*r/8)
def slot_payload(coded, r, mtu=1500, packed=True, maxf=4):
    ib=info_bytes(coded,r)
    if packed:
        # long-run backlog of MTU PDUs, frames per slot ~ ceil(ib/1505)+1 bounded by maxf
        best=0
        for f in range(1,maxf+1):
            pl=ib-f*9
            # need f frames to be able to carry pl bytes: with fragments, f>= number of PDU pieces in slot
            # pieces in slot ~ ceil(pl/1500)+1 (a tail and a head) worst case
            if f >= min(maxf, math.ceil(max(pl,1)/mtu)+1): best=max(best,pl); break
        return best if best else ib-maxf*9
    else:
        fmax=ib-4-5  # payload per full fragment
        if fmax>=mtu:
            k=min(maxf, ib//(mtu+9))
            return k*mtu
        nfrag=math.ceil(mtu/fmax)
        return mtu/nfrag  # avg payload per slot
def tabla(nsym, tcyc_ms, label, rates=("1/2","3/4"), mods=("BPSK","QPSK","16QAM")):
    print(f"\n== {label}: slot {nsym} simb, ciclo {tcyc_ms:.4f} ms, bits datos/slot (BPSK)={cap_bits(nsym)}")
    for m in mods:
        for r in rates:
            coded=cap_bits(nsym)*MODS[m]
            ideal=coded*RATES[r]/(tcyc_ms*1e-3)*(1-VS)/1e6
            pk=slot_payload(coded,RATES[r],packed=True)*8/(tcyc_ms*1e-3)*(1-VS)/1e6
            nv=slot_payload(coded,RATES[r],packed=False)*8/(tcyc_ms*1e-3)*(1-VS)/1e6
            print(f"{m:6s} {r}: frame max {info_bytes(coded,RATES[r])-4:5d} B | ideal(§7.1 style) {ideal:5.2f} | empaquetado MTU {pk:5.2f} | ingenuo (1 PDU/slot, Prueba14) {nv:5.2f} Mbps")
Tsym=640/FS
cyc=2*20*Tsym*1e3+0.14
tabla(20,cyc,"BASE CP1/4")
tabla(20,cyc,"BASE 64QAM",rates=("2/3","3/4","5/6"),mods=("64QAM",))
# CP 1/8: 22 simbolos de 576 muestras, ciclo preservado
tabla(22,cyc,"B2 CP1/8 (22 simb, ciclo igual)",rates=("1/2","3/4"),mods=("QPSK","16QAM"))
tabla(22,cyc,"B2 CP1/8 64QAM",rates=("3/4","5/6"),mods=("64QAM",))
# B3 70/30: DL 28 simb, UL 12 simb
tabla(28,cyc,"B3 DL 28 simb",rates=("1/2","3/4"),mods=("QPSK","16QAM"))
tabla(12,cyc,"B3 UL 12 simb",rates=("1/2","3/4"),mods=("QPSK","16QAM"))
print("\nTsym us", Tsym*1e6, "cycle ms", cyc, "T576 us", 576/FS*1e6, "22*576 samples", 22*576, "spare", 12800-22*576)
print("cap 22 sym", cap_bits(22), "cap 28", cap_bits(28), "cap 12", cap_bits(12), "cap 31",cap_bits(31),"cap 13",cap_bits(13))
# header repetition
for hb in (9,10,11,12,14):
    c=(hb+4)*16; print(f"cabecera {hb} B -> {c} bits cod, repeticion {399/c:.2f}x, ganancia {10*math.log10(399/c):.2f} dB, dobles {max(0,399-c)}")
