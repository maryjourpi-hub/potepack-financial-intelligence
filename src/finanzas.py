"""Modelos mensuales; tasas efectivas expresadas como fracciones."""
import numpy as np
import pandas as pd

def tasa_mensual(anual):
    if anual<=-1: raise ValueError('Tasa inválida')
    return (1+anual)**(1/12)-1

def vpn(tasa, flujos):
    if tasa<=-1: raise ValueError('Tasa inválida')
    return float(sum(f/(1+tasa)**t for t,f in enumerate(flujos)))

def tir(flujos):
    # Solo flujos convencionales: inversión negativa seguida de cobros no negativos.
    if len(flujos)<2 or flujos[0]>=0 or min(flujos[1:])<0 or sum(flujos[1:])<=0: return None
    lo,hi=-.999,1.
    while vpn(hi,flujos)>0 and hi<1e6: hi=hi*2+1
    for _ in range(100):
        m=(lo+hi)/2
        if vpn(m,flujos)>0: lo=m
        else: hi=m
    return (lo+hi)/2

def amortizacion(capital,tasa,n):
    if capital<0 or tasa<0 or n<1: raise ValueError('Parámetros inválidos')
    pago=capital/n if tasa==0 else capital*tasa/(1-(1+tasa)**(-n))
    saldo=capital; filas=[]
    for t in range(1,n+1):
        interes=saldo*tasa; abono=saldo if t==n else pago-interes; saldo-=abono
        filas.append([t,abono+interes,interes,abono,saldo])
    return pd.DataFrame(filas,columns=['mes','pago','interes','capital','saldo'])

def equilibrio(precio,costo,fijo):
    return int(np.ceil(fijo/(precio-costo))) if precio>costo else None

def proyeccion(caja,ventas,margen,gastos,crecimiento,n):
    filas=[]
    for t in range(1,n+1):
        v=ventas*(1+crecimiento)**(t-1); neto=v*margen-gastos; caja+=neto
        filas.append([t,v,v*(1-margen),gastos,neto,caja])
    return pd.DataFrame(filas,columns=['mes','ventas','costos','gastos','flujo','caja'])

def riesgo(caja,ventas,margen,gastos,vol,n=12,sim=5000,seed=42):
    rng=np.random.default_rng(seed); v=ventas*np.exp(rng.normal(-vol**2/2,vol,(sim,n)))
    tray=caja+np.cumsum(v*margen-gastos,axis=1); perdida=caja-tray[:,-1]; var=np.quantile(perdida,.95)
    return {'prob_deficit':float((tray.min(axis=1)<0).mean()),'var':float(var),'cvar':float(np.sort(perdida)[-max(1,int(np.ceil(.05*sim))):].mean())},pd.DataFrame({'mes':range(1,n+1),'p05':np.quantile(tray,.05,axis=0),'mediana':np.median(tray,axis=0),'p95':np.quantile(tray,.95,axis=0)})

def cambio(usd,tipo,vol,meses,seed=42):
    rng=np.random.default_rng(seed); s=vol*np.sqrt(meses/12); costos=usd*tipo*np.exp(rng.normal(-s*s/2,s,5000)); return np.quantile(costos,[.05,.5,.95])

def clv(ticket,margen,retencion,tasa,n,cac):
    return sum(ticket*margen*retencion**(t-1)/(1+tasa)**t for t in range(1,n+1))-cac

def asignar(presupuesto,cac,margen_ticket,limites):
    # Programación lineal continua con una restricción de presupuesto y topes por canal.
    if min(cac)<=0 or presupuesto<0 or min(limites)<0: raise ValueError('Parámetros inválidos')
    rend=np.array(margen_ticket)/np.array(cac)-1; a=np.zeros(len(cac)); resto=presupuesto
    for i in np.argsort(-rend):
        if rend[i]<=0: break
        a[i]=min(resto,limites[i]); resto-=a[i]
    return a, float(a@rend)
