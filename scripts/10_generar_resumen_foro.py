"""Genera un resumen HTML breve, organizado según el punto 3 de la actividad."""

from base64 import b64encode
from pathlib import Path


def imagen_data_uri(ruta: Path) -> str:
    """Devuelve una imagen PNG incrustada para que el HTML sea autónomo."""
    contenido = b64encode(ruta.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{contenido}"


def main() -> None:
    proyecto = Path(__file__).resolve().parent.parent
    resultados = proyecto / "figuras" / "coeficientes_agrupados_anfitrion.png"
    diagnosticos = proyecto / "figuras" / "diagnosticos_modelo_log.png"
    for imagen in (resultados, diagnosticos):
        if not imagen.is_file():
            raise FileNotFoundError(f"No se encontró la imagen: {imagen}")

    destino = proyecto / "informes" / "U3_Resumen_Foro_Punto_por_Punto.html"
    plantilla = r'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Unidad 3: estimación y discusión — Airbnb Bogotá</title>
<style>
:root{--navy:#17324d;--blue:#246a8d;--ink:#263443;--muted:#596a79;--line:#d9e2ea;--pale:#f3f7fa}
*{box-sizing:border-box}body{margin:0;background:#edf2f6;color:var(--ink);font:15px/1.6 "Segoe UI",Arial,sans-serif}
main{max-width:980px;margin:28px auto;padding:42px 56px;background:#fff;box-shadow:0 8px 28px #17324d18}
h1,h2{color:var(--navy);line-height:1.25}h1{font-size:1.8rem;margin:.3rem 0 .5rem}h2{font-size:1.18rem;margin:1.7rem 0 .5rem;border-bottom:1px solid var(--line);padding-bottom:.35rem}
p{margin:.55rem 0}.subtitle{color:var(--muted)}.point{border-left:4px solid var(--blue);padding:1px 16px;margin:1.25rem 0;background:#fbfcfd}
table{width:100%;border-collapse:collapse;margin:.8rem 0 1rem;font-size:.9rem}th{background:var(--navy);color:white;text-align:left;padding:8px}td{border-bottom:1px solid var(--line);padding:7px;vertical-align:top}tr:nth-child(even) td{background:var(--pale)}
figure{margin:1rem 0 1.3rem}figure img{display:block;width:100%;height:auto;border:1px solid var(--line)}figcaption{font-size:.88rem;color:var(--muted);margin-top:.45rem}
.note{font-size:.9rem;color:var(--muted)}.references p{padding-left:1.2rem;text-indent:-1.2rem;font-size:.9rem;overflow-wrap:anywhere}
@media(max-width:700px){main{margin:0;padding:24px 18px}table{font-size:.8rem}}
</style>
</head><body><main>
<p class="subtitle">Maestría en Analítica de Datos · Inferencia y Regresión · Unidad 3</p>
<h1>Capacidad, tipo de alojamiento y precio anunciado en Airbnb Bogotá</h1>
<p class="subtitle">Docente: Frederick Andres Mendoza Lozano · Captura de Inside Airbnb del 14 de septiembre de 2026</p>
<p>Se analizaron todos los anuncios de la captura que cumplieron los criterios definidos. Después de excluir precios faltantes o no válidos y alojamientos distintos de completos y habitaciones privadas, quedaron 18.648 registros. La variable respuesta fue el logaritmo natural del precio anunciado por noche; las variables explicativas fueron la capacidad y el tipo de alojamiento. La categoría de referencia fue alojamiento completo.</p>

<section class="point"><h2>1. Estimación del modelo</h2>
<p>Se estimó una regresión lineal múltiple. La tabla presenta los coeficientes en escala logarítmica, sus errores estándar agrupados por anfitrión, valores p e intervalos de confianza del 95 %.</p>
<table><thead><tr><th>Parámetro</th><th>Coeficiente</th><th>Error estándar</th><th>Valor p</th><th>IC del 95 %</th></tr></thead>
<tbody>
<tr><td>Intercepto</td><td>11,8026</td><td>0,0207</td><td>&lt; 0,001</td><td>[11,7621; 11,8431]</td></tr>
<tr><td>Capacidad (por huésped adicional)</td><td>0,1144</td><td>0,0046</td><td>&lt; 0,001</td><td>[0,1055; 0,1234]</td></tr>
<tr><td>Habitación privada (ref.: alojamiento completo)</td><td>−0,5821</td><td>0,0227</td><td>&lt; 0,001</td><td>[−0,6266; −0,5375]</td></tr>
</tbody></table>
<p>En términos porcentuales, a igual tipo de alojamiento, cada huésped adicional de capacidad se asocia con un precio anunciado 12,1 % mayor (IC 95 %: 11,1 % a 13,1 %). A igual capacidad, una habitación privada se asocia con un precio 44,1 % menor que un alojamiento completo (IC 95 %: −46,6 % a −41,6 %). Son asociaciones, no efectos causales.</p>
<figure><img src="__RESULTADOS__" alt="Cambios porcentuales asociados a capacidad y tipo de alojamiento con intervalos de confianza"><figcaption><strong>Figura 1.</strong> Cambios porcentuales estimados e intervalos de confianza del 95 %. Los errores estándar se agruparon por anfitrión. Elaboración propia.</figcaption></figure>
</section>

<section class="point"><h2>2. Bondad de ajuste</h2>
<p>El R² ajustado fue 0,3158. En esta muestra, capacidad y tipo de alojamiento explican cerca del 31,6 % de la variación observada en el logaritmo del precio. El ajuste es parcial: otras características no incluidas —como ubicación, servicios y reputación— también pueden relacionarse con el precio. El R² no mide causalidad ni, por sí solo, la calidad para pronosticar.</p></section>

<section class="point"><h2>3. Evaluación de supuestos</h2>
<ul>
<li><strong>Normalidad:</strong> no se observa en los residuos (Jarque–Bera = 187.024,6; p &lt; 0,001); el gráfico Q-Q muestra desviaciones en las colas.</li>
<li><strong>Homoscedasticidad:</strong> no se cumple según Breusch–Pagan/Koenker (LM = 93,65; p &lt; 0,001); hay evidencia de heterocedasticidad.</li>
<li><strong>Independencia:</strong> no puede darse por garantizada. El 69,06 % de anuncios pertenece a anfitriones con múltiples publicaciones, por lo que podría haber semejanza entre anuncios del mismo anfitrión.</li>
<li><strong>Multicolinealidad:</strong> no se aprecia un problema importante; VIF = 1,068 para ambas variables explicativas.</li>
</ul>
<figure><img src="__DIAGNOSTICOS__" alt="Gráficos de diagnóstico de residuos, normalidad, varianza y distancia de Cook"><figcaption><strong>Figura 2.</strong> Diagnósticos del modelo logarítmico. El Q-Q evidencia desviaciones de normalidad y la dispersión de residuos no es constante. La distancia de Cook sirve para identificar registros que ameritan revisión, no para eliminarlos automáticamente. Elaboración propia.</figcaption></figure>
</section>

<section class="point"><h2>4. Alternativas y manejo de los incumplimientos</h2>
<p>Se mantuvo el logaritmo del precio porque representa mejor una variable con fuerte asimetría, aunque no resolvió por completo los problemas de residuos. Para la heterocedasticidad se compararon errores estándar clásicos y robustos HC3 (MacKinnon &amp; White, 1985). Como algunos anfitriones publican varios anuncios, se reportaron errores estándar agrupados por anfitrión; estos aumentan la incertidumbre estimada y contemplan posibles correlaciones dentro del anfitrión (Cameron &amp; Miller, 2015). Este ajuste no elimina todos los problemas de especificación. Se conservaron los precios extremos porque no se confirmó que fueran errores; las observaciones señaladas por Cook se dejan para revisión, sin exclusión automática. Para ampliar el estudio se podrían incluir ubicación y otras características observables.</p>
<p class="note">La inferencia con errores agrupados se apoya en Cameron y Miller (2015). Los diagnósticos y el tamaño muestral se interpretan en conjunto; no se afirma que el supuesto de normalidad se haya cumplido.</p></section>

<section class="point"><h2>5. Comparación con un estudio relacionado</h2>
<p>Toader et al. (2022) analizaron determinantes del precio de anuncios de Airbnb y reportaron relaciones con características del alojamiento, participación del anfitrión, reputación, ubicación y políticas de alquiler. Esto coincide de forma general con que las características del anuncio aporten información sobre el precio. La comparación es limitada porque el estudio utilizó otra población y modelos de ecuaciones estructurales, mientras que aquí se estimó una regresión lineal con dos variables explicativas en Bogotá.</p></section>

<section class="references"><h2>Referencias</h2>
<p>Cameron, A. C., &amp; Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. <em>Journal of Human Resources, 50</em>(2), 317–372. <a href="https://doi.org/10.3368/jhr.50.2.317">https://doi.org/10.3368/jhr.50.2.317</a></p>
<p>MacKinnon, J. G., &amp; White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. <em>Journal of Econometrics, 29</em>(3), 305–325. <a href="https://doi.org/10.1016/0304-4076(85)90158-7">https://doi.org/10.1016/0304-4076(85)90158-7</a></p>
<p>Inside Airbnb. (2026). <em>Bogotá: datos detallados de anuncios, 14 de septiembre de 2026</em> [Conjunto de datos]. <a href="https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz">Descarga de listings.csv.gz</a></p>
<p>Toader, V., Negrușa, A. L., Bode, O. R., &amp; Rus, R. V. (2022). Analysis of price determinants in the case of Airbnb listings. <em>Economic Research-Ekonomska Istraživanja, 35</em>(1), 2493–2509. <a href="https://doi.org/10.1080/1331677X.2021.1962380">https://doi.org/10.1080/1331677X.2021.1962380</a></p>
</section>
</main></body></html>'''

    html = plantilla.replace("__RESULTADOS__", imagen_data_uri(resultados))
    html = html.replace("__DIAGNOSTICOS__", imagen_data_uri(diagnosticos))
    destino.write_text(html, encoding="utf-8")
    print(f"Resumen HTML para el foro generado: {destino}")


if __name__ == "__main__":
    main()
