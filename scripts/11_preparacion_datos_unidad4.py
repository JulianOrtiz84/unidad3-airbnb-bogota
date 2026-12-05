"""Prepara y audita las variables para los modelos de la Unidad 4.

El script crea dos archivos analíticos separados:
1. Una fila por anfitrión para la regresión logística de condición superhost.
2. Una fila por anuncio para el modelo de conteo de reseñas.

Los datos originales y procesados permanecen en las carpetas locales ignoradas
por Git. No se eliminan observaciones por ser extremas.
"""

from pathlib import Path
import math

import pandas as pd


# Mantiene la misma población de alojamientos de la Unidad 3 para que los
# resultados sean comparables: alojamientos completos y habitaciones privadas.
TIPOS_INCLUIDOS = ["Entire home/apt", "Private room"]


def pedir_archivo() -> Path:
    """Solicita al usuario la ruta local del archivo de Inside Airbnb."""
    ruta = input(
        "Ruta de listings.csv.gz o listings.csv "
        "(Enter usa data/raw/listings.csv.gz): "
    ).strip().strip('"')

    # Si no se escribe una ruta, intenta usar la ubicación convencional del proyecto.
    if not ruta:
        archivo = Path(__file__).resolve().parents[1] / "data" / "raw" / "listings.csv.gz"
        if not archivo.is_file():
            raise FileNotFoundError(
                "No se ingresó una ruta y no existe data/raw/listings.csv.gz. "
                "Indique la ubicación local del archivo original."
            )
        return archivo

    # Convierte el texto ingresado en una ruta y comprueba que apunte a un archivo.
    archivo = Path(ruta)
    if archivo.is_dir():
        # Si se indica una carpeta, revisa primero ubicaciones convencionales
        # dentro de esa carpeta y su subcarpeta data/raw.
        candidatos = [
            archivo / "listings.csv.gz",
            archivo / "listings.csv",
            archivo / "data" / "raw" / "listings.csv.gz",
            archivo / "data" / "raw" / "listings.csv",
        ]
        encontrado = next((candidato for candidato in candidatos if candidato.is_file()), None)
        if encontrado is None:
            raise FileNotFoundError(
                f"No se encontró listings.csv.gz ni listings.csv en {archivo} "
                "ni en su subcarpeta data/raw. Indique la ruta completa al archivo."
            )
        return encontrado
    if not archivo.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {archivo}")
    return archivo


def limpiar_precio(precio: pd.Series) -> pd.Series:
    """Convierte precios con símbolo monetario a números decimales."""
    texto = (
        precio.astype("string")
        .str.strip()
        .str.replace(r"[$,]", "", regex=True)
    )
    return pd.to_numeric(texto, errors="coerce")


def cargar_y_filtrar(archivo: Path) -> pd.DataFrame:
    """Carga la captura y aplica los filtros definidos para ambos modelos."""
    # compression="infer" permite leer tanto CSV normal como CSV comprimido.
    datos = pd.read_csv(archivo, compression="infer", low_memory=False)

    # Declara explícitamente las columnas necesarias para los análisis.
    requeridas = [
        "id", "host_id", "host_is_superhost", "room_type", "accommodates",
        "price", "number_of_reviews_ltm", "number_of_reviews_l30d",
        "neighbourhood_cleansed", "minimum_nights",
    ]
    ausentes = [col for col in requeridas if col not in datos.columns]
    if ausentes:
        raise KeyError(f"Faltan columnas requeridas en la captura: {ausentes}")

    # Convierte campos de texto a variables numéricas y crea el logaritmo natural
    # del precio; el log se utiliza como predictor para representar su asimetría.
    datos["price_num"] = limpiar_precio(datos["price"])
    datos["accommodates_num"] = pd.to_numeric(
        datos["accommodates"], errors="coerce"
    )
    datos["reviews_ltm_num"] = pd.to_numeric(
        datos["number_of_reviews_ltm"], errors="coerce"
    )
    datos["reviews_l30d_num"] = pd.to_numeric(
        datos["number_of_reviews_l30d"], errors="coerce"
    )
    # Conserva estas dos características para una comparación ampliada posterior.
    # No forman parte de los filtros comunes, para no cambiar la muestra original.
    datos["minimum_nights_num"] = pd.to_numeric(
        datos["minimum_nights"], errors="coerce"
    )

    # Recodifica la respuesta logística como 1=superhost y 0=no superhost.
    mapa_superhost = {"t": 1, "f": 0, "true": 1, "false": 0}
    datos["superhost_num"] = (
        datos["host_is_superhost"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map(mapa_superhost)
    )

    # Conserva anuncios con precio positivo, capacidad positiva y tipo incluido.
    # También requiere identificador de anfitrión y variables de respuesta válidas.
    filtros = (
        datos["price_num"].gt(0)
        & datos["accommodates_num"].gt(0)
        & datos["room_type"].isin(TIPOS_INCLUIDOS)
        & datos["host_id"].notna()
        & datos["superhost_num"].notna()
        & datos["reviews_ltm_num"].notna()
        & datos["reviews_ltm_num"].ge(0)
    )
    modelo = datos.loc[filtros].copy()

    # Calcula el logaritmo después de filtrar, por lo que todos los precios son > 0.
    modelo["log_price"] = modelo["price_num"].map(math.log)
    return modelo


def crear_datos_logisticos(anuncios: pd.DataFrame) -> pd.DataFrame:
    """Resume el portafolio para dejar una observación por anfitrión."""
    # La categoría superhost pertenece al anfitrión, así que primero se comprueba
    # que no cambie entre sus anuncios en esta captura.
    estados_por_anfitrion = anuncios.groupby("host_id")["superhost_num"].nunique()
    inconsistentes = estados_por_anfitrion[estados_por_anfitrion > 1]
    if not inconsistentes.empty:
        raise ValueError(
            "Hay anfitriones con estados superhost inconsistentes; revise la captura."
        )

    # Agrega características del portafolio: cantidad de anuncios, capacidad
    # mediana, precio mediano en log y proporción de alojamientos completos.
    anfitriones = anuncios.groupby("host_id", as_index=False).agg(
        superhost=("superhost_num", "first"),
        cantidad_anuncios=("id", "size"),
        capacidad_mediana=("accommodates_num", "median"),
        log_precio_mediano=("log_price", "median"),
        proporcion_alojamiento_completo=(
            "room_type",
            lambda serie: serie.eq("Entire home/apt").mean(),
        ),
    )
    return anfitriones


def crear_datos_poisson(anuncios: pd.DataFrame) -> pd.DataFrame:
    """Conserva una observación por anuncio para el conteo anual de reseñas."""
    # El conteo anual es la respuesta; host_id se conserva para ajustar errores
    # estándar agrupados si los anuncios del mismo anfitrión están relacionados.
    columnas = [
        "id", "host_id", "reviews_ltm_num", "reviews_l30d_num", "superhost_num",
        "room_type", "accommodates_num", "log_price", "neighbourhood_cleansed",
        "minimum_nights_num",
    ]
    return anuncios[columnas].rename(
        columns={
            "reviews_ltm_num": "resenas_ultimos_12_meses",
            "reviews_l30d_num": "resenas_ultimos_30_dias",
            "superhost_num": "superhost",
            "accommodates_num": "capacidad",
            "minimum_nights_num": "minimum_nights",
        }
    )


def resumir_conteo(nombre: str, conteo: pd.Series) -> None:
    """Imprime estadísticas iniciales para evaluar los conteos y sus ceros."""
    media = conteo.mean()
    varianza = conteo.var()
    razon = varianza / media if media > 0 else float("nan")
    print(f"\n{nombre}")
    print("  Observaciones:", len(conteo))
    print("  Media:", round(media, 3))
    print("  Varianza:", round(varianza, 3))
    print("  Varianza / media:", round(razon, 3))
    print("  Ceros:", int(conteo.eq(0).sum()))
    print("  Máximo:", int(conteo.max()))


def main() -> None:
    """Ejecuta la preparación, presenta auditoría y guarda los dos archivos."""
    archivo = pedir_archivo()
    anuncios = cargar_y_filtrar(archivo)

    # Construye las bases con unidades de análisis distintas y explícitas.
    datos_logisticos = crear_datos_logisticos(anuncios)
    datos_poisson = crear_datos_poisson(anuncios)

    # Resume filtros y tamaños para documentar cómo se forma cada muestra.
    print("\n=== Auditoría de preparación de Unidad 4 ===")
    print("Archivo original:", archivo.name)
    print("Anuncios después de filtros comunes:", len(anuncios))
    print("Anfitriones únicos para logística:", len(datos_logisticos))
    print("Anuncios para Poisson:", len(datos_poisson))
    print("\nAnfitriones por condición superhost:")
    print(datos_logisticos["superhost"].value_counts().sort_index().to_string())
    print("\nAnuncios por tipo:")
    print(anuncios["room_type"].value_counts().to_string())

    # Compara la media y varianza de cada conteo; una razón alta es una alerta
    # descriptiva de sobredispersión, no una decisión automática de modelo.
    resumir_conteo("Reseñas en los últimos 12 meses", datos_poisson["resenas_ultimos_12_meses"])
    resumir_conteo("Reseñas en los últimos 30 días", datos_poisson["resenas_ultimos_30_dias"])

    # Guarda resultados derivados en data/processed, que se excluye de Git.
    raiz = Path(__file__).resolve().parents[1]
    salida = raiz / "data" / "processed"
    salida.mkdir(parents=True, exist_ok=True)
    datos_logisticos.to_csv(
        salida / "datos_logistico_superhost_anfitrion.csv", index=False
    )
    datos_poisson.to_csv(
        salida / "datos_poisson_resenas_anuncio.csv", index=False
    )

    print("\nArchivos guardados en:", salida)
    print("- datos_logistico_superhost_anfitrion.csv")
    print("- datos_poisson_resenas_anuncio.csv")
    print("\nLos conteos son descriptivos; aún falta ajustar y diagnosticar los modelos.")


if __name__ == "__main__":
    main()
