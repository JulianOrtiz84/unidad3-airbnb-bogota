"""Etapa 3: estimar y comparar los modelos lineales en Python.

Usa los 18.648 anuncios filtrados por variables válidas y tipo de alojamiento.
Mantiene los precios extremos en esta estimación inicial; no atribuye causalidad.
Compara el precio en escala original con el logaritmo natural del precio.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def main() -> None:
    # Localiza el archivo preparado dentro del proyecto.
    proyecto = Path(__file__).resolve().parent.parent
    archivo_datos = proyecto / "data" / "processed" / "datos_airbnb_modelo_inicial.csv"
    if not archivo_datos.is_file():
        raise FileNotFoundError(
            "No se encontró la base preparada. Ejecuta primero "
            "02_preparacion_datos.py y revisa la carpeta data/processed."
        )

    datos = pd.read_csv(archivo_datos, low_memory=False)
    datos["room_type"] = datos["room_type"].astype("category")

    # Usa alojamiento completo como referencia para interpretar habitación privada.
    predictores = (
        "accommodates_num + "
        'C(room_type, Treatment(reference="Entire home/apt"))'
    )

    # Modelo de comparación: precio anunciado en su escala original.
    modelo_precio = smf.ols(
        formula=f"price_num ~ {predictores}", data=datos
    ).fit()

    # Modelo principal inicial: logaritmo del precio como respuesta.
    # La transformación conserva un modelo lineal en sus coeficientes.
    modelo_log = smf.ols(
        formula=f"log_price ~ {predictores}", data=datos
    ).fit()

    # HC3 ajusta los errores estándar para la inferencia si hay heterocedasticidad.
    # No cambia los coeficientes estimados ni repara por sí mismo el modelo.
    modelo_log_hc3 = modelo_log.get_robustcov_results(cov_type="HC3")

    print("\n=== Modelo con precio en escala original ===")
    print(modelo_precio.summary())

    print("\n=== Modelo con logaritmo del precio: errores estándar clásicos ===")
    print(modelo_log.summary())

    print("\n=== Modelo con logaritmo del precio: errores estándar HC3 ===")
    print(modelo_log_hc3.summary())

    # Reúne los coeficientes del modelo logarítmico con errores HC3 e IC del 95 %.
    nombres = modelo_log.model.exog_names
    tabla = pd.DataFrame({
        "termino": nombres,
        "coeficiente_log": np.asarray(modelo_log_hc3.params),
        "error_estandar_HC3": np.asarray(modelo_log_hc3.bse),
        "estadistico_t": np.asarray(modelo_log_hc3.tvalues),
        "valor_p": np.asarray(modelo_log_hc3.pvalues),
    })
    intervalo = np.asarray(modelo_log_hc3.conf_int(alpha=0.05))
    tabla["IC95_inferior_log"] = intervalo[:, 0]
    tabla["IC95_superior_log"] = intervalo[:, 1]

    # Convierte coeficientes e intervalos del modelo logarítmico a porcentajes.
    # Para una variable continua, el cambio por unidad es exp(beta)-1.
    no_intercepto = tabla["termino"] != "Intercept"
    tabla.loc[no_intercepto, "cambio_porcentual"] = (
        100 * np.expm1(tabla.loc[no_intercepto, "coeficiente_log"])
    )
    tabla.loc[no_intercepto, "IC95_inferior_porcentaje"] = (
        100 * np.expm1(tabla.loc[no_intercepto, "IC95_inferior_log"])
    )
    tabla.loc[no_intercepto, "IC95_superior_porcentaje"] = (
        100 * np.expm1(tabla.loc[no_intercepto, "IC95_superior_log"])
    )

    print("\n=== Coeficientes HC3 del modelo logarítmico ===")
    print(tabla.round(5).to_string(index=False))
    print("\nNúmero de anuncios:", int(modelo_log.nobs))
    print("R²:", round(modelo_log.rsquared, 4))
    print("R² ajustado:", round(modelo_log.rsquared_adj, 4))

    # Guarda la tabla para usarla después en la revisión y el informe.
    carpeta_salida = proyecto / "data" / "processed"
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    ruta_tabla = carpeta_salida / "coeficientes_modelo_log_HC3.csv"
    tabla.to_csv(ruta_tabla, index=False)
    print("\nTabla guardada en:", ruta_tabla)
    print(
        "\nNota: los resultados son asociaciones observadas y no deben "
        "interpretarse como efectos causales."
    )


if __name__ == "__main__":
    main()
