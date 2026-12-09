# Marco teórico y metodológico
## PotePack Financial Intelligence — Proyecto 02
Mary Jose Uribe Pimienta · Cálculo Actuarial

### 1. Problema, justificación y objetivo
Una comercializadora que importa envases debe financiar compras antes de cobrar ventas. El inventario es un activo, no efectivo disponible, y una venta a crédito puede producir utilidad sin generar caja. El objetivo es desarrollar un sistema reproducible que registre operaciones y permita evaluar liquidez, rentabilidad, deuda, importaciones y decisiones comerciales bajo incertidumbre. Se distingue del proyecto 01 porque su unidad de análisis es la posición financiera de toda la empresa y no la demanda por SKU.

### 2. Datos y supuestos
El caso público es completamente sintético. Cuatro asientos de enero de 2026 ilustran una aportación de capital, compra, venta y renta. No se conoce el saldo contable real de PotePack ni existe una serie de ventas suficiente para estimar parámetros. Por ello, el espacio empresarial inicia vacío. Las tasas, costos, márgenes, probabilidades y plazos de los simuladores son entradas modificables, no estimaciones empíricas. Se utiliza MXN y periodos mensuales; IVA ilustrativo configurable, sin cálculo fiscal certificado.

### 3. Partida doble y estados financieros
Para todo asiento, la suma del debe debe igualar la suma del haber. Los importes se almacenan en centavos enteros para evitar errores de representación monetaria. La transacción SQLite es atómica: si una partida falla, no se guarda el asiento. Una referencia única evita duplicados. El activo y los gastos tienen naturaleza normalmente deudora; el pasivo, capital e ingresos, acreedora. La ecuación es A = P + C, incluyendo el resultado acumulado en C. El resultado neto es ingresos menos costo de ventas, gastos operativos, intereses e impuestos registrados. La reversión intercambia debe y haber, preservando la referencia original. No se implementa cierre anual ni depreciación automática.

Ejemplo: venta neta 18,000, IVA ilustrativo 2,880, costo 10,000. Cargo a bancos 20,880 y a costo 10,000; abono a ventas 18,000, IVA 2,880 e inventario 10,000. Ambos lados suman 30,880. La compra de 30,000 más 4,800 de IVA reduce caja en 34,800. Después de renta de 4,000, caja = 100,000 - 34,800 + 20,880 - 4,000 = 82,080. Utilidad = 18,000 - 10,000 - 4,000 = 4,000. Inventario final 20,000; activo 106,880 (incluye IVA auxiliar de compras); pasivo 2,880; capital 104,000. La diferencia contable es cero.

El flujo directo agrupa movimientos de la cuenta 1100 en operación, inversión, financiamiento y apertura según la clasificación indicada por el usuario. Saldo final = saldo inicial + flujo neto. Razón corriente = activo corriente / pasivo corriente; prueba rápida = (caja + clientes)/pasivo corriente; endeudamiento = pasivo/activo; margen neto = utilidad/ingreso. ROA y ROE utilizan saldos finales, no promedios ni anualización. Denominadores no positivos producen valor no definido. Los presupuestos comparan cada mes real contra plan y distinguen variación favorable de diferencia aritmética.

### 4. Matemáticas financieras
Para tasa efectiva anual i_a, tasa mensual i = (1+i_a)^(1/12)-1, pues (1+i)^12=1+i_a. El interés simple produce C(1+in); el compuesto C(1+i)^n. El valor presente de un flujo F_t es F_t/(1+i)^t. VPN = suma desde t=0 hasta n de F_t/(1+i)^t; F_0 es negativo para inversión. La TIR es la raíz del VPN; se usa bisección solo para flujos convencionales (desembolso inicial seguido de cobros no negativos) donde VPN es decreciente. No se interpreta como una tasa garantizada. La recuperación simple I/F ignora descuento y solo aplica a flujo uniforme positivo; si supera el horizonte no se recupera dentro de él.

Una anualidad vencida de pago R tiene valor presente R[1-(1+i)^(-n)]/i. Despejando R se obtiene la mensualidad de un préstamo; interés del mes = saldo inicial por i, abono = pago menos interés. En tasa cero R=C/n. Para un fondo de ahorro con meta M, R=M i/[(1+i)^n-1]; si los depósitos son anticipados se divide R entre (1+i). El último abono se ajusta para liquidar saldo matemático; no incluye comisiones ni redondeos contractuales.

### 5. Rentabilidad, planeación y decisiones
Con precio p, costo variable v, gasto fijo G y cantidad q, utilidad operativa simplificada = q(p-v)-G. Si p>v, equilibrio = techo(G/(p-v)); si no, no hay equilibrio positivo para gastos fijos positivos. Ejemplo: p=30, v=12, G=15,000, equilibrio=834 piezas. La contribución por canal resta costo de venta y gastos comerciales directos registrados (publicidad, envío y comisión); no es utilidad neta por canal. Un descuento d sobre precio original reduce contribución por ticket a ticket*(margen-d) suponiendo costo constante. La contratación se evalúa mediante tickets adicionales de equilibrio.

La proyección determinista usa ventas cobradas V_t=V_1(1+g)^(t-1), caja B_t=B_(t-1)+V_t*m-G. Los costos se suponen pagados en el mismo periodo y proporcionales a ventas. No modela crédito comercial, impuestos, deuda ni inversión a menos que se representen en los supuestos de forma explícita; no es un estado financiero proyectado completo. Se analizan 6, 12 y 24 meses.

### 6. Incertidumbre y riesgo
Se simulan 5,000 trayectorias con semilla 42. Las ventas de cada mes son V exp(-sigma²/2+sigma Z), Z normal estándar independiente. La corrección -sigma²/2 conserva la media V. Para cada trayectoria se acumula caja con margen y gastos constantes. Probabilidad de déficit = número de trayectorias con algún saldo mensual negativo / 5,000. Pérdida L = caja inicial menos caja final; VaR95 es percentil 95 de L; CVaR95 es media del 5% de pérdidas mayores (aproximación empírica). Ambos pueden ser negativos si se genera caja. No son probabilidades históricas validadas; no se incluye estacionalidad, correlación ni colas calibradas.

Para una obligación USD U, costo MXN = U*S. Se simula S=S0 exp(-s²/2+s Z), con s=volatilidad anual*raíz(meses/12). Se muestran percentiles 5,50,95 y sensibilidad determinista a ±10% del tipo de cambio en VPN. No hay datos de mercado en vivo ni cobertura contratada; los resultados dependen de las hipótesis.

### 7. Marketing financiero y optimización
CLV simplificado = suma de ticket*margen*r^(t-1)/(1+i)^t, t=1..n, menos CAC. Supone una compra por periodo condicionada a retención constante r, sin heterogeneidad. El presupuesto de canales se asigna maximizando suma x_j*(contribución_j/CAC_j-1), sujeto a 0<=x_j<=tope_j y suma x_j<=presupuesto. Con rendimientos constantes, la solución óptima continua se obtiene llenando canales de mayor rendimiento positivo primero; un intercambio desde un canal inferior a uno superior aumenta el objetivo. Puede dejar presupuesto sin usar. No modela saturación, atribución causal ni clientes enteros. Los parámetros podrán alimentarse con datos del futuro proyecto de marketing.

### 8. Metodología reproducible
1. Definir catálogo y registrar asientos sintéticos independientes del libro real.
2. Validar fechas, cuentas, montos y equilibrio antes de escribir en SQLite.
3. Agregar saldos por cuenta, periodo y canal para obtener estados y razones.
4. Configurar hipótesis financieras y transformar tasas a periodos homogéneos.
5. Evaluar escenarios deterministas, sensibilidad y simulación con semilla fija.
6. Comparar resultados con identidades conocidas y pruebas automatizadas; exportar resultados CSV.
7. Interpretar límites: ausencia de datos históricos impide calibrar y validar predicciones; al tener datos reales se requiere conciliación, revisión profesional y recalibración.

### 9. Conclusión
El prototipo demuestra cómo conectar registros contables y matemáticas actuariales sin confundir resultados simulados con hechos financieros. Su utilidad es apoyar decisiones y establecer una base de captura real. No sustituye un sistema fiscal, auditoría o asesoría profesional; es una herramienta local de gestión administrativa de un solo usuario.

### 10. Referencias conceptuales
- Kellison, S. G. (2009). *The Theory of Interest*, 3.ª ed. McGraw-Hill.
- Ross, S. A., Westerfield, R. W. y Jordan, B. D. *Fundamentals of Corporate Finance*. McGraw-Hill.
- Glasserman, P. (2004). *Monte Carlo Methods in Financial Engineering*. Springer.
- Documentación de Python: https://docs.python.org/3/library/sqlite3.html
- Documentación de NumPy: https://numpy.org/doc/

El desarrollo contó con asistencia de IA; las hipótesis y conclusiones deben revisarse y defenderse por la autora.
