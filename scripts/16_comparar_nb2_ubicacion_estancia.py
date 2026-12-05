"""Compara NB2 base con NB2 ampliado por ubicación y mínimo de noches."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


# El modelo base conserva los predictores de la comparación anterior.
FORMULA_BASE = (
    "resenas_ultimos_12_meses ~ "
    "C(room_type, Treatment(reference='Entire home/apt')) + "
    "capacidad + log_price"
)

# El modelo ampliado añade ubicación y transforma mínimo de noches con log(1+x).
# Chapinero se usa como referencia porque es la categoría con más anuncios.
FORMULA_AMPLIADA = (
    "resenas_ultimos_12_meses ~ "
    "C(room_type, Treatment(reference='Entire home/apt')) + "
    "capacidad + log_price + "
    "C(neighbourhood_cleansed, Treatment(reference='Chapinero')) + "
    "log_minimum_nights"
)


def ajustar_nb2(formula: str, datos: pd.DataFrame):
    """Ajusta NB2 y agrupa los errores estándar por anfitrión."""
    return smf.negativebinomial(formula, data=datos).fit(
        method="bfgs",
        maxiter=400,
        disp=False,
        cov_type="cluster",
        cov_kwds={"groups": datos["host_id"]},
    )


def resumir_ajuste(nombre: str, resultado, datos: pd.DataFrame) -> dict:
    """Calcula ajuste, dispersión y ceros predichos para un modelo NB2."""
    # Obtiene conteos reales, promedios predichos y el parámetro de dispersión.
    y = datos["resenas_ultimos_12_meses"].to_numpy(dtype=float)
    mu = np.asarray(resultado.predict(datos), dtype=float)
    alpha = float(resultado.params["alpha"])

    # En NB2, la varianza condicional es mu + alpha por mu al cuadrado.
    varianza = mu + alpha * mu**2
    residuo_pearson = (y - mu) / np.sqrt(varianza)
    dispersion = float(np.sum(residuo_pearson**2) / resultado.df_resid)

    # Calcula el número esperado de ceros bajo la distribución NB2 ajustada.
    ceros_esperados = float(np.sum((1 + alpha * mu) ** (-1 / alpha)))

    # Calcula AIC y BIC con la misma fórmula para ambos modelos comparados.
    parametros = len(resultado.params)
    aic = -2 * resultado.llf + 2 * parametros
    bic = -2 * resultado.llf + np.log(resultado.nobs) * parametros

    return {
        "modelo": nombre,
        "n_anuncios": int(resultado.nobs),
        "parametros_estimados": parametros,
        "log_verosimilitud": float(resultado.llf),
        "AIC": float(aic),
        "BIC": float(bic),
        "alpha_NB2": alpha,
        "dispersion_Pearson_gl": dispersion,
        "ceros_observados": int(np.sum(y == 0)),
        "ceros_esperados": ceros_esperados,
        "convergencia": bool(resultado.mle_retvals.get("converged", False)),
    }


def construir_calibracion(
    nombre: str,
    resultado,
    datos: pd.DataFrame,
) -> pd.DataFrame:
    """Resume conteos y proporción de ceros observados/predichos por decil."""
    # Calcula la media predicha y la probabilidad de cero para cada anuncio.
    alpha = float(resultado.params["alpha"])
    prediccion = np.asarray(resultado.predict(datos), dtype=float)
    trabajo = pd.DataFrame(
        {
            "observado": datos["resenas_ultimos_12_meses"].to_numpy(),
            "predicho": prediccion,
            "probabilidad_cero_predicha": (1 + alpha * prediccion) ** (-1 / alpha),
        }
    )

    # Divide cada modelo en diez grupos de media predicha aproximadamente igual.
    trabajo["decil"] = pd.qcut(
        trabajo["predicho"], q=10, labels=False, duplicates="drop"
    )
    tabla = trabajo.groupby("decil", observed=True).agg(
        anuncios=("observado", "size"),
        media_observada=("observado", "mean"),
        media_predicha=("predicho", "mean"),
        ceros_observados=("observado", lambda serie: serie.eq(0).mean()),
        ceros_predichos=("probabilidad_cero_predicha", "mean"),
    ).reset_index()
    tabla.insert(0, "modelo", nombre)
    return tabla


def guardar_figura(calibracion: pd.DataFrame, ruta: Path) -> None:
    """Compara gráficamente la media y los ceros observados/predichos."""
    # Prepara un panel por modelo para comparar la calibración en los deciles.
    modelos = calibracion["modelo"].unique()
    figura, ejes = plt.subplots(2, 2, figsize=(12, 9))

    # Dibuja media predicha frente a media observada para cada especificación.
    for eje, nombre in zip(ejes[0], modelos):
        tabla = calibracion[calibracion["modelo"] == nombre]
        eje.plot(tabla["media_predicha"], tabla["media_observada"], marker="o")
        limite = max(tabla["media_predicha"].max(), tabla["media_observada"].max())
        eje.plot([0, limite], [0, limite], color="#b23a48", linestyle="--")
        eje.set_title(f"Conteo medio: {nombre}")
        eje.set_xlabel("Media predicha")
        eje.set_ylabel("Media observada")

    # Dibuja las proporciones de ceros observadas y predichas por decil.
    for eje, nombre in zip(ejes[1], modelos):
        tabla = calibracion[calibracion["modelo"] == nombre]
        eje.plot(
            tabla["decil"], tabla["ceros_observados"], marker="o", label="Observada"
        )
        eje.plot(
            tabla["decil"], tabla["ceros_predichos"], marker="s", label="Predicha"
        )
        eje.set_title(f"Proporción de ceros: {nombre}")
        eje.set_xlabel("Decil de media predicha")
        eje.set_ylabel("Proporción de anuncios sin reseñas")
        eje.legend()

    # Guarda la figura de calibración para revisión y posterior inclusión en el informe.
    figura.suptitle("Comparación de calibración: NB2 base y ampliado", fontsize=15)
    figura.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, dpi=180, bbox_inches="tight")
    plt.close(figura)


def main() -> None:
    """Ajusta ambas especificaciones en una muestra común y exporta la comparación."""
    # Resuelve las rutas del proyecto y verifica la base preparada para Unidad 4.
    raiz = Path(__file__).resolve().parents[1]
    entrada = raiz / "data" / "processed" / "datos_poisson_resenas_anuncio.csv"
    salida = raiz / "data" / "processed"
    if not entrada.is_file():
        raise FileNotFoundError(
            "Ejecute primero scripts/11_preparacion_datos_unidad4.py."
        )
    datos = pd.read_csv(entrada)

    # Verifica que la versión actual de la preparación incluya las variables nuevas.
    requeridas = ["neighbourhood_cleansed", "minimum_nights"]
    ausentes = [columna for columna in requeridas if columna not in datos.columns]
    if ausentes:
        raise KeyError(
            "Actualice la base ejecutando scripts/11_preparacion_datos_unidad4.py; "
            f"faltan columnas: {ausentes}"
        )

    # Limpia mínimo de noches y exige casos completos para la comparación ampliada.
    datos["minimum_nights"] = pd.to_numeric(datos["minimum_nights"], errors="coerce")
    muestra = datos.dropna(
        subset=["minimum_nights", "neighbourhood_cleansed"]
    ).copy()
    muestra = muestra[muestra["minimum_nights"].ge(0)].copy()

    # Transforma mínimo de noches con log(1+x) para reducir el efecto de valores altos.
    muestra["log_minimum_nights"] = np.log1p(muestra["minimum_nights"])

    # Ajusta el modelo base y el ampliado usando exactamente las mismas filas.
    modelo_base = ajustar_nb2(FORMULA_BASE, muestra)
    modelo_ampliado = ajustar_nb2(FORMULA_AMPLIADA, muestra)

    # Calcula indicadores comparables y tablas de calibración por modelo.
    metricas = pd.DataFrame(
        [
            resumir_ajuste("NB2 base", modelo_base, muestra),
            resumir_ajuste("NB2 + ubicación + mínimo de noches", modelo_ampliado, muestra),
        ]
    )
    calibracion = pd.concat(
        [
            construir_calibracion("NB2 base", modelo_base, muestra),
            construir_calibracion(
                "NB2 + ubicación + mínimo de noches", modelo_ampliado, muestra
            ),
        ],
        ignore_index=True,
    )

    # Guarda coeficientes e intervalos del modelo ampliado, incluyendo factores de barrio.
    intervalo = modelo_ampliado.conf_int()
    coeficientes = pd.DataFrame(
        {
            "termino": modelo_ampliado.params.index,
            "coeficiente_log": modelo_ampliado.params.values,
            "error_estandar_agrupado": modelo_ampliado.bse.values,
            "valor_p": modelo_ampliado.pvalues.values,
            "IC95_inferior_log": intervalo[0].values,
            "IC95_superior_log": intervalo[1].values,
        }
    )
    coeficientes = coeficientes[coeficientes["termino"] != "alpha"].copy()
    coeficientes["IRR"] = np.exp(coeficientes["coeficiente_log"])
    coeficientes["IC95_inferior_IRR"] = np.exp(coeficientes["IC95_inferior_log"])
    coeficientes["IC95_superior_IRR"] = np.exp(coeficientes["IC95_superior_log"])

    # Exporta resultados en archivos locales que no se incluyen en Git.
    salida.mkdir(parents=True, exist_ok=True)
    metricas.to_csv(salida / "comparacion_nb2_base_ampliado.csv", index=False)
    calibracion.to_csv(salida / "calibracion_nb2_base_ampliado.csv", index=False)
    coeficientes.to_csv(salida / "coeficientes_nb2_ampliado.csv", index=False)

    # Produce una figura de comparación de medias y proporción de ceros.
    figura = raiz / "figuras" / "comparacion_calibracion_nb2.png"
    guardar_figura(calibracion, figura)

    # Imprime métricas y efectos centrales para facilitar la lectura del resultado.
    print("=== NB2 base frente a NB2 ampliado ===")
    print("Muestra común:", len(muestra))
    print("Casos excluidos por datos incompletos en ubicación/mínimo de noches:", len(datos) - len(muestra))
    print("\nAjuste y diagnósticos:")
    print(metricas.round(3).to_string(index=False))
    principales = coeficientes[
        coeficientes["termino"].str.contains(
            "Private room|capacidad|log_price|log_minimum_nights", regex=True
        )
    ].copy()
    principales["valor_p"] = principales["valor_p"].map(
        lambda valor: "<0.001" if valor < 0.001 else f"{valor:.3f}"
    )
    print("\nEfectos principales e IRR del modelo ampliado:")
    print(
        principales[[
            "termino", "coeficiente_log", "error_estandar_agrupado", "valor_p",
            "IC95_inferior_IRR", "IC95_superior_IRR", "IRR",
        ]].round(4).to_string(index=False)
    )
    print("\nTablas guardadas en:", salida)
    print("Figura guardada en:", figura)


if __name__ == "__main__":
    main()
