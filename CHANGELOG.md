# Cambios

## 0.3.0

- Nuevo comando `assaycalc` para validar, compositar y resumir desde la terminal.
- Nueva función `resumen_leyes()` con media simple y media ponderada por longitud.
- `componer_assay()` agrega la columna `longitud_muestreada` y el parámetro `longitud_minima`.
- `validar_assay()` detecta intervalos con `from` o `to` vacío.
- Los errores de columnas faltantes sugieren el separador correcto (`,` o `;`).
- Requiere Python 3.10 o superior.

## 0.2.2

- Corrección: en `componer_assay()` los tramos sin ley ya no se cuentan como ley cero.

## 0.2.1.1

- Versión publicada inicialmente en PyPI.
