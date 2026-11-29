"""Etapa 4: diagnóstico inicial de supuestos del modelo logarítmico.

Genera gráficos de residuos, pruebas de heterocedasticidad, VIF, diagnóstico de
influencia y un resumen de anuncios repetidos por anfitrión. Ningún resultado
elimina automáticamente observaciones ni demuestra causalidad.
"""

from pathlib import Path
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import kurtosis, skew
from statsmodels.graphics.gofplots import qqplot
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import OLSInfluence, variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera


def main() -> None:
    proyecto = Path(__file__).resolve().parent.parent
    archivo_datos = proyecto / "data" / "processed" / "datos_airbnb_modelo_inicial.csv"
    if not archivo_datos.is_file():
        raise FileNotFoundError(
            "No se encontró la base preparada. Ejecuta primero "
            "02_preparacion_datos.py."
        )

    datos = pd.read_csv(archivo_datos, low_memory=False)
    datos["room_type"] = datos["room_type"].astype("category")
    formula = (
        "log_price ~ accommodates_num + "
        'C(room_type, Treatment(reference="Entire home/apt"))'
    )
    modelo = smf.ols(formula=formula, data=datos).fit()
    residuo = modelo.resid
    ajustado = modelo.fittedvalues

    print("=== Resumen del modelo de diagnóstico ===")
    print("Anuncios:", int(modelo.nobs))
    print("R² ajustado:", round(modelo.rsquared_adj, 4))

    # 1. Normalidad: describe forma y compara cuantiles; no es un supuesto de X.
    jb, p_jb, asimetria_jb, curtosis_jb = jarque_bera(residuo)
    print("\n=== Normalidad aproximada de residuos ===")
    print(f"Asimetría: {skew(residuo):.3f}")
    print(f"Curtosis en exceso: {kurtosis(residuo):.3f}")
    print(f"Jarque-Bera: {jb:.3f}; p-valor: {p_jb:.6g}")
    print("Interpretar junto con el gráfico Q-Q y el tamaño muestral.")

    # 2. Homocedasticidad: BP evalúa si la varianza residual cambia con predictores.
    bp_lm, bp_p, bp_f, bp_fp = het_breuschpagan(residuo, modelo.model.exog)
    print("\n=== Heterocedasticidad: Breusch-Pagan/Koenker ===")
    print(f"LM: {bp_lm:.3f}; p-valor LM: {bp_p:.6g}")
    print(f"F: {bp_f:.3f}; p-valor F: {bp_fp:.6g}")

    # 3. Multicolinealidad: VIF para cada columna explicativa del diseño.
    matriz_x = modelo.model.exog
    nombres_x = modelo.model.exog_names
    vif_resultados = []
    for indice, nombre in enumerate(nombres_x):
        if nombre.lower() in {"intercept", "const"}:
            continue
        vif_resultados.append({
            "variable": nombre,
            "VIF": variance_inflation_factor(matriz_x, indice),
        })
    vif_tabla = pd.DataFrame(vif_resultados)
    print("\n=== Factor de inflación de la varianza (VIF) ===")
    print(vif_tabla.round(3).to_string(index=False))

    # 4. Influencia: identifica puntos para revisión, sin eliminarlos.
    influencia = OLSInfluence(modelo)
    cook = influencia.cooks_distance[0]
    umbral_cook = 4 / len(datos)
    print("\n=== Observaciones influyentes (distancia de Cook) ===")
    print(f"Máxima distancia de Cook: {np.max(cook):.5f}")
    print(f"Umbral orientativo 4/n: {umbral_cook:.5f}")
    print(f"Casos por encima del umbral orientativo: {int((cook > umbral_cook).sum())}")
    print("El umbral orienta una revisión; no es una regla automática de exclusión.")

    # 5. Independencia: la repetición de anfitrión alerta sobre posible agrupación.
    if "host_id" in datos.columns:
        anfitriones = datos["host_id"].dropna()
        conteo_host = anfitriones.value_counts()
        hosts_repetidos = conteo_host[conteo_host > 1]
        anuncios_en_hosts_repetidos = int(hosts_repetidos.sum())
        print("\n=== Repetición de anuncios por anfitrión ===")
        print("Anfitriones con ID disponible:", anfitriones.nunique())
        print("Anfitriones con más de un anuncio:", len(hosts_repetidos))
        print("Anuncios pertenecientes a esos anfitriones:", anuncios_en_hosts_repetidos)
        print("Porcentaje de anuncios en grupos repetidos:",
              round(100 * anuncios_en_hosts_repetidos / len(datos), 2), "%")
        print("Esto alerta sobre posible dependencia; no es una prueba formal.")
    else:
        print("\nNo se encontró host_id; la dependencia dentro de anfitrión no se puede revisar.")

    # Guarda cuatro gráficos para inspección visual de los residuos y la influencia.
    carpeta_figuras = proyecto / "figuras"
    carpeta_figuras.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)
    indices = rng.choice(len(datos), size=min(5000, len(datos)), replace=False)

    fig, ejes = plt.subplots(2, 2, figsize=(12, 9))

    # Residuos frente a valores ajustados: busca patrón y variación cambiante.
    ejes[0, 0].scatter(ajustado.iloc[indices], residuo.iloc[indices],
                       alpha=0.22, s=10, color="#256D9B")
    ejes[0, 0].axhline(0, color="#B64B3C", linestyle="--", linewidth=1)
    ejes[0, 0].set(title="Residuos vs. valores ajustados",
                   xlabel="Logaritmo del precio ajustado", ylabel="Residuo")

    # Q-Q: compara cuantiles residuales con cuantiles de una normal teórica.
    qqplot(residuo, line="45", ax=ejes[0, 1], markerfacecolor="#256D9B",
           markeredgecolor="#256D9B", alpha=0.3)
    ejes[0, 1].set_title("Gráfico Q-Q de los residuos")

    # Escala-ubicación: ayuda a detectar cambios sistemáticos en la dispersión.
    residuo_estandarizado = influencia.resid_studentized_internal
    escala = np.sqrt(np.abs(residuo_estandarizado))
    ejes[1, 0].scatter(ajustado.iloc[indices], escala[indices],
                       alpha=0.22, s=10, color="#C98525")
    ejes[1, 0].set(title="Escala-ubicación",
                   xlabel="Logaritmo del precio ajustado",
                   ylabel="Raíz de |residuo estandarizado|")

    # Distancia de Cook por observación: se señalan casos para revisar.
    ejes[1, 1].scatter(np.arange(len(cook)), cook, s=8, alpha=0.35,
                       color="#6B5B95")
    ejes[1, 1].axhline(umbral_cook, color="#B64B3C", linestyle="--", linewidth=1)
    ejes[1, 1].set(title="Distancia de Cook",
                   xlabel="Número de observación", ylabel="Distancia de Cook")

    fig.suptitle("Diagnóstico inicial de la regresión del logaritmo del precio", fontsize=14)
    fig.tight_layout()
    ruta_grafico = carpeta_figuras / "diagnosticos_modelo_log.png"
    fig.savefig(ruta_grafico, dpi=220, bbox_inches="tight")
    plt.close(fig)

    # Guarda la tabla VIF para incorporarla al informe si hace falta.
    carpeta_datos = proyecto / "data" / "processed"
    carpeta_datos.mkdir(parents=True, exist_ok=True)
    ruta_vif = carpeta_datos / "vif_modelo_log.csv"
    vif_tabla.to_csv(ruta_vif, index=False)

    print("\nGráfico guardado en:", ruta_grafico)
    print("Tabla VIF guardada en:", ruta_vif)


if __name__ == "__main__":
    main()
