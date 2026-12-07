"""Compara el modelo lineal de precio con y sin controles por localidad.

Ambas especificaciones usan la misma muestra de anuncios y errores estándar
agrupados por anfitrión. La localidad se incluye como control categórico. Los
precios extremos se conservan: este análisis evalúa sensibilidad, no depura
observaciones de forma automática.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


# Los dos modelos comparten los predictores originales; el segundo añade
# indicadores para cada localidad (con la más frecuente como categoría base).
FORMULA_BASE = (
    "log_price ~ accommodates_num + "
    "C(room_type, Treatment(reference='Entire home/apt'))"
)


def ajustar_modelo(formula: str, datos: pd.DataFrame):
    """Estima OLS y agrupa la matriz de covarianza por identificador de host."""
    modelo = smf.ols(formula=formula, data=datos).fit(
        cov_type="cluster",
        cov_kwds={"groups": datos["host_id"], "use_correction": True},
    )
    return modelo


def tabla_coeficientes(nombre: str, resultado) -> pd.DataFrame:
    """Devuelve coeficientes, IC agrupados y cambios porcentuales exactos."""
    intervalo = np.asarray(resultado.conf_int(alpha=0.05))
    tabla = pd.DataFrame(
        {
            "modelo": nombre,
            "termino": resultado.model.exog_names,
            "coeficiente_log": np.asarray(resultado.params),
            "error_estandar_agrupado": np.asarray(resultado.bse),
            "valor_p": np.asarray(resultado.pvalues),
            "IC95_inferior_log": intervalo[:, 0],
            "IC95_superior_log": intervalo[:, 1],
        }
    )
    # Para el modelo semilogarítmico, exp(beta)-1 traduce los coeficientes
    # a cambios porcentuales; la misma transformación se aplica a los IC.
    tabla["cambio_porcentual"] = 100 * np.expm1(tabla["coeficiente_log"])
    tabla["IC95_inferior_porcentaje"] = 100 * np.expm1(
        tabla["IC95_inferior_log"]
    )
    tabla["IC95_superior_porcentaje"] = 100 * np.expm1(
        tabla["IC95_superior_log"]
    )
    return tabla


def graficar_efectos(tabla: pd.DataFrame, ruta: Path) -> None:
    """Grafica los cambios porcentuales de capacidad y tipo en ambos modelos."""
    etiquetas = {
        "accommodates_num": "Capacidad (por huésped adicional)",
        "C(room_type, Treatment(reference='Entire home/apt'))[T.Private room]":
            "Habitación privada (vs. alojamiento completo)",
    }
    seleccion = tabla[tabla["termino"].isin(etiquetas)].copy()
    nombres_modelo = ["Modelo base", "Modelo + localidad"]
    colores = {"Modelo base": "#315b8a", "Modelo + localidad": "#d17c2f"}
    posiciones = {
        "accommodates_num": 1,
        "C(room_type, Treatment(reference='Entire home/apt'))[T.Private room]": 0,
    }

    figura, eje = plt.subplots(figsize=(10, 4.0))
    offsets = {"Modelo base": -0.11, "Modelo + localidad": 0.11}
    for nombre_modelo in nombres_modelo:
        filas = seleccion[seleccion["modelo"] == nombre_modelo]
        for _, fila in filas.iterrows():
            y = posiciones[fila["termino"]] + offsets[nombre_modelo]
            eje.errorbar(
                fila["cambio_porcentual"],
                y,
                xerr=[
                    [fila["cambio_porcentual"] - fila["IC95_inferior_porcentaje"]],
                    [fila["IC95_superior_porcentaje"] - fila["cambio_porcentual"]],
                ],
                fmt="o",
                color=colores[nombre_modelo],
                capsize=4,
                label=nombre_modelo if fila["termino"] == "accommodates_num" else None,
            )

    eje.axvline(0, color="#555555", linewidth=1, linestyle="--")
    eje.set_yticks([0, 1], [
        "Habitación privada\n(vs. alojamiento completo)",
        "Capacidad\n(por huésped adicional)",
    ])
    eje.set_xlabel("Cambio porcentual estimado en el precio (IC del 95 %)")
    eje.set_title("Sensibilidad de los efectos al controlar por localidad")
    eje.grid(axis="x", alpha=0.22)
    eje.legend(frameon=False)
    figura.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, dpi=180, bbox_inches="tight")
    plt.close(figura)


def main() -> None:
    """Ajusta ambas especificaciones en una muestra común y guarda resultados."""
    raiz = Path(__file__).resolve().parents[1]
    entrada = raiz / "data" / "processed" / "datos_airbnb_modelo_inicial.csv"
    salida = raiz / "data" / "processed"
    if not entrada.is_file():
        raise FileNotFoundError(
            "Ejecute primero scripts/02_preparacion_datos.py para crear "
            "data/processed/datos_airbnb_modelo_inicial.csv."
        )

    datos = pd.read_csv(entrada, low_memory=False)
    requeridas = [
        "log_price", "accommodates_num", "room_type", "host_id",
        "neighbourhood_cleansed",
    ]
    ausentes = [columna for columna in requeridas if columna not in datos.columns]
    if ausentes:
        raise KeyError(f"Faltan columnas necesarias: {ausentes}")

    # Mantiene solo observaciones completas para que el cambio entre modelos
    # se deba a la localidad y no a diferencias en el número de anuncios.
    muestra = datos.dropna(subset=requeridas).copy()
    muestra["room_type"] = muestra["room_type"].astype("category")
    muestra["neighbourhood_cleansed"] = (
        muestra["neighbourhood_cleansed"].astype("string").str.strip()
    )
    muestra = muestra[muestra["neighbourhood_cleansed"].ne("")].copy()
    muestra["neighbourhood_cleansed"] = muestra[
        "neighbourhood_cleansed"
    ].astype("category")

    # Usa la localidad con más anuncios como referencia del modelo ampliado.
    localidad_referencia = str(muestra["neighbourhood_cleansed"].value_counts().idxmax())
    formula_ubicacion = (
        FORMULA_BASE
        + "+ C(neighbourhood_cleansed, "
        + f"Treatment(reference={localidad_referencia!r}))"
    )

    base = ajustar_modelo(FORMULA_BASE, muestra)
    ampliado = ajustar_modelo(formula_ubicacion, muestra)

    # Resume ajuste y cambios por predictor. AIC se calcula en muestra común.
    metricas = pd.DataFrame(
        [
            {
                "modelo": "Modelo base",
                "anuncios": int(base.nobs),
                "anfitriones": int(muestra["host_id"].nunique()),
                "localidades": 1,
                "R2": base.rsquared,
                "R2_ajustado": base.rsquared_adj,
                "AIC": base.aic,
                "BIC": base.bic,
            },
            {
                "modelo": "Modelo + localidad",
                "anuncios": int(ampliado.nobs),
                "anfitriones": int(muestra["host_id"].nunique()),
                "localidades": int(muestra["neighbourhood_cleansed"].nunique()),
                "R2": ampliado.rsquared,
                "R2_ajustado": ampliado.rsquared_adj,
                "AIC": ampliado.aic,
                "BIC": ampliado.bic,
            },
        ]
    )
    coeficientes = pd.concat(
        [tabla_coeficientes("Modelo base", base),
         tabla_coeficientes("Modelo + localidad", ampliado)],
        ignore_index=True,
    )

    salida.mkdir(parents=True, exist_ok=True)
    metricas.to_csv(salida / "comparacion_precio_ubicacion.csv", index=False)
    coeficientes.to_csv(
        salida / "coeficientes_precio_ubicacion.csv", index=False
    )
    figura = raiz / "figuras" / "comparacion_precio_ubicacion.png"
    graficar_efectos(coeficientes, figura)

    print("=== Precio: modelo base frente a control por localidad ===")
    print("Muestra común:", len(muestra))
    print("Anuncios excluidos por localidad faltante:", len(datos) - len(muestra))
    print("Localidad de referencia:", localidad_referencia)
    print("Localidades incluidas:", muestra["neighbourhood_cleansed"].nunique())
    print("\nMétricas de ajuste:")
    print(metricas.round(4).to_string(index=False))
    principales = coeficientes[
        coeficientes["termino"].isin(
            [
                "accommodates_num",
                "C(room_type, Treatment(reference='Entire home/apt'))[T.Private room]",
            ]
        )
    ]
    print("\nEfectos principales e IC agrupados:")
    print(
        principales[[
            "modelo", "termino", "cambio_porcentual",
            "IC95_inferior_porcentaje", "IC95_superior_porcentaje", "valor_p",
        ]].round(4).to_string(index=False)
    )
    print("\nTablas guardadas en:", salida)
    print("Figura guardada en:", figura)
    print(
        "\nLa comparación evalúa sensibilidad a localidad; no transforma "
        "asociaciones en efectos causales ni reemplaza el modelo principal."
    )


if __name__ == "__main__":
    main()
