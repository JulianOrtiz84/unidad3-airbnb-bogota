"""Compara Poisson y binomial negativa para el conteo anual de reseñas.

Ambos modelos usan los mismos anuncios y predictores. En los dos, la
incertidumbre se calcula con errores agrupados por anfitrión.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf


# Define una respuesta de conteo y predictores que no incluyen el estado
# superhost, para reducir el riesgo de circularidad con el historial de reseñas.
RESPUESTA = "resenas_ultimos_12_meses"
FORMULA = (
    "resenas_ultimos_12_meses ~ "
    "C(room_type, Treatment(reference='Entire home/apt')) + "
    "capacidad + log_price"
)


def resumen_modelo(nombre: str, resultado, conteo: pd.Series) -> dict:
    """Calcula métricas comparables y evalúa la cantidad de ceros predicha."""
    # Obtiene el promedio condicional estimado para cada anuncio.
    media_ajustada = resultado.predict()

    # Calcula la probabilidad de cero según la distribución ajustada.
    if nombre == "Poisson":
        probabilidad_cero = np.exp(-media_ajustada)
        dispersion = resultado.pearson_chi2 / resultado.df_resid
    else:
        # En NB2, la varianza es mu + alpha * mu^2 y alpha estima sobredispersión.
        alpha = float(resultado.params["alpha"])
        probabilidad_cero = (1 + alpha * media_ajustada) ** (-1 / alpha)
        varianza_ajustada = media_ajustada + alpha * media_ajustada**2
        pearson = (conteo.to_numpy() - media_ajustada) / np.sqrt(varianza_ajustada)
        dispersion = float(np.sum(pearson**2) / resultado.df_resid)

    # Ajusta el modelo nulo de la misma familia para calcular pseudo-R² de McFadden.
    if nombre == "Poisson":
        nulo = smf.glm(
            formula=f"{RESPUESTA} ~ 1",
            data=resultado.model.data.frame,
            family=sm.families.Poisson(),
        ).fit()
    else:
        nulo = smf.negativebinomial(
            formula=f"{RESPUESTA} ~ 1",
            data=resultado.model.data.frame,
        ).fit(disp=False, maxiter=300)

    # Calcula AIC y BIC desde la misma log-verosimilitud y el mismo conteo de
    # parámetros para que la comparación entre GLM Poisson y NB2 sea coherente.
    numero_parametros = len(resultado.params)
    aic = -2 * resultado.llf + 2 * numero_parametros
    bic = -2 * resultado.llf + np.log(resultado.nobs) * numero_parametros

    return {
        "modelo": nombre,
        "n_anuncios": int(resultado.nobs),
        "log_verosimilitud": float(resultado.llf),
        "AIC": float(aic),
        "BIC": float(bic),
        "pseudo_R2_McFadden": float(1 - resultado.llf / nulo.llf),
        "dispersion_Pearson_gl": float(dispersion),
        "ceros_observados": int(conteo.eq(0).sum()),
        "ceros_esperados": float(probabilidad_cero.sum()),
    }


def tabla_coeficientes(nombre: str, resultado) -> pd.DataFrame:
    """Prepara coeficientes, incertidumbre agrupada e IRR por modelo."""
    # Omite alpha de la tabla de predictores: es el parámetro de dispersión NB2.
    terminos = [t for t in resultado.params.index if t != "alpha"]
    intervalo = resultado.conf_int().loc[terminos]
    tabla = pd.DataFrame(
        {
            "modelo": nombre,
            "termino": terminos,
            "coeficiente_log": resultado.params.loc[terminos].to_numpy(),
            "error_estandar_agrupado": resultado.bse.loc[terminos].to_numpy(),
            "valor_p": resultado.pvalues.loc[terminos].to_numpy(),
            "IC95_inferior_log": intervalo[0].to_numpy(),
            "IC95_superior_log": intervalo[1].to_numpy(),
        }
    )

    # Exponencia la escala logarítmica para interpretar razones de tasas.
    tabla["IRR"] = np.exp(tabla["coeficiente_log"])
    tabla["IC95_inferior_IRR"] = np.exp(tabla["IC95_inferior_log"])
    tabla["IC95_superior_IRR"] = np.exp(tabla["IC95_superior_log"])
    return tabla


def main() -> None:
    """Ajusta ambos modelos, compara diagnósticos y guarda tablas derivadas."""
    # Localiza el proyecto y la base por anuncio generada en la preparación U4.
    raiz = Path(__file__).resolve().parents[1]
    entrada = raiz / "data" / "processed" / "datos_poisson_resenas_anuncio.csv"
    salida = raiz / "data" / "processed"
    if not entrada.is_file():
        raise FileNotFoundError(
            "Ejecute primero scripts/11_preparacion_datos_unidad4.py."
        )
    datos = pd.read_csv(entrada)
    grupos = datos["host_id"]
    conteo = datos[RESPUESTA]

    # Reestima Poisson para que la comparación use exactamente la misma muestra.
    poisson = smf.glm(
        formula=FORMULA,
        data=datos,
        family=sm.families.Poisson(),
    ).fit(cov_type="cluster", cov_kwds={"groups": grupos})

    # Ajusta la binomial negativa NB2, cuya varianza puede crecer más rápido que
    # la media; conserva errores agrupados para los anuncios del mismo anfitrión.
    negativa = smf.negativebinomial(FORMULA, data=datos).fit(
        method="bfgs",
        maxiter=300,
        disp=False,
        cov_type="cluster",
        cov_kwds={"groups": grupos},
    )

    # Resume criterios de información, dispersión y ceros para comparar ajuste.
    metricas = pd.DataFrame(
        [
            resumen_modelo("Poisson", poisson, conteo),
            resumen_modelo("Binomial negativa NB2", negativa, conteo),
        ]
    )

    # Reúne resultados para comparar la dirección, tamaño e incertidumbre de cada IRR.
    coeficientes = pd.concat(
        [
            tabla_coeficientes("Poisson", poisson),
            tabla_coeficientes("Binomial negativa NB2", negativa),
        ],
        ignore_index=True,
    )

    # Guarda las tablas en la carpeta de resultados locales, excluida de Git.
    salida.mkdir(parents=True, exist_ok=True)
    metricas.to_csv(salida / "comparacion_modelos_conteo.csv", index=False)
    coeficientes.to_csv(salida / "coeficientes_modelos_conteo.csv", index=False)

    # Imprime los resúmenes para revisar los resultados en la terminal.
    print("=== Comparación de modelos de conteo ===")
    print("Anuncios:", len(datos))
    print("Anfitriones únicos:", datos["host_id"].nunique())
    print("\nAjuste, dispersión y ceros:")
    print(metricas.round(3).to_string(index=False))
    print("\nCoeficientes, errores agrupados, intervalos e IRR:")
    impresion = coeficientes.copy()
    impresion["valor_p"] = impresion["valor_p"].map(
        lambda valor: "<0.001" if valor < 0.001 else f"{valor:.3f}"
    )
    print(impresion.round(4).to_string(index=False))
    print("\nTablas guardadas en:", salida)
    print(
        "\nUn AIC menor favorece el ajuste relativo entre estos modelos; "
        "también deben revisarse dispersión, ceros y residuos."
    )


if __name__ == "__main__":
    main()
