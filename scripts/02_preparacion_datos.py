"""Etapa 2: preparar la base para el modelo de Airbnb Bogotá.

Aplica únicamente los filtros definidos por la pregunta: precio válido y
positivo, capacidad válida y positiva, y los dos tipos de alojamiento del
estudio. Los precios extremos se identifican para revisión, pero NO se borran.
"""

from pathlib import Path
import pandas as pd


TIPOS_INCLUIDOS = ["Entire home/apt", "Private room"]


def leer_archivo() -> Path:
    """Pide la ruta completa del CSV original."""
    ruta = input(
        "Pega la ruta completa de listings.csv.gz o listings.csv y presiona Enter: "
    ).strip().strip('"')
    archivo = Path(ruta)
    if not archivo.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {archivo}")
    return archivo


def limpiar_precio(serie: pd.Series) -> pd.Series:
    """Quita símbolo monetario y separadores de miles y convierte a número."""
    texto = (
        serie.astype("string")
        .str.strip()
        .str.replace(r"[$,]", "", regex=True)
    )
    return pd.to_numeric(texto, errors="coerce")


def main() -> None:
    archivo = leer_archivo()
    datos = pd.read_csv(archivo, compression="infer", low_memory=False)

    # Verifica que la captura contenga los campos centrales del estudio.
    requeridas = ["price", "accommodates", "room_type"]
    ausentes = [columna for columna in requeridas if columna not in datos.columns]
    if ausentes:
        raise KeyError(f"Faltan columnas requeridas: {ausentes}")

    # Convierte las variables a formato numérico sin reemplazar la columna original.
    datos["price_num"] = limpiar_precio(datos["price"])
    datos["accommodates_num"] = pd.to_numeric(
        datos["accommodates"], errors="coerce"
    )

    # Define explícitamente los criterios para conservar un anuncio.
    precio_valido = datos["price_num"].notna() & datos["price_num"].gt(0)
    capacidad_valida = (
        datos["accommodates_num"].notna()
        & datos["accommodates_num"].gt(0)
    )
    tipo_valido = datos["room_type"].isin(TIPOS_INCLUIDOS)
    conservar = precio_valido & capacidad_valida & tipo_valido

    # Mantiene los registros que cumplen todos los criterios del estudio.
    modelo = datos.loc[conservar].copy()
    modelo["room_type"] = pd.Categorical(
        modelo["room_type"],
        categories=TIPOS_INCLUIDOS,
        ordered=False,
    )
    modelo["log_price"] = modelo["price_num"].map(
        lambda precio: __import__("math").log(precio)
    )

    print("\n--- Conteos de preparación ---")
    print("Filas originales:", len(datos))
    print("Precios faltantes/no convertibles:", int(datos["price_num"].isna().sum()))
    print("Precios no positivos:", int(datos["price_num"].le(0).sum()))
    print("Capacidades faltantes/no numéricas:",
          int(datos["accommodates_num"].isna().sum()))
    print("Anuncios de otros tipos excluidos:",
          int((~tipo_valido).sum()))
    print("Anuncios que cumplen los filtros:", len(modelo))
    print("\nAnuncios por tipo de alojamiento en el análisis:")
    print(modelo["room_type"].value_counts().to_string())

    # Muestra estadísticos descriptivos para revisar escala y dispersión.
    resumen = modelo.groupby("room_type", observed=False)["price_num"].agg(
        cantidad="count",
        promedio="mean",
        mediana="median",
        desviacion_estandar="std",
        minimo="min",
        maximo="max",
    )
    print("\nResumen de precios por tipo:")
    print(resumen.round(2).to_string())

    # Guarda solo campos necesarios para el análisis y la revisión de independencia.
    columnas_salida = [
        columna for columna in [
            "id", "listing_url", "host_id", "name", "neighbourhood_cleansed",
            "price", "price_num", "log_price", "accommodates_num", "room_type",
            "price_quote_checkin_date", "price_quote_checkout_date",
            "price_quote_price_per_night", "price_quote_total_price",
        ]
        if columna in modelo.columns
    ]
    salida = Path(__file__).resolve().parents[1] / "data" / "processed"
    salida.mkdir(parents=True, exist_ok=True)
    modelo[columnas_salida].to_csv(
        salida / "datos_airbnb_modelo_inicial.csv", index=False
    )

    # Crea un archivo aparte con los 20 precios más altos para revisión manual.
    # Que un precio sea extremo no basta para concluir que es un error.
    columnas_revision = [
        columna for columna in [
            "id", "listing_url", "name", "neighbourhood_cleansed",
            "price", "price_num", "accommodates_num", "room_type",
            "price_quote_price_per_night", "price_quote_total_price",
        ]
        if columna in modelo.columns
    ]
    revision = modelo.nlargest(20, "price_num")[columnas_revision]
    revision.to_csv(salida / "revision_20_precios_mas_altos.csv", index=False)

    print("\nArchivos guardados en:", salida)
    print("- datos_airbnb_modelo_inicial.csv")
    print("- revision_20_precios_mas_altos.csv")
    print("\nNo se eliminaron precios extremos en esta etapa.")


if __name__ == "__main__":
    main()
