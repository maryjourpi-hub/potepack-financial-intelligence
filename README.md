# PotePack Financial Intelligence

Proyecto 02 · Cálculo Actuarial · Mary Jose Uribe Pimienta

Aplicación local de contabilidad administrativa y planeación financiera para una comercializadora de envases cosméticos. Independiente del proyecto de inventarios y del futuro proyecto de marketing. Utiliza exclusivamente ejemplos sintéticos en la distribución pública. No constituye contabilidad fiscal certificada.

## Ejecutar en Windows (PowerShell de VS Code)

Descomprime el ZIP y abre la carpeta `PotePack_Financial` (la que contiene este README). Python 3.11–3.13 recomendado. Desde la terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

En Linux/macOS sustituye `.\.venv\Scripts\python.exe` por `.venv/bin/python`. Abre la dirección local que imprime Streamlit. Ctrl+C detiene el servidor. No necesitas MySQL ni otro repositorio.

## Uso y privacidad

- Demostración: cuatro asientos ficticios y un presupuesto; se pueden añadir y revertir operaciones o restablecer todo el ejemplo desde Datos y respaldos.
- Empresarial: libro vacío independiente; primero captura saldos conciliados mediante asiento manual de apertura. No traslades cifras estimadas al libro real.
- Los archivos SQLite se crean en `runtime/`, excluido por `.gitignore`. No subas esa carpeta, exportaciones reales ni respaldos a GitHub. La exclusión no protege archivos publicados previamente. Ejecuta solo en localhost; no hay autenticación ni cifrado propio.
- Los escenarios son estimaciones editables, no asientos. Los parámetros numéricos pueden guardarse por nombre; los selectores y tablas de canales se vuelven a configurar al abrirlos.
- Los contactos son un directorio auxiliar; las cuentas por cobrar/pagar se registran por cuenta contable, no por tercero. No existe sincronización automática con inventario ni validación fiscal de IVA.

## Estructura

`dashboard/` interfaz; `src/` contabilidad y modelos; `data/` diario sintético; `results/` resultados reproducibles; `tests/` pruebas; `docs/` marco teórico y manual; `notebooks/` ejemplo reproducible. `runtime/` se genera localmente.

## Resultados y pruebas

La demostración registra capital de $100,000, compra neta de $30,000, venta neta de $18,000 con costo $10,000 y renta $4,000. Utilidad neta ilustrativa $4,000 antes de cualquier impuesto no registrado. Efectivo $82,080. La ecuación contable cuadra. Para regenerar resultados: `python -m src.generar_resultados` desde la raíz. Las pruebas verifican el motor, no certifican la interfaz ni el tratamiento fiscal.

## Autoría y límites

Proyecto académico desarrollado con asistencia de IA generativa. La autora debe revisar, ejecutar, adaptar y poder explicar las decisiones metodológicas y los resultados. Las hipótesis no constituyen predicciones calibradas con ventas reales. Véase [marco teórico](docs/Marco_teorico.md), [manual](docs/Manual.md) y [diccionario](docs/Diccionario.md).
