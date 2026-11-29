# assaycalc

[![PyPI](https://img.shields.io/pypi/v/assaycalc)](https://pypi.org/project/assaycalc/)
[![Python](https://img.shields.io/pypi/pyversions/assaycalc)](https://pypi.org/project/assaycalc/)
[![tests](https://github.com/martinhq30-hub/assaycalc/actions/workflows/tests.yml/badge.svg)](https://github.com/martinhq30-hub/assaycalc/actions/workflows/tests.yml)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)

Herramientas en Python para el procesamiento y validación de datos de assay geológico (sondajes de exploración minera).

## Manual de usuario

Guía completa con instalación, preparación de datos, uso desde la terminal y desde Python, explicación del compositado paso a paso, mensajes de error y glosario:

- 📘 [Manual de usuario en español (PDF)](docs/assaycalc_manual_es.pdf)
- 📗 [Manuale d'uso in italiano (PDF)](docs/assaycalc_manuale_it.pdf)

## Instalación

```bash
pip install assaycalc
```

## Uso rápido

```python
from assaycalc import leer_csv_assay, validar_assay, componer_assay, guardar_csv

COLUMNAS_LEY = ["Cu_pct"]  # Agrega aquí cualquier otra ley: "Au_gpt", "Ag_gpt", etc.

# 1. Leer datos de assay desde un CSV
#    (el archivo de ejemplo del repositorio está separado por ";")
df = leer_csv_assay("assay_original.csv", columnas_ley=COLUMNAS_LEY, separador=";")

# 2. Validar integridad de los datos
validar_assay(df, columnas_ley=COLUMNAS_LEY)

# 3. Generar compósitos de 2 metros ponderados por cada ley indicada
df_compositos = componer_assay(df, longitud_composito=2.0, columnas_ley=COLUMNAS_LEY)

# 4. Guardar el resultado (usa separador=";" si vas a abrirlo directo en Excel en español)
guardar_csv(df_compositos, "assay_compuesto.csv")
```

## Formato de entrada esperado

El CSV debe contener, como mínimo, estas columnas:

| Columna    | Descripción                            |
|------------|------------------------------------------|
| `hole_id`  | Identificador del sondaje               |
| `from`     | Profundidad inicial del intervalo (m)   |
| `to`       | Profundidad final del intervalo (m)     |

Además, debe incluir **una o más columnas de ley** (por ejemplo `Cu_pct`, `Au_gpt`, `Ag_gpt`), indicadas explícitamente mediante el parámetro `columnas_ley` en cada función.

## Validaciones incluidas

`validar_assay()` verifica automáticamente:

- Que no existan `hole_id` vacíos
- Que todos los intervalos tengan `from < to`
- Que no existan leyes negativas en ninguna de las columnas indicadas en `columnas_ley`
- Que no existan intervalos solapados dentro de un mismo sondaje

Si alguna validación falla, se lanza un `ValueError` con el detalle del problema.

## Compositado

`componer_assay()` divide cada sondaje en intervalos de longitud fija (por ejemplo, cada 2 metros) y calcula, para cada ley indicada en `columnas_ley`, el promedio ponderado por la longitud de cada intervalo original que cae dentro del compósito.

Los tramos sin ley (celdas vacías, por ejemplo intervalos no muestreados) **no se cuentan como ley cero**: se excluyen del promedio para no diluir el compósito. Si un compósito no tiene ningún tramo con dato, su ley queda vacía (`NaN`).

Cada compósito incluye la columna `longitud_muestreada`: cuántos metros del compósito están cubiertos por muestras. Con `longitud_minima` puedes descartar los compósitos demasiado cortos, como el último tramo de un sondaje:

```python
# El sondaje DDH-001 termina en 4.2 m: el compósito 4-6 m solo tiene 0.2 m muestreados.
# Con longitud_minima=1.0 ese compósito se descarta.
df_compositos = componer_assay(df, longitud_composito=2.0, columnas_ley=["Cu_pct"], longitud_minima=1.0)
```

## Resumen de leyes

`resumen_leyes()` devuelve, para cada ley, la cantidad de muestras, cuántas están vacías, el mínimo, el máximo, la media simple y la **media ponderada por longitud**, que es la que corresponde usar cuando los intervalos tienen largos distintos.

```python
from assaycalc import resumen_leyes

print(resumen_leyes(df, columnas_ley=["Cu_pct"]))
#    ley  muestras  vacias  minimo  maximo  media  media_ponderada
# Cu_pct         5       0    0.38     0.7   0.54            0.556
```

## Uso desde la terminal (sin programar)

Al instalar el paquete se instala también el comando `assaycalc`:

```bash
# Revisar que el assay (y opcionalmente el collar) no tenga errores
assaycalc validar assay.csv --ley Cu_pct --collar collar.csv

# Generar compósitos de 2 m y guardarlos (descartando los de menos de 1 m muestreado)
assaycalc componer assay.csv compositos.csv --ley Cu_pct Au_gpt --longitud 2 --minima 1

# Ver estadísticas de las leyes
assaycalc resumen assay.csv --ley Cu_pct
```

Si tu CSV viene de Excel en español (separado por `;`), agrega `--sep ";"`. Para que el resultado se abra bien en Excel, usa `--sep-salida ";"`.

## Trabajando con Collar (ubicación de sondajes)

Además de Assay, `assaycalc` permite leer y validar la tabla Collar, que contiene la ubicación de cada sondaje.

```python
from assaycalc import leer_csv_collar, validar_collar, validar_integridad_referencial

# 1. Leer datos de collar desde un CSV
df_collar = leer_csv_collar("collar.csv")

# 2. Validar integridad de collar (hole_id sin vacíos ni duplicados)
validar_collar(df_collar)

# 3. Verificar que todo hole_id de assay tenga su collar correspondiente
validar_integridad_referencial(df_collar, df)
```

### Formato de entrada esperado (Collar)

| Columna    | Descripción                          |
|------------|----------------------------------------|
| `hole_id`  | Identificador del sondaje (único)      |
| `x`        | Coordenada X del collar                |
| `y`        | Coordenada Y del collar                |
| `z`        | Coordenada Z (elevación) del collar    |

### Validaciones incluidas (Collar)

`validar_collar()` verifica que no existan `hole_id` vacíos ni duplicados (cada sondaje debe tener una única fila de collar).

`validar_integridad_referencial()` verifica que todo `hole_id` presente en Assay exista también en Collar, evitando sondajes "huérfanos" sin ubicación conocida.

## Exportar resultados

`guardar_csv()` acepta parámetros opcionales `separador` y `codificacion`. Por defecto usa coma (`,`) como separador, el estándar universal de CSV. Si vas a abrir el archivo con doble clic en Excel configurado en español, usa `separador=";"` para evitar que todo aparezca en una sola columna.

## Autores

- **Rodrigo** ([@martinhq30-hub](https://github.com/martinhq30-hub))
- **MaverickSeb** ([@maverickseb-gif](https://github.com/maverickseb-gif))

## Licencia

MIT — ver [LICENSE](https://github.com/martinhq30-hub/assaycalc/blob/main/LICENSE) para más detalles.