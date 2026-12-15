"""Cabecera tras el salto, ya con Hsi nueva: P(24 tramas seguidas sin cabecera) en una hora, con la HER de §4 (AWGN y eco40, 88 bits, blanqueo)."""
H={'AWGN':{-5:.259,-4:.053,-3:.006},'eco40':{-5:.417,-4:.136,-3:.025}}
for c,t in H.items():
    h=10**((__import__('math').log10(t[-5])+__import__('math').log10(t[-4]))/2)
    print(c,'HER a -4.5 dB ~',round(h,3),'P(24 seguidas)=%.1e'%h**24,'esperadas por hora %.1e'%(h**24*3600/2.153e-3))
print('saltos que caen a < 24 tramas de la VS1 siguiente: %.0f %%'%(100*24/66))
ok={3:.986,4:.83,4.5:.62,5:.32,6:.01}
for d,p in ok.items(): print('+%s dB: palabra ok %.2f, P(menos de 2 de 20 Formato A) = %.1e'%(d,p,(1-p)**20+20*p*(1-p)**19))
