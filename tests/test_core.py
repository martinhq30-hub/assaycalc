"""Tests para assaycalc.core"""

import pandas as pd
import pytest

from assaycalc.core import (
    componer_assay,
    guardar_csv,
    leer_csv_assay,
    leer_csv_collar,
    resumen_leyes,
    validar_assay,
    validar_collar,
    validar_integridad_referencial,
)

# ---------- Fixtures ----------

@pytest.fixture
def df_valido():
    return pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-01", "DDH-01"],
        "from": [0.0, 2.0, 4.0],
        "to": [2.0, 4.0, 6.0],
        "Cu_pct": [0.5, 1.0, 0.3],
    })


# ---------- Tests: leer_csv_assay ----------

def test_leer_csv_assay_lee_correctamente(tmp_path, df_valido):
    ruta = tmp_path / "assay.csv"
    df_valido.to_csv(ruta, index=False)

    resultado = leer_csv_assay(str(ruta), columnas_ley=["Cu_pct"])

    assert list(resultado.columns) == list(df_valido.columns)
    assert len(resultado) == 3


def test_leer_csv_assay_falla_si_faltan_columnas(tmp_path):
    df_incompleto = pd.DataFrame({"hole_id": ["DDH-01"], "from": [0.0]})
    ruta = tmp_path / "assay_incompleto.csv"
    df_incompleto.to_csv(ruta, index=False)

    with pytest.raises(ValueError, match="Faltan columnas requeridas"):
        leer_csv_assay(str(ruta), columnas_ley=["Cu_pct"])

def test_leer_csv_assay_respeta_separador_personalizado(tmp_path):
    """leer_csv_assay debe poder leer archivos separados por ; además de ,."""
    ruta = tmp_path / "assay_punto_coma.csv"
    ruta.write_text("hole_id;from;to;Cu_pct\nDDH-01;0.0;2.0;0.5\n")

    df = leer_csv_assay(str(ruta), columnas_ley=["Cu_pct"], separador=";")

    assert list(df.columns) == ["hole_id", "from", "to", "Cu_pct"]
    assert df.loc[0, "hole_id"] == "DDH-01"

# ---------- Tests: validar_assay ----------

def test_validar_assay_pasa_con_datos_correctos(df_valido):
    # No debe lanzar ninguna excepción
    validar_assay(df_valido, columnas_ley=["Cu_pct"])


def test_validar_assay_falla_con_hole_id_vacio(df_valido):
    df_valido.loc[0, "hole_id"] = None

    with pytest.raises(ValueError, match="hole_id vacío"):
        validar_assay(df_valido, columnas_ley=["Cu_pct"])


def test_validar_assay_falla_con_from_mayor_igual_to(df_valido):
    df_valido.loc[0, "from"] = 5.0
    df_valido.loc[0, "to"] = 2.0

    with pytest.raises(ValueError, match="'from' >= 'to'"):
        validar_assay(df_valido, columnas_ley=["Cu_pct"])


def test_validar_assay_falla_con_ley_negativa(df_valido):
    df_valido.loc[0, "Cu_pct"] = -0.1

    with pytest.raises(ValueError, match="negativas"):
        validar_assay(df_valido, columnas_ley=["Cu_pct"])


def test_validar_assay_falla_con_intervalos_solapados():
    df_solapado = pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-01"],
        "from": [0.0, 1.0],
        "to": [2.0, 3.0],
        "Cu_pct": [0.5, 0.8],
    })

    with pytest.raises(ValueError, match="solapados"):
        validar_assay(df_solapado, columnas_ley=["Cu_pct"])


# ---------- Tests: componer_assay ----------

def test_componer_assay_genera_compositos_correctos(df_valido):
    resultado = componer_assay(df_valido, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    assert len(resultado) == 3
    assert list(resultado["from"]) == [0.0, 2.0, 4.0]
    assert list(resultado["to"]) == [2.0, 4.0, 6.0]
    # El primer intervalo coincide exactamente con un compósito de 2m
    assert resultado.loc[0, "Cu_pct"] == 0.5


def test_componer_assay_pondera_correctamente_intervalo_parcial():
    # Un intervalo de 0 a 3m con ley 1.0, compositado cada 2m
    df = pd.DataFrame({
        "hole_id": ["DDH-01"],
        "from": [0.0],
        "to": [3.0],
        "Cu_pct": [1.0],
    })

    resultado = componer_assay(df, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    # Ambos compósitos (0-2 y 2-4) deben tener ley 1.0,
    # ya que todo el intervalo original tiene la misma ley
    assert resultado["Cu_pct"].tolist() == [1.0, 1.0]


def test_componer_assay_ignora_tramos_sin_ley():
    # 0-1m con ley 1.0 y 1-2m sin muestra: la ley faltante no debe contarse
    # como cero (eso daría 0.5 y diluiría el compósito).
    df = pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-01"],
        "from": [0.0, 1.0],
        "to": [1.0, 2.0],
        "Cu_pct": [1.0, None],
    })

    resultado = componer_assay(df, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    assert resultado.loc[0, "Cu_pct"] == 1.0


def test_componer_assay_devuelve_nan_si_el_composito_no_tiene_ley():
    df = pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-01"],
        "from": [0.0, 2.0],
        "to": [2.0, 4.0],
        "Cu_pct": [None, 0.8],
    })

    resultado = componer_assay(df, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    assert pd.isna(resultado.loc[0, "Cu_pct"])
    assert resultado.loc[1, "Cu_pct"] == 0.8


def test_componer_assay_devuelve_dataframe_vacio_si_no_hay_datos():
    df_vacio = pd.DataFrame(columns=["hole_id", "from", "to", "Cu_pct"])

    resultado = componer_assay(df_vacio, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    assert resultado.empty


# ---------- Tests: guardar_csv ----------

def test_guardar_csv_crea_archivo_correctamente(tmp_path, df_valido):
    ruta = tmp_path / "salida.csv"

    guardar_csv(df_valido, str(ruta))

    assert ruta.exists()
    df_leido = pd.read_csv(ruta)
    assert len(df_leido) == len(df_valido)

# ---------- Tests: collar ----------

@pytest.fixture
def df_collar_valido():
    return pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-02"],
        "x": [500.0, 520.0],
        "y": [1200.0, 1210.0],
        "z": [3400.0, 3390.0],
    })


def test_leer_csv_collar_falla_si_faltan_columnas(tmp_path):
    df_incompleto = pd.DataFrame({"hole_id": ["DDH-01"], "x": [500.0]})
    ruta = tmp_path / "collar_incompleto.csv"
    df_incompleto.to_csv(ruta, index=False)

    with pytest.raises(ValueError, match="Faltan columnas requeridas en collar"):
        leer_csv_collar(str(ruta))


def test_validar_collar_pasa_con_datos_correctos(df_collar_valido):
    validar_collar(df_collar_valido)


def test_validar_collar_falla_con_hole_id_duplicado(df_collar_valido):
    df_collar_valido.loc[1, "hole_id"] = "DDH-01"

    with pytest.raises(ValueError, match="duplicados"):
        validar_collar(df_collar_valido)


def test_validar_integridad_referencial_pasa_cuando_todo_coincide(df_collar_valido, df_valido):
    validar_integridad_referencial(df_collar_valido, df_valido)


def test_validar_integridad_referencial_falla_con_hole_id_huerfano(df_collar_valido):
    df_assay_huerfano = pd.DataFrame({
        "hole_id": ["DDH-99"],
        "from": [0.0],
        "to": [2.0],
        "Cu_pct": [0.5],
    })

    with pytest.raises(ValueError, match="sin collar correspondiente"):
        validar_integridad_referencial(df_collar_valido, df_assay_huerfano)

def test_leer_csv_collar_respeta_separador_personalizado(tmp_path):
    """leer_csv_collar debe poder leer archivos separados por ; además de ,."""
    ruta = tmp_path / "collar_punto_coma.csv"
    ruta.write_text("hole_id;x;y;z\nDDH-01;500.0;1200.0;3400.0\n")

    df = leer_csv_collar(str(ruta), separador=";")

    assert list(df.columns) == ["hole_id", "x", "y", "z"]
    assert df.loc[0, "hole_id"] == "DDH-01"

# ---------- Tests: mejoras 0.3.0 ----------

def test_validar_assay_falla_con_from_o_to_vacio(df_valido):
    df_valido.loc[1, "to"] = None

    with pytest.raises(ValueError, match="'from' o 'to' vacío"):
        validar_assay(df_valido, columnas_ley=["Cu_pct"])


def test_componer_assay_informa_longitud_muestreada():
    # Sondaje de 0 a 3 m compositado cada 2 m: el segundo compósito solo
    # tiene 1 m muestreado.
    df = pd.DataFrame({"hole_id": ["DDH-01"], "from": [0.0], "to": [3.0], "Cu_pct": [1.0]})

    resultado = componer_assay(df, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    assert resultado["longitud_muestreada"].tolist() == [2.0, 1.0]


def test_componer_assay_descarta_compositos_cortos():
    df = pd.DataFrame({"hole_id": ["DDH-01"], "from": [0.0], "to": [3.0], "Cu_pct": [1.0]})

    resultado = componer_assay(
        df, longitud_composito=2.0, columnas_ley=["Cu_pct"], longitud_minima=1.5
    )

    assert resultado["from"].tolist() == [0.0]


def test_componer_assay_rechaza_longitud_no_positiva(df_valido):
    with pytest.raises(ValueError, match="mayor que cero"):
        componer_assay(df_valido, longitud_composito=0, columnas_ley=["Cu_pct"])


def test_componer_assay_vacio_conserva_columnas():
    df_vacio = pd.DataFrame(columns=["hole_id", "from", "to", "Cu_pct"])

    resultado = componer_assay(df_vacio, longitud_composito=2.0, columnas_ley=["Cu_pct"])

    assert list(resultado.columns) == ["hole_id", "from", "to", "longitud_muestreada", "Cu_pct"]


def test_resumen_leyes_calcula_media_ponderada():
    # 1 m con 1.0 y 3 m con 2.0: media simple 1.5, ponderada (1 + 6) / 4 = 1.75
    df = pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-01", "DDH-01"],
        "from": [0.0, 1.0, 4.0],
        "to": [1.0, 4.0, 5.0],
        "Cu_pct": [1.0, 2.0, None],
    })

    resumen = resumen_leyes(df, columnas_ley=["Cu_pct"]).iloc[0]

    assert resumen["muestras"] == 2
    assert resumen["vacias"] == 1
    assert resumen["media"] == 1.5
    assert resumen["media_ponderada"] == 1.75


def test_leer_csv_assay_sugiere_separador(tmp_path):
    ruta = tmp_path / "assay_excel.csv"
    ruta.write_text("hole_id;from;to;Cu_pct\nDDH-01;0.0;2.0;0.5\n")

    with pytest.raises(ValueError, match="prueba separador=';'"):
        leer_csv_assay(str(ruta), columnas_ley=["Cu_pct"])
