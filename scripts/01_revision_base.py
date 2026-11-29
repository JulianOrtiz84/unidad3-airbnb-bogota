"""Etapa 1: revisar la base de Inside Airbnb antes de filtrarla.

Inspecciona dimensiones, variables, tipos de alojamiento, faltantes y precios
extremos. No elimina anuncios; primero se revisan los datos observados.
"""

from pathlib import Path
import pandas as pd


def pedir_archivo() -> Path:
    """Solicita la ruta local al CSV o CSV comprimido."""
    ruta = input(
        "Pega la ruta completa de listings.csv.gz o listings.csv y presiona Enter: "
    ).strip().strip('"')
    archivo = Path(ruta)
    if not archivo.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {archivo}")
    return archivo


def main() -> None:
    archivo = pedir_archivo()

    # Pandas detecta si el CSV está comprimido por su extensión.
    datos = pd.read_csv(archivo, compression="infer", low_memory=False)

    print(f"\nArchivo leído: {archivo.name}")
    print("Filas y columnas:", datos.shape)

    # Confirma que existan las variables requeridas para el análisis.
    variables_necesarias = ["price", "accommodates", "room_type"]
    faltantes = [v for v in variables_necesarias if v not in datos.columns]
    if faltantes:
        raise KeyError(f"Faltan variables necesarias: {faltantes}")

    print("\nVariables disponibles:")
    print(datos.columns.tolist())
    print("\nPrimeros registros de las variables principales:")
    print(datos[variables_necesarias].head().to_string(index=False))

    print("\nAnuncios por tipo de alojamiento:")
    print(datos["room_type"].value_counts(dropna=False).to_string())

    # Quita el símbolo de moneda y las comas de miles antes de convertir.
    precio_limpio = (
        datos["price"].astype("string").str.strip()
        .str.replace(r"[$,]", "", regex=True)
    )
    datos["price_num"] = pd.to_numeric(precio_limpio, errors="coerce")
    datos["accommodates_num"] = pd.to_numeric(
        datos["accommodates"], errors="coerce"
    )

    print("\nResumen del precio convertido a número:")
    print(datos["price_num"].describe().to_string())
    print("\nPrecios faltantes o no convertibles:", datos["price_num"].isna().sum())
    print("Precios iguales o menores que cero:", int(datos["price_num"].le(0).sum()))
    print("Capacidad faltante o no numérica:", datos["accommodates_num"].isna().sum())

    # Inspecciona los precios más altos; no los excluye en esta etapa.
    columnas_revision = [
        c for c in [
            "name", "price", "price_num", "accommodates", "room_type",
            "neighbourhood_cleansed", "listing_url"
        ] if c in datos.columns
    ]
    print("\nDiez precios más altos para revisión, sin eliminarlos:")
    extremos = datos.nlargest(10, "price_num")[columnas_revision]
    print(extremos.to_string(index=False))

    print("\nRevisión inicial terminada. No se han filtrado ni eliminado anuncios.")


if __name__ == "__main__":
    main()
