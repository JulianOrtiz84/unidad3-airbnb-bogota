"""Estima un modelo Poisson para el conteo de reseñas por anuncio.

La unidad de análisis es el anuncio. Los errores estándar se agrupan por
anfitrión para reconocer que un mismo anfitrión puede tener varios anuncios.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
from patsy import dmatrix


# Define el conteo anual como respuesta y el conjunto de predictores acordado.
RESPUESTA = "resenas_ultimos_12_meses"
FORMULA = (
    "resenas_ultimos_12_meses ~ "
    "C(room_type, Treatment(reference='Entire home/apt')) + "
    "capacidad + log_price"
)


def main() -> None:
    """Ajusta Poisson, calcula diagnósticos iniciales y exporta sus resultados."""
    # Calcula las rutas relativas al proyecto para que el script funcione desde
    # cualquier carpeta de trabajo de Visual Studio Code.
    raiz = Path(__file__).resolve().parents[1]
    entrada = raiz / "data" / "processed" / "datos_poisson_resenas_anuncio.csv"
    salida = raiz / "data" / "processed"

    # La base se genera en el paso previo de preparación de la Unidad 4.
    if not entrada.is_file():
        raise FileNotFoundError(
            "No existe la base preparada. Ejecute primero "
            "scripts/11_preparacion_datos_unidad4.py."
        )
    datos = pd.read_csv(entrada)

    # Comprueba las columnas y la naturaleza de conteo de la respuesta.
    requeridas = [RESPUESTA, "room_type", "capacidad", "log_price", "host_id"]
    ausentes = [columna for columna in requeridas if columna not in datos.columns]
    if ausentes:
        raise KeyError(f"Faltan variables requeridas: {ausentes}")
    if datos[RESPUESTA].lt(0).any() or not np.allclose(
        datos[RESPUESTA], np.round(datos[RESPUESTA])
    ):
        raise ValueError("La respuesta debe ser un conteo entero no negativo.")

    # Ajusta el GLM Poisson con enlace logarítmico y errores agrupados por host.
    # El agrupamiento afecta la incertidumbre; no elimina la sobredispersión.
    modelo = smf.glm(
        formula=FORMULA,
        data=datos,
        family=sm.families.Poisson(),
    ).fit(
        cov_type="cluster",
        cov_kwds={"groups": datos["host_id"]},
    )

    # Reúne estimaciones e intervalos con errores agrupados por anfitrión.
    intervalo = modelo.conf_int()
    tabla = pd.DataFrame(
        {
            "termino": modelo.params.index,
            "coeficiente_log": modelo.params.values,
            "error_estandar_agrupado": modelo.bse.values,
            "valor_p": modelo.pvalues.values,
            "IC95_inferior_log": intervalo[0].values,
            "IC95_superior_log": intervalo[1].values,
        }
    )

    # Exponencia los coeficientes para expresarlos como razones de tasas (IRR).
    # Un IRR de 1,10 equivale a una tasa esperada 10 % mayor, ceteris paribus.
    tabla["IRR"] = np.exp(tabla["coeficiente_log"])
    tabla["IC95_inferior_IRR"] = np.exp(tabla["IC95_inferior_log"])
    tabla["IC95_superior_IRR"] = np.exp(tabla["IC95_superior_log"])

    # Calcula razones de Pearson y devianza por grados de libertad residuales.
    # Valores bastante mayores que 1 alertan que Poisson podría subestimar la
    # variabilidad; son diagnósticos iniciales que deben acompañarse de residuos.
    dispersion_pearson = modelo.pearson_chi2 / modelo.df_resid
    dispersion_devianza = modelo.deviance / modelo.df_resid

    # Compara los ceros observados con los que predice la distribución Poisson.
    media_ajustada = modelo.predict(datos)
    ceros_observados = int(datos[RESPUESTA].eq(0).sum())
    ceros_esperados = float(np.exp(-media_ajustada).sum())

    # Calcula el pseudo-R² de McFadden comparando con un modelo de solo intercepto.
    modelo_nulo = smf.glm(
        formula=f"{RESPUESTA} ~ 1",
        data=datos,
        family=sm.families.Poisson(),
    ).fit()
    pseudo_r2 = 1 - modelo.llf / modelo_nulo.llf

    # Construye la matriz del diseño y calcula VIF para revisar redundancia lineal.
    matriz = dmatrix(
        "C(room_type, Treatment(reference='Entire home/apt')) + "
        "capacidad + log_price",
        data=datos,
        return_type="dataframe",
    )
    tabla_vif = pd.DataFrame(
        {
            "variable": matriz.columns,
            "VIF": [
                variance_inflation_factor(matriz.to_numpy(), indice)
                for indice in range(matriz.shape[1])
            ],
        }
    )
    tabla_vif = tabla_vif[
        ~tabla_vif["variable"].str.startswith("Intercept")
    ].reset_index(drop=True)

    # Guarda un resumen de ajuste y dispersión sin presentarlo como R² lineal.
    metricas = pd.DataFrame(
        [
            ("Anuncios", len(datos)),
            ("Anfitriones únicos", datos["host_id"].nunique()),
            ("Media observada del conteo", datos[RESPUESTA].mean()),
            ("Varianza observada del conteo", datos[RESPUESTA].var()),
            ("Ceros observados", ceros_observados),
            ("Ceros esperados bajo Poisson", ceros_esperados),
            ("Dispersión Pearson / gl", dispersion_pearson),
            ("Devianza / gl", dispersion_devianza),
            ("Log-verosimilitud", modelo.llf),
            ("AIC", modelo.aic),
            ("Pseudo-R² de McFadden", pseudo_r2),
        ],
        columns=["indicador", "valor"],
    )

    # Escribe las tablas derivadas en la carpeta que permanece local y fuera de Git.
    salida.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(salida / "resultados_poisson_resenas.csv", index=False)
    tabla_vif.to_csv(salida / "vif_poisson_resenas.csv", index=False)
    metricas.to_csv(salida / "metricas_poisson_resenas.csv", index=False)

    # Imprime los resultados principales para revisar el modelo en la terminal.
    tabla_impresion = tabla.copy()
    tabla_impresion["valor_p"] = tabla_impresion["valor_p"].map(
        lambda valor: "<0.001" if valor < 0.001 else f"{valor:.3f}"
    )
    print("=== Regresión de Poisson: reseñas de los últimos 12 meses ===")
    print("Anuncios:", len(datos))
    print("Anfitriones únicos:", datos["host_id"].nunique())
    print("Media del conteo:", round(datos[RESPUESTA].mean(), 3))
    print("Varianza del conteo:", round(datos[RESPUESTA].var(), 3))
    print("Dispersión Pearson / gl:", round(dispersion_pearson, 3))
    print("Devianza / gl:", round(dispersion_devianza, 3))
    print("Ceros observados:", ceros_observados)
    print("Ceros esperados bajo Poisson:", round(ceros_esperados, 1))
    print("Pseudo-R² de McFadden:", round(pseudo_r2, 4))
    print("\nCoeficientes, errores agrupados, intervalos e IRR:")
    print(
        tabla_impresion[[
            "termino", "coeficiente_log", "error_estandar_agrupado", "valor_p",
            "IC95_inferior_log", "IC95_superior_log", "IRR",
            "IC95_inferior_IRR", "IC95_superior_IRR",
        ]].round(4).to_string(index=False)
    )
    print("\nVIF:")
    print(tabla_vif.round(3).to_string(index=False))
    print("\nTablas guardadas en:", salida)
    print(
        "\nLos errores agrupados consideran anuncios del mismo anfitrión, "
        "pero una dispersión elevada requerirá comparar otro modelo de conteo."
    )


if __name__ == "__main__":
    main()
