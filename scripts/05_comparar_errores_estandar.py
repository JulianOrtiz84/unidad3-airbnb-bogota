"""Etapa 5: comparar errores estándar clásicos, HC3 y agrupados por anfitrión.

La agrupación por host_id permite ajustar la inferencia cuando varios anuncios
del mismo anfitrión podrían compartir características no observadas. Este ajuste
no modifica coeficientes ni corrige por sí mismo la especificación del modelo.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def main() -> None:
    proyecto = Path(__file__).resolve().parent.parent
    archivo_datos = proyecto / "data" / "processed" / "datos_airbnb_modelo_inicial.csv"
    if not archivo_datos.is_file():
        raise FileNotFoundError(
            "No se encontró la base preparada. Ejecuta primero "
            "02_preparacion_datos.py."
        )

    # Lee host_id como texto para conservar los identificadores sin redondearlos.
    datos = pd.read_csv(archivo_datos, dtype={"host_id": "string"}, low_memory=False)
    datos["room_type"] = datos["room_type"].astype("category")
    formula = (
        "log_price ~ accommodates_num + "
        'C(room_type, Treatment(reference="Entire home/apt"))'
    )

    # Ajusta una sola vez el modelo OLS; las variantes siguientes cambian solo
    # la estimación de la incertidumbre de los coeficientes.
    modelo = smf.ols(formula=formula, data=datos).fit()
    hc3 = modelo.get_robustcov_results(cov_type="HC3")

    if datos["host_id"].isna().any():
        raise ValueError(
            "Hay host_id faltantes. No se comparará el modelo agrupado hasta "
            "decidir cómo tratar esas filas."
        )
    agrupado_host = modelo.get_robustcov_results(
        cov_type="cluster",
        groups=datos["host_id"].astype(str),
        use_correction=True,
    )

    nombres = modelo.model.exog_names
    resultados = {
        "Clásico": modelo,
        "HC3": hc3,
        "Agrupado por anfitrión": agrupado_host,
    }

    # Combina las estimaciones para comparar únicamente errores e intervalos.
    filas = []
    for metodo, resultado in resultados.items():
        parametros = np.asarray(resultado.params)
        errores = np.asarray(resultado.bse)
        valores_p = np.asarray(resultado.pvalues)
        intervalos = np.asarray(resultado.conf_int(alpha=0.05))
        for i, nombre in enumerate(nombres):
            filas.append({
                "metodo_error_estandar": metodo,
                "termino": nombre,
                "coeficiente_log": parametros[i],
                "error_estandar": errores[i],
                "estadistico": np.asarray(resultado.tvalues)[i],
                "valor_p": valores_p[i],
                "IC95_inferior": intervalos[i, 0],
                "IC95_superior": intervalos[i, 1],
            })

    tabla = pd.DataFrame(filas)
    print("=== Comparación de errores estándar ===")
    print("Anuncios:", int(modelo.nobs))
    print("Anfitriones únicos:", datos["host_id"].nunique())
    print("R² ajustado (idéntico para los tres métodos):", round(modelo.rsquared_adj, 4))
    print("\nCoeficientes, errores estándar e intervalos del 95 %:")
    print(tabla.round(5).to_string(index=False))

    # Convierte los coeficientes explicativos del modelo logarítmico a porcentajes.
    explicativos = tabla["termino"] != "Intercept"
    tabla["cambio_porcentual"] = np.nan
    tabla["IC95_inferior_porcentaje"] = np.nan
    tabla["IC95_superior_porcentaje"] = np.nan
    tabla.loc[explicativos, "cambio_porcentual"] = (
        100 * np.expm1(tabla.loc[explicativos, "coeficiente_log"])
    )
    tabla.loc[explicativos, "IC95_inferior_porcentaje"] = (
        100 * np.expm1(tabla.loc[explicativos, "IC95_inferior"])
    )
    tabla.loc[explicativos, "IC95_superior_porcentaje"] = (
        100 * np.expm1(tabla.loc[explicativos, "IC95_superior"])
    )

    carpeta_salida = proyecto / "data" / "processed"
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    ruta_salida = carpeta_salida / "comparacion_errores_estandar.csv"
    tabla.to_csv(ruta_salida, index=False)
    print("\nComparación guardada en:", ruta_salida)
    print(
        "\nNota: los errores agrupados ajustan la incertidumbre ante posibles "
        "correlaciones entre anuncios del mismo anfitrión; no prueban ni "
        "eliminan toda dependencia."
    )


if __name__ == "__main__":
    main()
