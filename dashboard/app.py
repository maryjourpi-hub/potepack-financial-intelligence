"""Interfaz local; los escenarios nunca contabilizan automáticamente."""
from pathlib import Path
import sys, io, tempfile
import json
from datetime import date
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
import streamlit as st
import pandas as pd
from src import contabilidad as c, finanzas as f
st.set_page_config(page_title='PotePack Financial Intelligence',layout='wide')
st.sidebar.image(str(ROOT/'dashboard/assets/logo.png'),width=180)
modo=st.sidebar.radio('Espacio de trabajo',['Demostración','Empresarial'])
ruta=ROOT/'runtime'/('demo.sqlite' if modo=='Demostración' else 'empresa.sqlite')
c.iniciar(ruta)
if modo=='Demostración' and not (ROOT/'runtime/demo_iniciado').exists():
    c.demo(ruta); (ROOT/'runtime/demo_iniciado').touch()
st.sidebar.caption('Datos ficticios' if modo=='Demostración' else 'Datos locales privados; capture saldos conciliados')
mod=st.sidebar.radio('Módulo',['Inicio','Contabilidad','Contactos','Estados financieros','Presupuestos','Rentabilidad','Planeación','Inversiones e importaciones','Financiamiento','Riesgos','Estrategia comercial','Datos y respaldos'])
st.title('PotePack | Financial Intelligence'); st.caption(modo+' · '+mod+' · MXN')
l=c.libro(ruta); b=c.balance(l); r=c.resultados(l)
parametros={}
def num(label,v=0.,minv=0.,maxv=1e9,step=1.):
    key=modo+'|'+mod+'|'+label
    x=st.number_input(label,min_value=float(minv),max_value=float(maxv),value=float(v),step=float(step),key=key)
    parametros[label]=x; return x
if mod in ['Rentabilidad','Planeación','Inversiones e importaciones','Financiamiento','Riesgos','Estrategia comercial']:
    guardados=c.escenarios(ruta); disponibles={n:d for n,d in guardados.items() if d.get('modulo')==mod}
    with st.expander('Recuperar parámetros numéricos guardados'):
        elegido=st.selectbox('Escenario',['—']+list(disponibles))
        if elegido!='—' and st.button('Cargar parámetros'):
            for k,v in disponibles[elegido]['valores'].items(): st.session_state[modo+'|'+mod+'|'+k]=v
            st.success('Parámetros recuperados')
def tabla(d): st.dataframe(pd.DataFrame(list(d.items()),columns=['Concepto','Valor']) if isinstance(d,dict) else d,use_container_width=True)
def money(x): return f'${x:,.2f}'
if mod=='Inicio':
    for col,(label,v) in zip(st.columns(4),[('Efectivo',b['efectivo']),('Ingresos acumulados',r['ingresos']),('Resultado acumulado',r['utilidad_neta']),('Pasivos',b['pasivo'])]): col.metric(label,money(v))
    tabla(c.razones(b,r)); st.info('Los saldos reales solo reflejan operaciones capturadas; cero no significa que la empresa carezca de activos.')
elif mod=='Contabilidad':
    tipo=st.selectbox('Tipo',['Venta','Compra','Asiento manual','Reversión'])
    with st.form('registro'):
        fecha=st.date_input('Fecha',date.today()); ref=st.text_input('Referencia única'); concepto=st.text_input('Concepto'); canal=st.text_input('Canal / centro de análisis','Sin asignar')
        if tipo in ('Venta','Compra'):
            neto=num('Importe sin IVA'); iva=num('IVA (%)',16,0,100)/100; credito=st.checkbox('A crédito'); costo=num('Costo de mercancía vendida') if tipo=='Venta' else 0
        elif tipo=='Asiento manual':
            clase=st.selectbox('Clase de flujo',c.CLASES); st.caption('Capture código de cuenta, debe y haber. Añada filas según necesidad.')
            partidas=st.data_editor(pd.DataFrame([{'cuenta':'1100','debe':0.,'haber':0.},{'cuenta':'3100','debe':0.,'haber':0.}]),num_rows='dynamic',key='partidas')
        else: original=st.text_input('Referencia original')
        if st.form_submit_button('Registrar'):
            try:
                if tipo=='Reversión': c.revertir(ruta,original,fecha,ref)
                else:
                    if tipo=='Venta': p=c.venta(neto,costo,iva,credito); clase='operacion'
                    elif tipo=='Compra': p=c.compra(neto,iva,credito); clase='operacion'
                    else: p=list(partidas[['cuenta','debe','haber']].itertuples(index=False,name=None))
                    c.registrar(ruta,fecha,ref,concepto,clase,p,canal)
                st.success('Guardado'); l=c.libro(ruta)
            except (ValueError,TypeError) as e: st.error(str(e))
    with st.expander('Catálogo de cuentas'):
        tabla(pd.DataFrame([(k,*v) for k,v in c.catalogo_cuentas(ruta).items()],columns=['Código','Cuenta','Grupo']))
        with st.form('cuenta_nueva'):
            cod=st.text_input('Nuevo código'); nom=st.text_input('Nombre de cuenta'); grupo=st.selectbox('Grupo',sorted({v[1] for v in c.CUENTAS.values()}))
            if st.form_submit_button('Crear cuenta'):
                try: c.agregar_cuenta(ruta,cod,nom,grupo); st.success('Cuenta creada'); st.rerun()
                except ValueError as e: st.error(str(e))
    tabla(l); st.download_button('Exportar diario CSV',l.to_csv(index=False).encode('utf-8-sig'),'diario.csv')
elif mod=='Contactos':
    with st.form('contacto'):
        id=st.text_input('Identificador'); nombre=st.text_input('Nombre'); tipo=st.selectbox('Tipo',['Cliente','Proveedor']); nota=st.text_area('Nota')
        if st.form_submit_button('Guardar o actualizar'):
            try: c.guardar_contacto(ruta,id,nombre,tipo,nota); st.success('Guardado')
            except ValueError as e: st.error(str(e))
    tabla(c.contactos(ruta)); st.caption('Directorio auxiliar: los saldos por tercero todavía no se vinculan automáticamente.')
elif mod=='Estados financieros':
    desde=st.date_input('Desde',date(2026,1,1)); hasta=st.date_input('Hasta',date.today())
    if desde>hasta: st.error('Intervalo inválido')
    else:
        for nombre,d in [('Balance al cierre',c.balance(l,hasta)),('Resultados del periodo',c.resultados(l,desde,hasta)),('Flujo de efectivo',c.flujo(l,desde,hasta)),('Balanza / mayor acumulado',c.balanza(l,hasta))]:
            st.subheader(nombre); tabla(d)
elif mod=='Presupuestos':
    with st.form('presupuesto'):
        mes=st.date_input('Mes'); vals=[num(x) for x in ['Ingresos','Costo','Gastos','Intereses','Impuestos']]
        if st.form_submit_button('Guardar o reemplazar mes'): c.guardar_presupuesto(ruta,mes,*vals); st.success('Guardado')
    tabla(c.comparar_presupuesto(ruta,l))
elif mod=='Rentabilidad':
    p=num('Precio unitario neto',30); cv=num('Costo variable unitario',12); fijo=num('Gastos fijos',15000); q=num('Unidades',1200); eq=f.equilibrio(p,cv,fijo)
    st.metric('Equilibrio en unidades',eq if eq is not None else 'No alcanzable'); st.metric('Resultado operativo',money(q*(p-cv)-fijo)); tabla(c.canales(l))
elif mod=='Planeación':
    caja=num('Caja inicial',max(0,b['efectivo']),-1e9); ventas=num('Ventas mensuales cobradas',20000); margen=num('Margen de contribución (%)',40,0,100)/100; gastos=num('Gastos pagados',5000); g=num('Crecimiento mensual (%)',2,-99,100)/100; n=st.selectbox('Horizonte',[6,12,24]); d=f.proyeccion(caja,ventas,margen,gastos,g,n); st.line_chart(d.set_index('mes')['caja']); tabla(d)
elif mod=='Inversiones e importaciones':
    usd=num('Compra USD',5000); tc=num('Tipo de cambio MXN/USD',18); extras=num('Flete, aranceles y otros costos MXN',20000); inversion=usd*tc+extras; cobro=num('Flujo neto mensual esperado',12000); n=int(num('Meses',12,1,120)); tasa=f.tasa_mensual(num('Tasa efectiva anual (%)',12,0,100)/100); fl=[-inversion]+[cobro]*n; st.metric('Inversión inicial',money(inversion)); st.metric('VPN',money(f.vpn(tasa,fl))); t=f.tir(fl); st.write('TIR mensual:', 'No definida' if t is None else f'{t:.2%}'); st.write('Recuperación simple (meses):',inversion/cobro if cobro else 'No alcanzable'); tabla(pd.DataFrame({'Tipo de cambio':[tc*.9,tc,tc*1.1],'VPN':[f.vpn(tasa,[-usd*x-extras]+[cobro]*n) for x in [tc*.9,tc,tc*1.1]]}))
elif mod=='Financiamiento':
    capital=num('Capital',100000); anual=num('Tasa anual efectiva (%)',18,0,100)/100; n=int(num('Meses',12,1,120)); t=f.tasa_mensual(anual); d=f.amortizacion(capital,t,n); tabla(d); st.metric('Intereses totales',money(d.interes.sum())); st.write('Monto simple (tasa mensual × meses):',money(capital*(1+t*n))); st.write('Monto compuesto:',money(capital*(1+t)**n)); meta=num('Meta de ahorro',100000); st.write('Aporte mensual vencido:',money(meta/n if t==0 else meta*t/((1+t)**n-1))); st.write('Aporte anticipado:',money((meta/n if t==0 else meta*t/((1+t)**n-1))/(1+t)))
elif mod=='Riesgos':
    caja=num('Caja inicial',50000,-1e9); v=num('Ventas mensuales',20000); m=num('Margen (%)',40,0,100)/100; g=num('Gastos',9000); vol=num('Volatilidad logarítmica mensual (%)',30,0,200)/100; n=st.selectbox('Meses',[6,12,24]); stats,d=f.riesgo(caja,v,m,g,vol,n); st.metric('Probabilidad simulada de déficit',f"{stats['prob_deficit']:.1%}"); st.write('VaR y CVaR 95% de pérdida de caja final (pueden ser negativos):',money(stats['var']),money(stats['cvar'])); st.line_chart(d.set_index('mes')); usd=num('Exposición USD',5000); tc=num('Tipo de cambio supuesto',18); sig=num('Volatilidad anual cambiaria (%)',15,0,100)/100; st.write('Costo MXN percentiles 5/50/95:',[money(x) for x in f.cambio(usd,tc,sig,n)])
elif mod=='Estrategia comercial':
    ticket=num('Ticket neto',600); margen=num('Margen (%)',40,0,100)/100; cac=num('CAC',100,1); ret=num('Retención mensual (%)',60,0,100)/100; tasa=f.tasa_mensual(num('Tasa anual (%)',12,0,100)/100); st.metric('CLV neto hipotético a 12 meses',money(f.clv(ticket,margen,ret,tasa,12,cac))); descuento=num('Descuento (%)',10,0,100)/100; st.write('Contribución por ticket tras descuento:',money(ticket*(margen-descuento))); nomina=num('Nueva nómina mensual',5000); st.write('Tickets adicionales para cubrir nómina:',f.equilibrio(ticket,ticket*(1-margen),nomina)); presupuesto=num('Presupuesto de publicidad',5000); d=st.data_editor(pd.DataFrame({'canal':['Web','Marketplace','Redes'],'cac':[100.,150.,80.],'contribucion_ticket':[240.,200.,180.],'tope':[2000.,2000.,2000.]}),num_rows='dynamic');
    try:
        a,u=f.asignar(presupuesto,d.cac,d.contribucion_ticket,d.tope); d['asignacion']=a; tabla(d); st.metric('Contribución incremental estimada',money(u))
    except (ValueError,TypeError) as e: st.error(str(e))
else:
    st.download_button('Exportar diario CSV',l.to_csv(index=False).encode('utf-8-sig'),'diario.csv')
    with tempfile.TemporaryDirectory() as tmp:
        backup=c.respaldo(ruta,Path(tmp)/'respaldo.sqlite'); st.download_button('Descargar respaldo SQLite',backup.read_bytes(),f'respaldo_{modo}.sqlite')
    archivo=st.file_uploader('Importar diario CSV con referencias nuevas',type=['csv'])
    if archivo and st.checkbox('Verifiqué que corresponde a este espacio de trabajo') and st.button('Importar diario'):
        try:
            df=pd.read_csv(archivo,dtype={'cuenta':str,'referencia':str},encoding='utf-8-sig'); n=c.importar_diario(ruta,df); st.success(f'{n} asientos importados')
        except (ValueError,TypeError,KeyError) as e: st.error(str(e))
    st.caption('Respaldo privado: no publicar. Para restaurar, cierre la app y sustituya el archivo correspondiente en runtime, conservando una copia anterior.')
    if modo=='Demostración':
        if st.checkbox('Confirmo borrar solamente demostración') and st.button('Restablecer datos ficticios'):
            ruta.unlink(missing_ok=True); c.demo(ruta); st.rerun()
    st.info('Los parámetros numéricos de simulación pueden guardarse por escenario; no se registran en el diario.')

if parametros and mod in ['Rentabilidad','Planeación','Inversiones e importaciones','Financiamiento','Riesgos','Estrategia comercial']:
    with st.form('guardar_escenario'):
        nombre=st.text_input('Nombre del escenario')
        if st.form_submit_button('Guardar parámetros numéricos'):
            try: c.guardar_escenario(ruta,nombre,{'modulo':mod,'valores':parametros}); st.success('Guardado localmente')
            except ValueError as e: st.error(str(e))
