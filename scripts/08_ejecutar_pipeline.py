"""Ejecuta de principio a fin el análisis reproducible de Airbnb Bogotá.

Coloca primero listings.csv.gz o listings.csv en data/raw/. Las salidas
procesadas y la base original permanecen fuera del repositorio.
"""

from pathlib import Path
import subprocess
import sys


def main() -> None:
    proyecto = Path(__file__).resolve().parent.parent
    carpeta_datos = proyecto / "data" / "raw"
    candidatos = sorted(
        list(carpeta_datos.glob("listings.csv.gz"))
        + list(carpeta_datos.glob("listings.csv"))
    )
    if not candidatos:
        ruta = input(
            "No se encontró listings.csv.gz en data/raw. Pega la ruta completa: "
        ).strip().strip('"')
        archivo = Path(ruta)
        if not archivo.is_file():
            raise FileNotFoundError(f"No se encontró el archivo: {archivo}")
    elif len(candidatos) == 1:
        archivo = candidatos[0]
    else:
        print("Hay más de un archivo de datos:")
        for i, candidato in enumerate(candidatos, start=1):
            print(f"{i}. {candidato.name}")
        opcion = int(input("Selecciona el número del archivo que se analizará: "))
        archivo = candidatos[opcion - 1]

    etapas = [
        ("01_revision_base.py", str(archivo) + "\n"),
        ("02_preparacion_datos.py", str(archivo) + "\n"),
        ("03_regresion_lineal.py", None),
        ("04_diagnosticos_supuestos.py", None),
        ("05_comparar_errores_estandar.py", None),
        ("06_grafico_resultados_foro.py", None),
        ("07_generar_informe_foro.py", None),
        ("09_generar_manual_pdf.py", None),
        ("10_generar_resumen_foro.py", None),
    ]

    print(f"\nBase seleccionada: {archivo}")
    print("Se ejecutarán la revisión, limpieza, modelos, diagnósticos e informes.\n")
    for nombre, entrada in etapas:
        print(f"\n{'=' * 72}\nEtapa: {nombre}\n{'=' * 72}")
        comando = [sys.executable, str(proyecto / "scripts" / nombre)]
        subprocess.run(comando, input=entrada, text=True, check=True)

    print("\nProceso completo.")
    print("Informe HTML: informes/U3_Aporte_Foro_Airbnb_Bogota.html")
    print("Resumen punto por punto: informes/U3_Resumen_Foro_Punto_por_Punto.html")
    print("Manual PDF: output/pdf/Manual_Python_Analisis_Airbnb_Bogota.pdf")


if __name__ == "__main__":
    main()
