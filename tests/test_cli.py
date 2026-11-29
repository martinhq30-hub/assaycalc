"""Tests para la línea de comandos de assaycalc."""

import pandas as pd

from assaycalc.cli import main


def _crear_assay(tmp_path):
    ruta = tmp_path / "assay.csv"
    pd.DataFrame({
        "hole_id": ["DDH-01", "DDH-01", "DDH-02"],
        "from": [0.0, 2.0, 0.0],
        "to": [2.0, 4.0, 2.0],
        "Cu_pct": [0.5, 1.0, 0.3],
    }).to_csv(ruta, index=False)
    return ruta


def test_validar_ok(tmp_path, capsys):
    ruta = _crear_assay(tmp_path)

    codigo = main(["validar", str(ruta), "--ley", "Cu_pct"])

    assert codigo == 0
    assert "3 intervalos en 2 sondajes" in capsys.readouterr().out


def test_validar_con_collar_huerfano_devuelve_error(tmp_path, capsys):
    ruta = _crear_assay(tmp_path)
    collar = tmp_path / "collar.csv"
    pd.DataFrame({"hole_id": ["DDH-01"], "x": [1.0], "y": [2.0], "z": [3.0]}).to_csv(
        collar, index=False
    )

    codigo = main(["validar", str(ruta), "--ley", "Cu_pct", "--collar", str(collar)])

    assert codigo == 1
    assert "sin collar correspondiente" in capsys.readouterr().err


def test_componer_guarda_archivo(tmp_path, capsys):
    ruta = _crear_assay(tmp_path)
    salida = tmp_path / "compositos.csv"

    codigo = main([
        "componer", str(ruta), str(salida), "--ley", "Cu_pct", "--longitud", "2",
    ])

    assert codigo == 0
    assert len(pd.read_csv(salida)) == 3


def test_resumen_muestra_media_ponderada(tmp_path, capsys):
    ruta = _crear_assay(tmp_path)

    codigo = main(["resumen", str(ruta), "--ley", "Cu_pct"])

    assert codigo == 0
    assert "media_ponderada" in capsys.readouterr().out


def test_archivo_inexistente_devuelve_error(tmp_path, capsys):
    codigo = main(["resumen", str(tmp_path / "no_existe.csv"), "--ley", "Cu_pct"])

    assert codigo == 1
    assert "Error" in capsys.readouterr().err
