"""Revisa residuos y calibración del modelo NB2 para reseñas de Airbnb."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import nbinom, norm, probplot


# Usa la misma respuesta y los mismos predictores de la comparación de modelos.
RESPUESTA = "resenas_ultimos_12_meses"
FORMULA = (
    "resenas_ultimos_12_meses ~ "
    "C(room_type, Treatment(reference='Entire home/apt')) + "
    "capacidad + log_price"
)


def calcular_residuos_cuantilicos(
    observados: np.ndarray,
    medias: np.ndarray,
    alpha: float,
) -> np.ndarray:
    """Calcula residuos cuantílicos aleatorizados para conteos NB2."""
    # El parámetro alpha define la dispersión NB2; size es su inverso.
    size = 1 / alpha
    probabilidades = size / (size + medias)

    # Para una respuesta discreta, el residuo usa un valor aleatorio entre
    # F(y-1) y F(y), donde F es la función de distribución NB2 ajustada.
    limite_inferior = nbinom.cdf(observados - 1, size, probabilidades)
    limite_superior = nbinom.cdf(observados, size, probabilidades)

    # Fija semilla para que la figura sea reproducible entre ejecuciones.
    generador = np.random.default_rng(20261205)
    uniforme = generador.uniform(limite_inferior, limite_superior)

    # Evita infinitos si el valor aleatorio queda exactamente en 0 o 1.
    uniforme = np.clip(uniforme, 1e-10, 1 - 1e-10)
    return norm.ppf(uniforme)


def main() -> None:
    """Ajusta NB2, genera diagnósticos gráficos y exporta tablas de calibración."""
    # Resuelve rutas desde la ubicación del script y carga la base ya preparada.
    raiz = Path(__file__).resolve().parents[1]
    entrada = raiz / "data" / "processed" / "datos_poisson_resenas_anuncio.csv"
    carpeta_figuras = raiz / "figuras"
    carpeta_datos = raiz / "data" / "processed"
    if not entrada.is_file():
        raise FileNotFoundError(
            "Ejecute primero scripts/11_preparacion_datos_unidad4.py."
        )
    datos = pd.read_csv(entrada)

    # Estima NB2 con errores agrupados por anfitrión, como en la comparación previa.
    # El agrupamiento afecta errores estándar; la predicción usa la media ajustada.
    modelo = smf.negativebinomial(FORMULA, data=datos).fit(
        method="bfgs",
        maxiter=300,
        disp=False,
        cov_type="cluster",
        cov_kwds={"groups": datos["host_id"]},
    )
    observados = datos[RESPUESTA].to_numpy(dtype=float)
    medias = np.asarray(modelo.predict(), dtype=float)
    alpha = float(modelo.params["alpha"])

    # Calcula residuos cuantílicos aleatorizados y agrupa predicciones en deciles.
    residuos = calcular_residuos_cuantilicos(observados, medias, alpha)
    datos_grafico = pd.DataFrame(
        {
            "observado": observados,
            "media_predicha": medias,
            "residuo_cuantilico": residuos,
        }
    )
    datos_grafico["decil_predicho"] = pd.qcut(
        datos_grafico["media_predicha"], q=10, labels=False, duplicates="drop"
    )

    # Resume calibración de la media y de los ceros por grupo de predicción.
    calibracion = datos_grafico.groupby("decil_predicho", observed=True).agg(
        anuncios=("observado", "size"),
        media_observada=("observado", "mean"),
        media_predicha=("media_predicha", "mean"),
        proporcion_ceros_observada=("observado", lambda s: s.eq(0).mean()),
        proporcion_ceros_predicha=(
            "media_predicha",
            lambda s: np.mean((1 + alpha * s) ** (-1 / alpha)),
        ),
    ).reset_index()

    # Resume dispersión residual, parámetro alpha y diferencia global de ceros.
    varianza_nb = medias + alpha * medias**2
    pearson = (observados - medias) / np.sqrt(varianza_nb)
    dispersion_residual = float(np.sum(pearson**2) / modelo.df_resid)
    ceros_observados = int((observados == 0).sum())
    prob_cero = (1 + alpha * medias) ** (-1 / alpha)
    ceros_predichos = float(prob_cero.sum())
    resumen = pd.DataFrame(
        [
            ("Anuncios", len(datos)),
            ("Anfitriones únicos", datos["host_id"].nunique()),
            ("Alpha NB2", alpha),
            ("Dispersión Pearson residual / gl", dispersion_residual),
            ("Ceros observados", ceros_observados),
            ("Ceros esperados bajo NB2", ceros_predichos),
        ],
        columns=["indicador", "valor"],
    )

    # Crea un panel de cuatro diagnósticos: residuos, normalidad y calibración.
    figura, ejes = plt.subplots(2, 2, figsize=(13, 9))

    # Revisa patrones en los residuos cuantílicos frente a la media predicha.
    ejes[0, 0].scatter(medias, residuos, alpha=0.18, s=12, color="#315a7d")
    ejes[0, 0].axhline(0, color="#b23a48", linestyle="--", linewidth=1)
    ejes[0, 0].set_title("Residuos cuantílicos vs. media ajustada")
    ejes[0, 0].set_xlabel("Media condicional predicha")
    ejes[0, 0].set_ylabel("Residuo cuantílico")

    # Contrasta los cuantiles de los residuos con los de una distribución normal.
    teoricos, muestrales = probplot(residuos, dist="norm", fit=False)
    ejes[0, 1].scatter(teoricos, muestrales, alpha=0.25, s=12, color="#56876d")
    minimo = min(np.min(teoricos), np.min(muestrales))
    maximo = max(np.max(teoricos), np.max(muestrales))
    ejes[0, 1].plot([minimo, maximo], [minimo, maximo], color="#b23a48", linestyle="--")
    ejes[0, 1].set_title("Gráfico Q-Q de residuos cuantílicos")
    ejes[0, 1].set_xlabel("Cuantiles teóricos normales")
    ejes[0, 1].set_ylabel("Cuantiles observados")

    # Evalúa si el conteo promedio observado acompaña el valor predicho por decil.
    ejes[1, 0].plot(
        calibracion["media_predicha"], calibracion["media_observada"],
        marker="o", color="#315a7d",
    )
    limite = max(
        calibracion["media_predicha"].max(), calibracion["media_observada"].max()
    )
    ejes[1, 0].plot([0, limite], [0, limite], color="#b23a48", linestyle="--")
    ejes[1, 0].set_title("Media observada y predicha por decil")
    ejes[1, 0].set_xlabel("Media predicha")
    ejes[1, 0].set_ylabel("Media observada")

    # Contrasta la proporción de ceros observada con la predicha por NB2.
    ejes[1, 1].plot(
        calibracion["decil_predicho"], calibracion["proporcion_ceros_observada"],
        marker="o", label="Observada", color="#315a7d",
    )
    ejes[1, 1].plot(
        calibracion["decil_predicho"], calibracion["proporcion_ceros_predicha"],
        marker="s", label="Predicha por NB2", color="#d08a32",
    )
    ejes[1, 1].set_title("Proporción de ceros por decil")
    ejes[1, 1].set_xlabel("Decil de la media predicha")
    ejes[1, 1].set_ylabel("Proporción de anuncios sin reseñas")
    ejes[1, 1].legend()

    # Ajusta espacios y guarda la figura en la carpeta de resultados gráficos.
    figura.suptitle("Diagnósticos del modelo binomial negativo NB2", fontsize=15)
    figura.tight_layout()
    carpeta_figuras.mkdir(parents=True, exist_ok=True)
    ruta_figura = carpeta_figuras / "diagnosticos_binomial_negativa_resenas.png"
    figura.savefig(ruta_figura, dpi=180, bbox_inches="tight")
    plt.close(figura)

    # Exporta las métricas y la calibración para su interpretación y reporte.
    resumen.to_csv(carpeta_datos / "diagnosticos_nb2_resenas.csv", index=False)
    calibracion.to_csv(carpeta_datos / "calibracion_nb2_resenas.csv", index=False)

    # Informa resultados en consola y recuerda que los diagnósticos son conjuntos.
    print("=== Diagnósticos de binomial negativa NB2 ===")
    print(resumen.round(3).to_string(index=False))
    print("\nCalibración por deciles:")
    print(calibracion.round(3).to_string(index=False))
    print("\nFigura guardada en:", ruta_figura)
    print("Tablas guardadas en:", carpeta_datos)
    print(
        "\nLos gráficos complementan, pero no sustituyen, la evaluación de la "
        "pregunta, variables, dependencia y calidad de los datos."
    )


if __name__ == "__main__":
    main()
