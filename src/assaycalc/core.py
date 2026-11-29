"""Procesamiento de datos de assay geológico, con soporte multi-elemento."""

from collections.abc import Sequence

import pandas as pd

COLUMNAS_BASE = {"hole_id", "from", "to"}


def _pista_separador(df: pd.DataFrame, separador: str) -> str:
    """Sugiere otro separador si el CSV se leyó como una sola columna."""
    if len(df.columns) == 1:
        otro = ";" if separador == "," else ","
        return f". El archivo parece usar '{otro}' como separador: prueba separador='{otro}'."
    return ""


def leer_csv_assay(ruta: str, columnas_ley: Sequence[str], separador: str = ",") -> pd.DataFrame:
    """Lee un archivo CSV de assay y devuelve un DataFrame.

    Args:
        ruta: Ruta del archivo CSV.
        columnas_ley: Nombres de las columnas de ley a exigir/procesar.
        separador: Carácter separador de columnas del archivo de entrada.
            Usa "," (por defecto) o ";" si el archivo viene de Excel
            configurado en español.
    """
    df = pd.read_csv(ruta, sep=separador)
    columnas_requeridas = COLUMNAS_BASE | set(columnas_ley)
    columnas_faltantes = columnas_requeridas - set(df.columns)
    if columnas_faltantes:
        raise ValueError(
            f"Faltan columnas requeridas: {sorted(columnas_faltantes)}"
            + _pista_separador(df, separador)
        )
    return df


def validar_assay(df: pd.DataFrame, columnas_ley: Sequence[str]) -> None:
    """Valida reglas mínimas de integridad sobre los datos de assay."""
    if df["hole_id"].isna().any():
        raise ValueError("Existen filas con hole_id vacío.")

    if df["from"].isna().any() or df["to"].isna().any():
        raise ValueError("Existen intervalos con 'from' o 'to' vacío.")

    if (df["from"] >= df["to"]).any():
        raise ValueError("Existen intervalos donde 'from' >= 'to'.")

    for columna in columnas_ley:
        if (df[columna] < 0).any():
            raise ValueError(f"Existen leyes negativas en la columna '{columna}'.")

    for hole_id, grupo in df.groupby("hole_id"):
        grupo_ordenado = grupo.sort_values("from")
        solapes = (
            grupo_ordenado["from"].iloc[1:].to_numpy()
            < grupo_ordenado["to"].iloc[:-1].to_numpy()
        )
        if solapes.any():
            raise ValueError(f"Intervalos solapados en el sondaje {hole_id}.")


def componer_assay(
    df: pd.DataFrame,
    longitud_composito: float,
    columnas_ley: Sequence[str],
    longitud_minima: float = 0.0,
) -> pd.DataFrame:
    """Genera compósitos de longitud fija ponderando cada ley por longitud.

    Args:
        df: Datos de assay con columnas hole_id, from, to y las leyes.
        longitud_composito: Largo de cada compósito en metros (p. ej. 2.0).
        columnas_ley: Columnas de ley a compositar.
        longitud_minima: Descarta los compósitos cuya longitud muestreada
            sea menor a este valor. Útil para no usar compósitos cortos del
            final del sondaje o de tramos con pocas muestras. Por defecto 0
            (se conservan todos).

    Returns:
        DataFrame con hole_id, from, to, longitud_muestreada y una columna
        por cada ley. ``longitud_muestreada`` indica cuántos metros del
        compósito están cubiertos por muestras.
    """
    if longitud_composito <= 0:
        raise ValueError("longitud_composito debe ser mayor que cero.")
    if longitud_minima < 0:
        raise ValueError("longitud_minima no puede ser negativa.")

    resultados = []

    for hole_id, grupo in df.groupby("hole_id"):
        grupo = grupo.sort_values("from").reset_index(drop=True)
        profundidad_max = grupo["to"].max()
        inicio = 0.0

        while inicio < profundidad_max:
            fin = inicio + longitud_composito
            interseccion = grupo[(grupo["from"] < fin) & (grupo["to"] > inicio)]

            if not interseccion.empty:
                largos = (
                    interseccion["to"].clip(upper=fin)
                    - interseccion["from"].clip(lower=inicio)
                )
                longitud_muestreada = round(float(largos.sum()), 3)
                if longitud_muestreada < longitud_minima:
                    inicio = fin
                    continue

                fila = {
                    "hole_id": hole_id,
                    "from": inicio,
                    "to": fin,
                    "longitud_muestreada": longitud_muestreada,
                }

                for columna in columnas_ley:
                    # Los tramos sin ley (NaN) no se cuentan como ley cero:
                    # se excluyen del promedio para no diluir el compósito.
                    con_dato = interseccion[columna].notna()
                    largo_con_dato = largos[con_dato].sum()
                    if largo_con_dato > 0:
                        ley_ponderada = (
                            interseccion.loc[con_dato, columna] * largos[con_dato]
                        ).sum() / largo_con_dato
                        fila[columna] = round(ley_ponderada, 3)
                    else:
                        fila[columna] = float("nan")

                resultados.append(fila)

            inicio = fin

    columnas = ["hole_id", "from", "to", "longitud_muestreada", *columnas_ley]
    return pd.DataFrame(resultados, columns=columnas)


def resumen_leyes(df: pd.DataFrame, columnas_ley: Sequence[str]) -> pd.DataFrame:
    """Resume cada ley: cantidad de muestras, vacías, mínimo, máximo y medias.

    La media ponderada usa la longitud de cada intervalo (to - from), que es
    la forma correcta de promediar leyes de intervalos de distinto largo.

    Returns:
        DataFrame con una fila por ley y las columnas: ley, muestras,
        vacias, minimo, maximo, media, media_ponderada.
    """
    largos = df["to"] - df["from"]
    filas = []
    for columna in columnas_ley:
        valores = df[columna]
        con_dato = valores.notna()
        largo_con_dato = largos[con_dato].sum()
        media_ponderada = (
            (valores[con_dato] * largos[con_dato]).sum() / largo_con_dato
            if largo_con_dato > 0
            else float("nan")
        )
        filas.append({
            "ley": columna,
            "muestras": int(con_dato.sum()),
            "vacias": int((~con_dato).sum()),
            "minimo": valores.min(),
            "maximo": valores.max(),
            "media": round(float(valores.mean()), 3) if con_dato.any() else float("nan"),
            "media_ponderada": round(float(media_ponderada), 3),
        })
    return pd.DataFrame(
        filas,
        columns=["ley", "muestras", "vacias", "minimo", "maximo", "media", "media_ponderada"],
    )


def guardar_csv(
    df: pd.DataFrame,
    ruta: str,
    separador: str = ",",
    codificacion: str = "utf-8-sig",
) -> None:
    """Guarda un DataFrame como archivo CSV.

    Args:
        df: DataFrame a guardar.
        ruta: Ruta destino del archivo CSV.
        separador: Carácter separador de columnas. Usa "," (estándar
            internacional, por defecto) o ";" si el archivo se abrirá
            directamente con doble clic en Excel configurado en español.
        codificacion: Codificación del archivo. "utf-8-sig" (por defecto)
            incluye un BOM que hace que Excel detecte UTF-8 correctamente
            y evita que tildes o "ñ" se vean corruptas.
    """
    df.to_csv(ruta, index=False, sep=separador, encoding=codificacion)

COLUMNAS_COLLAR = {"hole_id", "x", "y", "z"}


def leer_csv_collar(ruta: str, separador: str = ",") -> pd.DataFrame:
    """Lee un archivo CSV de collar (ubicación de sondajes).

    Args:
        ruta: Ruta del archivo CSV con columnas hole_id, x, y, z.
        separador: Carácter separador de columnas del archivo de entrada.
    """
    df = pd.read_csv(ruta, sep=separador)
    columnas_faltantes = COLUMNAS_COLLAR - set(df.columns)
    if columnas_faltantes:
        raise ValueError(
            f"Faltan columnas requeridas en collar: {sorted(columnas_faltantes)}"
            + _pista_separador(df, separador)
        )
    return df

def validar_collar(df: pd.DataFrame) -> None:
    """Valida reglas mínimas de integridad sobre los datos de collar."""
    if df["hole_id"].isna().any():
        raise ValueError("Existen filas de collar con hole_id vacío.")

    duplicados = df["hole_id"][df["hole_id"].duplicated()]
    if not duplicados.empty:
        raise ValueError(
            f"Existen hole_id duplicados en collar: {set(duplicados)}"
        )


def validar_integridad_referencial(df_collar: pd.DataFrame, df_assay: pd.DataFrame) -> None:
    """Verifica que todo hole_id en assay exista también en collar."""
    hole_ids_collar = set(df_collar["hole_id"])
    hole_ids_assay = set(df_assay["hole_id"])

    huerfanos = hole_ids_assay - hole_ids_collar
    if huerfanos:
        raise ValueError(
            f"Existen hole_id en assay sin collar correspondiente: {huerfanos}"
        )