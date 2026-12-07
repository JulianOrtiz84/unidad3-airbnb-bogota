"""Crea un gráfico de coeficientes para compartir en el foro.

Usa las estimaciones con errores agrupados por anfitrión y transforma los
coeficientes logarítmicos a cambios porcentuales con sus IC del 95 %.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def main() -> None:
    # Localiza el proyecto y comprueba que ya existe la tabla del modelo agrupado.
    proyecto = Path(__file__).resolve().parent.parent
    archivo = proyecto / "data" / "processed" / "comparacion_errores_estandar.csv"
    if not archivo.is_file():
        raise FileNotFoundError(
            "No se encontró la comparación de errores estándar. "
            "Ejecuta antes 05_comparar_errores_estandar.py."
        )

    # Carga resultados y conserva los dos predictores, sin mostrar el intercepto.
    datos = pd.read_csv(archivo)
    datos = datos[
        (datos["metodo_error_estandar"] == "Agrupado por anfitrión")
        & (datos["termino"] != "Intercept")
    ].copy()

    if len(datos) != 2:
        raise ValueError("Se esperaban dos coeficientes explicativos en la tabla.")

    def etiqueta(termino: str) -> str:
        if "Private room" in termino:
            return "Habitación privada\nvs. alojamiento completo"
        return "Por huésped adicional\nde capacidad"

    # Traduce los nombres técnicos a rótulos comprensibles para la figura.
    datos["etiqueta"] = datos["termino"].map(etiqueta)
    orden = ["Por huésped adicional\nde capacidad",
             "Habitación privada\nvs. alojamiento completo"]
    datos["orden"] = datos["etiqueta"].map({nombre: i for i, nombre in enumerate(orden)})
    datos = datos.sort_values("orden", ascending=False).reset_index(drop=True)

    azul = "#246A8D"
    naranja = "#D66A3A"
    gris = "#64748B"
    y = [1, 0]

    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    # Dibuja cada estimación y su intervalo de confianza del 95 %.
    for i, fila in datos.iterrows():
        punto = fila["cambio_porcentual"]
        inferior = fila["IC95_inferior_porcentaje"]
        superior = fila["IC95_superior_porcentaje"]
        color = azul if i == 0 else naranja
        ax.errorbar(
            punto, y[i],
            xerr=[[punto - inferior], [superior - punto]],
            fmt="o", markersize=8, capsize=5, elinewidth=2,
            color=color, ecolor=color, zorder=3,
        )
        ax.annotate(
            f"{punto:+.1f}%",
            (punto, y[i]),
            xytext=(8 if punto >= 0 else -8, 12),
            textcoords="offset points",
            ha="left" if punto >= 0 else "right",
            fontsize=11, fontweight="bold", color=color,
        )

    ax.axvline(0, color=gris, linestyle="--", linewidth=1.2)
    ax.set_yticks(y)
    ax.set_yticklabels(datos["etiqueta"], fontsize=11)
    ax.set_xlim(-55, 22)
    ax.set_ylim(-0.6, 1.6)
    ax.set_xticks([-50, -40, -30, -20, -10, 0, 10, 20])
    ax.set_xlabel("Cambio porcentual estimado en el precio anunciado", fontsize=11)
    fig.suptitle(
        "Capacidad y tipo de alojamiento se asocian con el precio",
        x=0.12, y=0.97, ha="left", fontsize=15,
        fontweight="bold", color="#17324D",
    )
    fig.text(
        0.12, 0.90,
        "Modelo con logaritmo del precio · errores agrupados por anfitrión · n = 18.648",
        fontsize=10, color=gris,
    )
    ax.grid(axis="x", color="#E5EAF0", linewidth=0.8)
    ax.grid(axis="y", visible=False)
    for borde in ["top", "right", "left"]:
        ax.spines[borde].set_visible(False)
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(axis="y", length=0, pad=10)
    ax.tick_params(axis="x", colors=gris)

    fig.text(
        0.12, 0.045,
        "Puntos: estimaciones; barras: IC del 95 %. La línea vertical marca 0 %. "
        "Asociaciones observadas, no efectos causales.",
        fontsize=9, color=gris,
    )
    fig.subplots_adjust(left=0.29, right=0.96, top=0.82, bottom=0.20)

    # Guarda la figura de forma reproducible dentro de la carpeta del proyecto.
    carpeta = proyecto / "figuras"
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / "coeficientes_agrupados_anfitrion.png"
    fig.savefig(destino, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Gráfico guardado en:", destino)


if __name__ == "__main__":
    main()
