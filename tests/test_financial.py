import unittest, tempfile
from pathlib import Path
from src import contabilidad as c, finanzas as f
class TestFinancial(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name)/'test.sqlite'; c.iniciar(self.p)
    def tearDown(self): self.tmp.cleanup()
    def test_vacio(self): self.assertEqual(c.balance(c.libro(self.p))['activo'],0)
    def test_demo(self):
        c.demo(self.p); l=c.libro(self.p); self.assertAlmostEqual(c.balance(l)['diferencia'],0); self.assertEqual(c.resultados(l)['utilidad_neta'],4000); self.assertAlmostEqual(c.flujo(l,'2026-01-01','2026-01-31')['saldo_final'],c.balance(l)['efectivo'])
    def test_rechazo(self):
        with self.assertRaises(ValueError): c.registrar(self.p,'2026-01-01','x','error','operacion',[('1100',10,0),('4100',0,9)])
        self.assertTrue(c.libro(self.p).empty)
    def test_reversion(self):
        c.demo(self.p); c.revertir(self.p,'D003','2026-01-12','R1'); self.assertEqual(c.resultados(c.libro(self.p))['ingresos'],0)
        with self.assertRaises(ValueError): c.revertir(self.p,'D003','2026-01-13','R2')
    def test_finanzas(self):
        self.assertAlmostEqual(f.vpn(.1,[-100,110]),0); self.assertAlmostEqual(f.tir([-100,110]),.1); self.assertEqual(f.equilibrio(30,12,15000),834); self.assertAlmostEqual(f.amortizacion(1000,.01,12).capital.sum(),1000)
    def test_riesgo(self):
        a,d=f.riesgo(0,100,.5,60,0,6); self.assertEqual(a['prob_deficit'],1); self.assertAlmostEqual(a['var'],60); self.assertEqual(len(d),6)
    def test_asignacion(self):
        a,u=f.asignar(100,[10,20],[30,30],[60,100]); self.assertEqual(list(a),[60,40]); self.assertEqual(u,140)
    def test_presupuesto_respaldo(self):
        c.demo(self.p); c.guardar_presupuesto(self.p,'2026-01',30000,10000,4000); d=c.comparar_presupuesto(self.p,c.libro(self.p)); self.assertEqual(d.loc[d.concepto=='ingresos','presupuesto'].iloc[0],30000); b=c.respaldo(self.p,Path(self.tmp.name)/'backup.sqlite'); self.assertEqual(len(c.libro(b)),len(c.libro(self.p)))
    def test_separacion_importacion(self):
        c.demo(self.p); real=Path(self.tmp.name)/'real.sqlite'; c.iniciar(real)
        self.assertTrue(c.libro(real).empty)
        df=c.libro(self.p); self.assertEqual(c.importar_diario(real,df),4)
        self.assertEqual(c.balance(c.libro(real)),c.balance(df))
        with self.assertRaises(ValueError): c.importar_diario(real,df)
        self.assertEqual(len(c.libro(real)),len(df))
    def test_persistencia(self):
        c.guardar_contacto(self.p,'C1','Prueba','Cliente','')
        c.guardar_contacto(self.p,'C1','Actualizado','Cliente','')
        self.assertEqual(c.contactos(self.p).nombre.tolist(),['Actualizado'])
        c.guardar_escenario(self.p,'Caso',{'modulo':'Planeación','valores':{'Caja':100}})
        self.assertEqual(c.escenarios(self.p)['Caso']['valores']['Caja'],100)
        c.agregar_cuenta(self.p,'6199','Otros','Gasto operativo')
        self.assertIn('6199',c.catalogo_cuentas(self.p))
if __name__=='__main__': unittest.main()
