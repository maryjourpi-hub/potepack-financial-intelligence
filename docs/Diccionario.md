# Diccionario de datos

Diario CSV (MXN): `fecha` ISO AAAA-MM-DD; `referencia` identificador único de asiento (se repite en partidas del mismo asiento); `concepto` descripción; `clase` operacion/inversion/financiamiento/apertura/sin efectivo; `canal` centro de análisis; `cuenta` código de catálogo como texto; `debe`, `haber` montos no negativos con dos decimales. Cada fila debe contener solo un lado positivo; cada referencia debe cuadrar. Exportaciones también contienen id, nombre y grupo, que se ignoran al importar. Crear las cuentas adicionales antes de importar. El archivo `data/diario_demo.csv` es un ejemplo de estructura; no importarlo sobre la demo ya inicializada.

SQLite: `cuentas` código/nombre/grupo; `asientos` cabecera con referencia única; `partidas` FK a asiento y cuenta, debe/haber en centavos; `presupuesto` mes AAAA-MM y montos en centavos; `contactos` identificador/nombre/tipo/nota; `escenarios` nombre y parámetros JSON. Datos de demostración y empresa viven en archivos independientes.

Resultados: `balance_demo.csv` saldos; `resultados_demo.csv` ingresos/costos/gastos/utilidad; `riesgo_demo.csv` mes, p05, mediana, p95 de caja simulada (MXN). Los percentiles corresponden a trayectorias hipotéticas, no intervalos de confianza históricos.
