"""Línea de comandos de assaycalc.

Ejemplos:
    assaycalc validar assay.csv --ley Cu_pct --collar collar.csv
    assaycalc componer assay.csv compositos.csv --ley Cu_pct Au_gpt --longitud 2
    assaycalc resumen assay.csv --ley Cu_pct
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from assaycalc import __version__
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


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="assaycalc",
        description="Valida, composita y resume datos de assay de sondajes mineros.",
    )
    parser.add_argument("--version", action="version", version=f"assaycalc {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    def opciones_comunes(p: argparse.ArgumentParser) -> None:
        p.add_argument("assay", help="Archivo CSV de assay (hole_id, from, to y leyes).")
        p.add_argument(
            "--ley", nargs="+", required=True, metavar="COLUMNA",
            help="Columnas de ley, p. ej. --ley Cu_pct Au_gpt",
        )
        p.add_argument(
            "--sep", default=",",
            help='Separador del CSV: "," (por defecto) o ";" si viene de Excel en español.',
        )

    p_validar = sub.add_parser("validar", help="Revisa la integridad del assay (y del collar).")
    opciones_comunes(p_validar)
    p_validar.add_argument("--collar", help="CSV de collar para validar también la ubicación.")

    p_componer = sub.add_parser("componer", help="Genera compósitos de longitud fija.")
    opciones_comunes(p_componer)
    p_componer.add_argument("salida", help="Archivo CSV donde guardar los compósitos.")
    p_componer.add_argument(
        "--longitud", type=float, required=True, help="Largo de cada compósito en metros."
    )
    p_componer.add_argument(
        "--minima", type=float, default=0.0,
        help="Descarta compósitos con menos metros muestreados que este valor.",
    )
    p_componer.add_argument(
        "--sep-salida", default=",", help='Separador del CSV de salida (usa ";" para Excel).'
    )

    p_resumen = sub.add_parser("resumen", help="Muestra estadísticas de cada ley.")
    opciones_comunes(p_resumen)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _crear_parser().parse_args(argv)

    try:
        df = leer_csv_assay(args.assay, columnas_ley=args.ley, separador=args.sep)

        if args.comando == "validar":
            validar_assay(df, columnas_ley=args.ley)
            mensaje = f"Assay correcto: {len(df)} intervalos en {df['hole_id'].nunique()} sondajes."
            if args.collar:
                df_collar = leer_csv_collar(args.collar, separador=args.sep)
                validar_collar(df_collar)
                validar_integridad_referencial(df_collar, df)
                mensaje += f" Collar correcto: {len(df_collar)} sondajes."
            print(mensaje)

        elif args.comando == "componer":
            validar_assay(df, columnas_ley=args.ley)
            compositos = componer_assay(
                df, longitud_composito=args.longitud, columnas_ley=args.ley,
                longitud_minima=args.minima,
            )
            guardar_csv(compositos, args.salida, separador=args.sep_salida)
            print(f"{len(compositos)} compósitos guardados en {args.salida}")

        elif args.comando == "resumen":
            print(resumen_leyes(df, columnas_ley=args.ley).to_string(index=False))

    except (ValueError, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
