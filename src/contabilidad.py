"""Libro auxiliar de partida doble en centavos. Sin pretensión de cumplimiento fiscal."""
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from pathlib import Path
import sqlite3
import pandas as pd

CUENTAS = {
    '1100': ('Bancos / caja', 'Activo corriente'),
    '1200': ('Clientes', 'Activo corriente'),
    '1300': ('Inventario', 'Activo corriente'),
    '1400': ('IVA de compras (auxiliar)', 'Activo corriente'),
    '1500': ('Equipo', 'Activo no corriente'),
    '1590': ('Depreciación acumulada', 'Activo no corriente'),
    '2100': ('Proveedores', 'Pasivo corriente'),
    '2200': ('IVA de ventas (auxiliar)', 'Pasivo corriente'),
    '2300': ('Deuda a corto plazo', 'Pasivo corriente'),
    '2500': ('Deuda a largo plazo', 'Pasivo no corriente'),
    '3100': ('Capital aportado', 'Capital'),
    '3200': ('Resultados anteriores', 'Capital'),
    '3300': ('Retiros de socios', 'Capital'),
    '4100': ('Ventas netas', 'Ingreso'),
    '5100': ('Costo de ventas', 'Costo'),
    '6100': ('Renta', 'Gasto operativo'),
    '6110': ('Nómina', 'Gasto operativo'),
    '6120': ('Publicidad', 'Gasto operativo'),
    '6130': ('Envíos a clientes', 'Gasto operativo'),
    '6140': ('Comisiones comerciales', 'Gasto operativo'),
    '6150': ('Servicios y otros', 'Gasto operativo'),
    '6160': ('Depreciación', 'Gasto operativo'),
    '7100': ('Intereses', 'Gasto financiero'),
    '7200': ('Impuesto sobre utilidad (registrado)', 'Impuesto'),
}
CLASES = ('operacion', 'inversion', 'financiamiento', 'apertura', 'sin efectivo')

def centavos(x):
    try:
        d = Decimal(str(x))
        if not d.is_finite() or d < 0 or d > Decimal('100000000000'):
            raise ValueError('Importe inválido')
        return int((d * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    except (InvalidOperation, TypeError, ValueError) as e:
        raise ValueError('Importe inválido') from e

def fecha_iso(x):
    return date.fromisoformat(str(x)).isoformat()

@contextmanager
def conexion(ruta):
    ruta = Path(ruta); ruta.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta, timeout=10)
    con.execute('PRAGMA foreign_keys=ON')
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback(); raise
    finally:
        con.close()

def iniciar(ruta):
    with conexion(ruta) as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS cuentas(codigo TEXT PRIMARY KEY,nombre TEXT NOT NULL,grupo TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS asientos(id INTEGER PRIMARY KEY,fecha TEXT NOT NULL,referencia TEXT NOT NULL UNIQUE,concepto TEXT NOT NULL,clase TEXT NOT NULL,canal TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS partidas(id INTEGER PRIMARY KEY,asiento_id INTEGER NOT NULL REFERENCES asientos(id),cuenta TEXT NOT NULL REFERENCES cuentas(codigo),debe INTEGER NOT NULL CHECK(debe>=0),haber INTEGER NOT NULL CHECK(haber>=0),CHECK((debe>0 AND haber=0) OR (haber>0 AND debe=0)));
        CREATE TABLE IF NOT EXISTS contactos(id TEXT PRIMARY KEY,nombre TEXT NOT NULL,tipo TEXT NOT NULL,nota TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS escenarios(nombre TEXT PRIMARY KEY,datos TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS presupuesto(mes TEXT PRIMARY KEY,ingresos INTEGER NOT NULL,costo INTEGER NOT NULL,gastos INTEGER NOT NULL,intereses INTEGER NOT NULL,impuestos INTEGER NOT NULL);
        ''')
        con.executemany('INSERT OR IGNORE INTO cuentas VALUES(?,?,?)',[(k,*v) for k,v in CUENTAS.items()])

def registrar(ruta, fecha, referencia, concepto, clase, partidas, canal='Sin asignar'):
    """partidas: (cuenta, debe MXN, haber MXN). Valida antes de una transacción atómica."""
    fecha=fecha_iso(fecha); referencia=str(referencia).strip(); concepto=str(concepto).strip()
    if not referencia or not concepto or clase not in CLASES: raise ValueError('Completa referencia, concepto y clase.')
    iniciar(ruta)
    catalogo=catalogo_cuentas(ruta)
    filas=[]
    for cuenta,d,h in partidas:
        d,h=centavos(d),centavos(h)
        if cuenta not in catalogo: raise ValueError('Cuenta desconocida: '+str(cuenta))
        if not d and not h: continue
        if d and h: raise ValueError('Una partida no puede tener debe y haber a la vez.')
        filas.append((cuenta,d,h))
    if len(filas)<2 or sum(x[1] for x in filas)!=sum(x[2] for x in filas): raise ValueError('Asiento no cuadrado: debe y haber deben ser iguales y positivos.')
    if clase=='sin efectivo' and sum(d-h for c,d,h in filas if c=='1100')!=0: raise ValueError('La clase sin efectivo no puede cambiar bancos.')
    if clase=='apertura' and any(catalogo[c][1] in ('Ingreso','Costo','Gasto operativo','Gasto financiero','Impuesto') for c,_,_ in filas): raise ValueError('Apertura solo con cuentas de balance.')
    iniciar(ruta)
    try:
        with conexion(ruta) as con:
            con.execute('BEGIN IMMEDIATE')
            cur=con.execute('INSERT INTO asientos(fecha,referencia,concepto,clase,canal) VALUES(?,?,?,?,?)',(fecha,referencia,concepto,clase,str(canal).strip() or 'Sin asignar'))
            con.executemany('INSERT INTO partidas(asiento_id,cuenta,debe,haber) VALUES(?,?,?,?)',[(cur.lastrowid,*f) for f in filas])
            return cur.lastrowid
    except sqlite3.IntegrityError as e:
        raise ValueError('Referencia repetida o partida inválida; no se guardó el asiento.') from e

def venta(neto,costo,iva=.16,credito=False):
    n=centavos(neto); c=centavos(costo)
    if not n or not 0<=iva<=1: raise ValueError('Venta o tasa inválida')
    t=centavos(Decimal(n)/100*Decimal(str(iva)))
    return [('1200' if credito else '1100',(n+t)/100,0),('4100',0,n/100),('2200',0,t/100),('5100',c/100,0),('1300',0,c/100)]

def compra(neto,iva=.16,credito=False):
    n=centavos(neto)
    if not n or not 0<=iva<=1: raise ValueError('Compra o tasa inválida')
    t=centavos(Decimal(n)/100*Decimal(str(iva)))
    return [('1300',n/100,0),('1400',t/100,0),('2100' if credito else '1100',0,(n+t)/100)]

def libro(ruta):
    iniciar(ruta)
    with conexion(ruta) as con:
        df=pd.read_sql_query('''SELECT a.id,a.fecha,a.referencia,a.concepto,a.clase,a.canal,p.cuenta,c.nombre,c.grupo,p.debe,p.haber FROM asientos a JOIN partidas p ON a.id=p.asiento_id JOIN cuentas c ON c.codigo=p.cuenta ORDER BY a.fecha,a.id,p.id''',con)
    df[['debe','haber']]=df[['debe','haber']]/100
    return df

def revertir(ruta, referencia_original, fecha, nueva_referencia):
    l=libro(ruta); sub=l[l.referencia==referencia_original]
    if sub.empty: raise ValueError('Referencia inexistente')
    if fecha_iso(fecha)<sub.fecha.iloc[0]: raise ValueError('Reversión anterior al asiento original')
    if sub.concepto.iloc[0].startswith('Reversión de '): raise ValueError('No se permite revertir una reversión desde esta función')
    if (l.concepto=='Reversión de '+referencia_original).any(): raise ValueError('Ya existe reversión de ese asiento')
    return registrar(ruta,fecha,nueva_referencia,'Reversión de '+referencia_original,sub.clase.iloc[0],[(r.cuenta,r.haber,r.debe) for r in sub.itertuples()],sub.canal.iloc[0])

def cortar(l,hasta=None,desde=None):
    d=l.copy()
    if hasta is not None: d=d[d.fecha<=fecha_iso(hasta)]
    if desde is not None: d=d[d.fecha>=fecha_iso(desde)]
    return d

def balanza(l,hasta=None):
    d=cortar(l,hasta)
    catalogo={**CUENTAS,**{r.cuenta:(r.nombre,r.grupo) for r in l.itertuples()}}
    b=d.groupby('cuenta')[['debe','haber']].sum().reindex(catalogo.keys(),fill_value=0)
    b['nombre']=[catalogo[c][0] for c in b.index]; b['grupo']=[catalogo[c][1] for c in b.index]
    b['saldo_deudor']=(b.debe-b.haber).clip(lower=0); b['saldo_acreedor']=(b.haber-b.debe).clip(lower=0)
    return b.reset_index(names='cuenta')[['cuenta','nombre','grupo','debe','haber','saldo_deudor','saldo_acreedor']]

def resultados(l,desde=None,hasta=None):
    d=cortar(l,hasta,desde).copy(); d['neto']=d.debe-d.haber
    g=d.groupby('grupo').neto.sum()
    ing=-float(g.get('Ingreso',0)); costo=float(g.get('Costo',0)); gastos=float(g.get('Gasto operativo',0)); inter=float(g.get('Gasto financiero',0)); imp=float(g.get('Impuesto',0))
    return dict(ingresos=ing,costo=costo,utilidad_bruta=ing-costo,gastos=gastos,utilidad_operativa=ing-costo-gastos,intereses=inter,impuestos=imp,utilidad_neta=ing-costo-gastos-inter-imp)

def balance(l,hasta=None):
    b=balanza(l,hasta); b['neto']=b.debe-b.haber; g=b.groupby('grupo').neto.sum()
    ac=float(g.get('Activo corriente',0)); anc=float(g.get('Activo no corriente',0)); pc=-float(g.get('Pasivo corriente',0)); pnc=-float(g.get('Pasivo no corriente',0)); cap=-float(g.get('Capital',0)); res=resultados(l,hasta=hasta)['utilidad_neta']
    cash=float(b.loc[b.cuenta=='1100','neto'].iloc[0]); ar=float(b.loc[b.cuenta=='1200','neto'].iloc[0]); inv=float(b.loc[b.cuenta=='1300','neto'].iloc[0]); ap=-float(b.loc[b.cuenta=='2100','neto'].iloc[0]);
    return dict(efectivo=cash,clientes=ar,inventario=inv,proveedores=ap,activo_corriente=ac,activo_no_corriente=anc,activo=ac+anc,pasivo_corriente=pc,pasivo_no_corriente=pnc,pasivo=pc+pnc,capital_aportado_y_otros=cap,resultado_acumulado=res,capital=cap+res,diferencia=ac+anc-pc-pnc-cap-res)

def flujo(l,desde,hasta):
    desde,hasta=fecha_iso(desde),fecha_iso(hasta)
    if desde>hasta: raise ValueError('Intervalo invertido')
    d=l[l.cuenta=='1100'].copy(); d['neto']=d.debe-d.haber
    inicial=float(d.loc[d.fecha<desde,'neto'].sum()); p=d[(d.fecha>=desde)&(d.fecha<=hasta)]; g=p.groupby('clase').neto.sum()
    f={k:float(g.get(k,0)) for k in CLASES}
    f['saldo_inicial']=inicial; f['variacion']=float(p.neto.sum()); f['saldo_final']=inicial+f['variacion']; return f

def razones(b,r):
    def div(a,b): return a/b if b>0 else None
    return {'Liquidez corriente':div(b['activo_corriente'],b['pasivo_corriente']), 'Prueba rápida (caja + clientes)':div(b['efectivo']+b['clientes'],b['pasivo_corriente']), 'Pasivo / activo':div(b['pasivo'],b['activo']), 'Margen bruto':div(r['utilidad_bruta'],r['ingresos']), 'Margen neto':div(r['utilidad_neta'],r['ingresos']), 'ROA sobre saldo final (no anualizado)':div(r['utilidad_neta'],b['activo']), 'ROE sobre saldo final (no anualizado)':div(r['utilidad_neta'],b['capital'])}

def canales(l,desde=None,hasta=None):
    d=cortar(l,hasta,desde).copy(); d['neto']=d.debe-d.haber
    rows=[]
    for canal,g in d.groupby('canal'):
        ing=-g.loc[g.grupo=='Ingreso','neto'].sum(); c=g.loc[g.grupo=='Costo','neto'].sum(); comercial=g.loc[g.cuenta.isin(['6120','6130','6140']),'neto'].sum()
        if ing or c or comercial: rows.append(dict(canal=canal,ventas=ing,costo=c,gastos_comerciales_directos=comercial,contribucion=ing-c-comercial))
    return pd.DataFrame(rows,columns=['canal','ventas','costo','gastos_comerciales_directos','contribucion'])

def guardar_presupuesto(ruta,mes,ingresos,costo,gastos,intereses=0,impuestos=0):
    mes=date.fromisoformat(str(mes)[:7]+'-01').strftime('%Y-%m'); vals=[centavos(x) for x in (ingresos,costo,gastos,intereses,impuestos)]; iniciar(ruta)
    with conexion(ruta) as c: c.execute('INSERT OR REPLACE INTO presupuesto VALUES(?,?,?,?,?,?)',(mes,*vals))

def comparar_presupuesto(ruta,l):
    iniciar(ruta)
    with conexion(ruta) as c: p=pd.read_sql_query('SELECT * FROM presupuesto ORDER BY mes',c)
    rows=[]
    for row in p.itertuples():
        actual=resultados(l[l.fecha.str[:7]==row.mes]); presup={k:getattr(row,k)/100 for k in ('ingresos','costo','gastos','intereses','impuestos')}; presup['utilidad_neta']=presup['ingresos']-sum(presup[k] for k in ('costo','gastos','intereses','impuestos'))
        for k,v in presup.items():
            rows.append(dict(mes=row.mes,concepto=k,presupuesto=v,registrado=actual[k],variacion=actual[k]-v,variacion_favorable=(actual[k]-v)*(1 if k in ('ingresos','utilidad_neta') else -1)))
    return pd.DataFrame(rows,columns=['mes','concepto','presupuesto','registrado','variacion','variacion_favorable'])

def respaldo(ruta,destino):
    iniciar(ruta); destino=Path(destino); destino.parent.mkdir(parents=True,exist_ok=True)
    if Path(ruta).resolve()==destino.resolve(): raise ValueError('El respaldo debe ser otro archivo')
    with conexion(ruta) as origen, conexion(destino) as copia: origen.backup(copia)
    return destino

def demo(ruta):
    iniciar(ruta)
    if not libro(ruta).empty: return
    registrar(ruta,'2026-01-01','D001','Capital ficticio','apertura',[('1100',100000,0),('3100',0,100000)])
    registrar(ruta,'2026-01-02','D002','Compra ficticia','operacion',compra(30000))
    registrar(ruta,'2026-01-05','D003','Venta ficticia','operacion',venta(18000,10000), 'Web')
    registrar(ruta,'2026-01-10','D004','Renta ficticia','operacion',[('6100',4000,0),('1100',0,4000)])
    guardar_presupuesto(ruta,'2026-01',20000,11000,5000)

def catalogo_cuentas(ruta):
    iniciar(ruta)
    with conexion(ruta) as con: return {k:(n,g) for k,n,g in con.execute('SELECT codigo,nombre,grupo FROM cuentas ORDER BY codigo')}

def agregar_cuenta(ruta,codigo,nombre,grupo):
    codigo=str(codigo).strip(); nombre=str(nombre).strip()
    if not codigo.isdigit() or not nombre or grupo not in {v[1] for v in CUENTAS.values()}: raise ValueError('Cuenta inválida')
    iniciar(ruta)
    with conexion(ruta) as con:
        if con.execute('SELECT 1 FROM cuentas WHERE codigo=?',(codigo,)).fetchone(): raise ValueError('Código existente')
        con.execute('INSERT INTO cuentas VALUES(?,?,?)',(codigo,nombre,grupo))

def guardar_contacto(ruta,id,nombre,tipo,nota):
    if not id.strip() or not nombre.strip() or tipo not in ('Cliente','Proveedor'): raise ValueError('Contacto inválido')
    iniciar(ruta)
    with conexion(ruta) as con: con.execute('INSERT OR REPLACE INTO contactos VALUES(?,?,?,?)',(id.strip(),nombre.strip(),tipo,nota))

def contactos(ruta):
    iniciar(ruta)
    with conexion(ruta) as con: return pd.read_sql_query('SELECT * FROM contactos ORDER BY nombre',con)

def guardar_escenario(ruta,nombre,datos):
    import json
    if not nombre.strip(): raise ValueError('Escriba un nombre')
    iniciar(ruta)
    with conexion(ruta) as con: con.execute('INSERT OR REPLACE INTO escenarios VALUES(?,?)',(nombre.strip(),json.dumps(datos,ensure_ascii=False,allow_nan=False)))

def escenarios(ruta):
    import json
    iniciar(ruta)
    with conexion(ruta) as con: return {n:json.loads(d) for n,d in con.execute('SELECT nombre,datos FROM escenarios')}

def importar_diario(ruta,df):
    """Importación atómica de diario agrupado por referencia; sin cambios ante errores."""
    cols=['fecha','referencia','concepto','clase','canal','cuenta','debe','haber']
    if not set(cols)<=set(df.columns) or df.empty or df[cols].isna().any().any(): raise ValueError('CSV vacío o columnas incompletas')
    # Validación sobre copia temporal; luego transferencia atómica mediante backup.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        copia=Path(tmp)/'validar.sqlite'; respaldo(ruta,copia)
        for ref,g in df.groupby('referencia',sort=False):
            for col in ['fecha','concepto','clase','canal']:
                if g[col].nunique()!=1: raise ValueError('Datos inconsistentes para '+str(ref))
            a=g.iloc[0]; registrar(copia,a.fecha,str(ref),a.concepto,a.clase,list(g[['cuenta','debe','haber']].itertuples(index=False,name=None)),a.canal)
        with conexion(copia) as origen, conexion(ruta) as destino: origen.backup(destino)
    return df.referencia.nunique()
