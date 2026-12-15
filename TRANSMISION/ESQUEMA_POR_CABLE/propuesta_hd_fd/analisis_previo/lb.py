import sys; sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS/LINK_BUDGET')
import core
from math import log10
mods=dict(core.MODULACIONES_DEFAULT); mods.update({"64QAM23":18.5,"64QAM34":20.0,"64QAM56":22.0})
def run(bo,f=600,extra=0,bw=6.0,occ=5.532):
    tx=core.CadenaTX("g",pa_backoff_db=bo); rx=core.CadenaRX("c")
    e=core.EntornoParams(freq_mhz=f,perdida_extra_db=extra,ancho_banda_mhz=bw)
    r=core.calcular_enlace(tx,rx,e,mods)
    cond=tx.potencia_pa_salida_dbm()-tx.perdida_cable_db
    psd=cond-10*log10(occ*1e6/1e5)
    noise=-174+10*log10(bw*1e6)+r.nf_sistema_db
    print(f"bo={bo} f={f} extra={extra} bw={bw}: out={tx.potencia_pa_salida_dbm():.1f} EIRP={r.eirp_dbm:.1f} FSPL={r.perdida_trayecto_db:.2f} NF={r.nf_sistema_db:.2f} PSDcond={psd:.2f} PSDeirp={psd+5:.2f} SNRth={r.prx_antena_dbm-noise:.1f}")
    print("   ",{k:round(v,1) for k,v in r.margenes_db.items()})
    a=core.calcular_autointerferencia(tx,r.sensibilidades_dbm["BPSK"],e); print("   autoint",a)
for args in [(7.5,),(7.5,698),(12,),(12,698,10),(14,),(7.5,600,0,12.0,11.064)]: run(*args)
