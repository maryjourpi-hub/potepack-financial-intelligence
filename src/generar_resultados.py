"""Regenera los CSV públicos sin tocar las bases del usuario."""
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
from src import contabilidad as c, finanzas as f

def main():
    root=Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'demo.sqlite'; c.demo(p); l=c.libro(p)
        l.to_csv(root/'data/diario_demo.csv',index=False)
        for name,d in [('balance',c.balance(l)),('resultados',c.resultados(l))]:
            pd.DataFrame(list(d.items()),columns=['concepto','valor']).to_csv(root/f'results/{name}_demo.csv',index=False)
        _,d=f.riesgo(50000,20000,.4,9000,.3,12); d.to_csv(root/'results/riesgo_demo.csv',index=False)
if __name__=='__main__': main()
