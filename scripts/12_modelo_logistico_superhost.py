"""Estima y resume una regresión logística a nivel de anfitrión.

La respuesta es superhost (1=sí, 0=no). Cada anfitrión aparece una sola vez,
con predictores que resumen las características de su portafolio de anuncios.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tools.tools import add_constant


# Define las variables del modelo y sus nombres en la base preparada.
RESPUESTA = "superhost"
PREDICTORES = [
    "log_cantidad_anuncios",
    "capacidad_mediana",
    "log_precio_mediano",
    "proporcion_alojamiento_completo",
]


def calcular_auc(y_real: np.ndarray, probabilidad: np.ndarray) -> float:
    """Calcula el área ROC usando rangos, sin requerir scikit-learn."""
    # Ordena las probabilidades y asigna rangos promedio cuando hay empates.
    rangos = pd.Series(probabilidad).rank(method="average").to_numpy()

    # Cuenta cuántos valores positivos y negativos hay para construir el AUC.
    positivos = y_real == 1
    negativos = y_real == 0
    n_positivos = int(positivos.sum())
    n_negativos = int(negativos.sum())

    # El AUC no se puede calcular si falta alguna de las dos clases.
    if n_positivos == 0 or n_negativos == 0:
        return float("nan")

    # Usa la equivalencia entre AUC y la probabilidad de ordenar bien dos clases.
    suma_rangos_positivos = rangos[positivos].sum()
    return float(
        (suma_rangos_positivos - n_positivos * (n_positivos + 1) / 2)
        / (n_positivos * n_negativos)
    )


def main() -> None:
    """Carga la base por anfitrión, estima el modelo y guarda resultados."""
    # Resuelve las rutas a partir de la ubicación del script para que funcione
    # desde la carpeta raíz del proyecto o desde otro directorio.
    raiz = Path(__file__).resolve().parents[1]
    entrada = raiz / "data" / "processed" / "datos_logistico_superhost_anfitrion.csv"
    salida = raiz / "data" / "processed"

    # Verifica que se haya ejecutado primero el script de preparación de Unidad 4.
    if not entrada.is_file():
        raise FileNotFoundError(
            "No existe la base preparada. Ejecute primero "
            "scripts/11_preparacion_datos_unidad4.py."
        )

    # Lee la base analítica y crea el logaritmo de la cantidad de anuncios.
    datos = pd.read_csv(entrada)
    datos["log_cantidad_anuncios"] = np.log1p(datos["cantidad_anuncios"])

    # Comprueba que estén las variables requeridas y que ambas clases estén presentes.
    requeridas = [RESPUESTA, *PREDICTORES]
    ausentes = [columna for columna in requeridas if columna not in datos.columns]
    if ausentes:
        raise KeyError(f"Faltan variables requeridas: {ausentes}")
    if datos[RESPUESTA].nunique() != 2:
        raise ValueError("La respuesta debe contener las dos categorías: 0 y 1.")

    # La fórmula estima log-odds de superhost según las características del portafolio.
    formula = (
        "superhost ~ log_cantidad_anuncios + capacidad_mediana "
        "+ log_precio_mediano + proporcion_alojamiento_completo"
    )
    modelo = smf.logit(formula=formula, data=datos).fit(disp=False)

    # Convierte coeficientes e intervalos de log-odds a razones de momios (odds ratios).
    tabla = pd.DataFrame(
        {
            "termino": modelo.params.index,
            "coeficiente_log_odds": modelo.params.values,
            "error_estandar": modelo.bse.values,
            "estadistico_z": modelo.tvalues.values,
            "valor_p": modelo.pvalues.values,
            "IC95_inferior_log_odds": modelo.conf_int()[0].values,
            "IC95_superior_log_odds": modelo.conf_int()[1].values,
        }
    )
    tabla["odds_ratio"] = np.exp(tabla["coeficiente_log_odds"])
    tabla["IC95_inferior_OR"] = np.exp(tabla["IC95_inferior_log_odds"])
    tabla["IC95_superior_OR"] = np.exp(tabla["IC95_superior_log_odds"])

    # Calcula indicadores de ajuste para describir el modelo sin llamarlos R² lineal.
    probabilidades = modelo.predict(datos)
    predicho = (probabilidades >= 0.5).astype(int)
    real = datos[RESPUESTA].astype(int).to_numpy()
    verdaderos_positivos = int(((real == 1) & (predicho == 1)).sum())
    verdaderos_negativos = int(((real == 0) & (predicho == 0)).sum())
    falsos_positivos = int(((real == 0) & (predicho == 1)).sum())
    falsos_negativos = int(((real == 1) & (predicho == 0)).sum())

    # Calcula sensibilidad y especificidad; estos valores usan umbral 0,5 y
    # deben interpretarse junto con el AUC y la prevalencia de la respuesta.
    sensibilidad = verdaderos_positivos / (verdaderos_positivos + falsos_negativos)
    especificidad = verdaderos_negativos / (verdaderos_negativos + falsos_positivos)
    auc = calcular_auc(real, probabilidades.to_numpy())
    brier = float(np.mean((real - probabilidades.to_numpy()) ** 2))

    # Calcula VIF para revisar si los predictores presentan redundancia lineal.
    matriz_x = add_constant(datos[PREDICTORES].astype(float), has_constant="add")
    tabla_vif = pd.DataFrame(
        {
            "variable": matriz_x.columns,
            "VIF": [
                variance_inflation_factor(matriz_x.to_numpy(), indice)
                for indice in range(matriz_x.shape[1])
            ],
        }
    )
    tabla_vif = tabla_vif[tabla_vif["variable"] != "const"].reset_index(drop=True)

    # Reúne métricas de ajuste, clasificación y diagnóstico en una tabla compacta.
    metricas = pd.DataFrame(
        [
            ("Anfitriones", len(datos)),
            ("Proporción superhost", real.mean()),
            ("Log-verosimilitud", modelo.llf),
            ("AIC", modelo.aic),
            ("BIC", modelo.bic),
            ("Pseudo-R² de McFadden", modelo.prsquared),
            ("AUC", auc),
            ("Brier", brier),
            ("Sensibilidad (umbral 0,5)", sensibilidad),
            ("Especificidad (umbral 0,5)", especificidad),
            ("Verdaderos positivos", verdaderos_positivos),
            ("Falsos positivos", falsos_positivos),
            ("Verdaderos negativos", verdaderos_negativos),
            ("Falsos negativos", falsos_negativos),
        ],
        columns=["indicador", "valor"],
    )

    # Guarda resultados derivados; estos CSV permanecen fuera del repositorio.
    salida.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(salida / "resultados_logistico_superhost.csv", index=False)
    tabla_vif.to_csv(salida / "vif_logistico_superhost.csv", index=False)
    metricas.to_csv(salida / "metricas_logistico_superhost.csv", index=False)

    # Imprime resúmenes legibles para facilitar la revisión del análisis.
    print("=== Regresión logística: superhost por anfitrión ===")
    print("Anfitriones:", len(datos))
    print("Proporción superhost:", round(real.mean(), 4))
    print("Pseudo-R² de McFadden:", round(modelo.prsquared, 4))
    print("AUC:", round(auc, 4))
    print("Brier:", round(brier, 4))
    print("\nCoeficientes, intervalos y odds ratios:")
    tabla_impresion = tabla[[
            "termino", "coeficiente_log_odds", "error_estandar", "valor_p",
            "IC95_inferior_log_odds", "IC95_superior_log_odds", "odds_ratio",
            "IC95_inferior_OR", "IC95_superior_OR",
        ]].copy()
    # Evita presentar valores p muy pequeños como si fueran exactamente cero.
    tabla_impresion["valor_p"] = tabla_impresion["valor_p"].map(
        lambda valor: "<0.001" if valor < 0.001 else f"{valor:.3f}"
    )
    print(tabla_impresion.round(4).to_string(index=False))
    print("\nFactor de inflación de la varianza:")
    print(tabla_vif.round(3).to_string(index=False))
    print("\nMatriz de clasificación con umbral 0,5:")
    print(
        f"VP={verdaderos_positivos}, FP={falsos_positivos}, "
        f"VN={verdaderos_negativos}, FN={falsos_negativos}"
    )
    print(
        f"Sensibilidad={sensibilidad:.3f}; especificidad={especificidad:.3f}. "
        "El umbral 0,5 es ilustrativo y no se debe tomar como corte definitivo."
    )
    print("\nResultados guardados en:", salida)
    print("\nLos coeficientes describen asociaciones, no efectos causales.")


if __name__ == "__main__":
    main()
