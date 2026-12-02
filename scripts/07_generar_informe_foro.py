"""Genera un informe HTML autónomo para adjuntar al foro de la Unidad 3."""

from base64 import b64encode
from pathlib import Path


def imagen_embebida(ruta: Path) -> str:
    contenido = b64encode(ruta.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{contenido}"


def main() -> None:
    proyecto = Path(__file__).resolve().parent.parent
    figuras = proyecto / "figuras"
    grafico_resultados = figuras / "coeficientes_agrupados_anfitrion.png"
    grafico_diagnosticos = figuras / "diagnosticos_modelo_log.png"
    for ruta in (grafico_resultados, grafico_diagnosticos):
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontró la figura: {ruta}")

    salida = proyecto / "informes" / "U3_Aporte_Foro_Airbnb_Bogota.html"
    salida.parent.mkdir(parents=True, exist_ok=True)

    html = r'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Regresión lineal de precios anunciados en Airbnb Bogotá</title>
<style>
  :root { --navy:#17324d; --blue:#246a8d; --orange:#d66a3a; --ink:#263443; --muted:#5b6b7b; --line:#d9e2ea; --paper:#fff; --pale:#f3f7fa; }
  * { box-sizing:border-box; }
  body { margin:0; background:#edf2f6; color:var(--ink); font:16px/1.65 "Segoe UI",Arial,sans-serif; }
  main { max-width:980px; margin:34px auto; padding:56px 70px; background:var(--paper); box-shadow:0 8px 32px #17324d18; }
  .eyebrow { color:var(--blue); text-transform:uppercase; letter-spacing:.12em; font-size:.78rem; font-weight:700; }
  h1 { color:var(--navy); font-size:2rem; line-height:1.2; margin:.5rem 0 1rem; }
  h2 { color:var(--navy); font-size:1.35rem; margin:2rem 0 .6rem; border-bottom:1px solid var(--line); padding-bottom:.4rem; }
  p { margin:.65rem 0; }
  .institution { color:var(--muted); font-size:.94rem; }
  .names { background:var(--pale); padding:16px 20px; border-left:4px solid var(--blue); border-radius:4px; }
  .names p { margin:.15rem 0; }
  .summary { background:#f7fafc; border:1px solid var(--line); padding:18px 22px; border-radius:8px; }
  table { width:100%; border-collapse:collapse; margin:1rem 0 1.5rem; font-size:.92rem; }
  th { background:var(--navy); color:white; text-align:left; padding:9px; }
  td { padding:8px 9px; border-bottom:1px solid var(--line); vertical-align:top; }
  tr:nth-child(even) td { background:#f7fafc; }
  figure { margin:1.3rem 0 1.8rem; }
  figure img { display:block; width:100%; height:auto; border:1px solid var(--line); border-radius:5px; }
  figcaption { color:var(--muted); font-size:.9rem; margin-top:.55rem; }
  .metric { display:inline-block; background:#edf5f8; color:var(--navy); border-radius:5px; padding:2px 8px; font-weight:700; }
  .note { font-size:.93rem; color:var(--muted); }
  .references p { padding-left:1.3rem; text-indent:-1.3rem; font-size:.92rem; overflow-wrap:anywhere; }
  a { color:#145f91; }
  footer { border-top:1px solid var(--line); margin-top:2rem; padding-top:1rem; color:var(--muted); font-size:.85rem; }
  @media(max-width:700px) { main { margin:0; padding:28px 20px; } h1 { font-size:1.6rem; } }
  @media print { body { background:#fff; } main { box-shadow:none; margin:0 auto; padding:24px; } }
</style>
</head>
<body><main>
<header>
  <div class="eyebrow">Maestría en Analítica de Datos</div>
  <h1>Capacidad y tipo de alojamiento asociados con el precio anunciado en Airbnb Bogotá</h1>
  <p class="institution">Institución Universitaria Politécnico Grancolombiano · Inferencia y Regresión</p>
  <p class="institution">Foro grupal Unidad 3: regresión lineal y evaluación de supuestos · Grupos Unidad 2 - Actividad 1</p>
  <p class="institution"><strong>Docente:</strong> Frederick Andres Mendoza Lozano</p>
</header>

<section>
  <h2>Integrantes</h2>
  <div class="names">
    <p>Martínez Pinzón Edwin David</p>
    <p>Juan Duarte Romero</p>
    <p>Cristian Martínez Zapata</p>
    <p>Julián Andrés Ortiz Patiño</p>
    <p>Leidy Yurani Benavides Zúñiga</p>
  </div>
</section>

<section>
  <h2>Introducción</h2>
  <p>A partir de la entrega del Foro 2, en la que Leidy Yurani Benavides Zúñiga presentó un análisis desarrollado en Python, se tomó como referencia su metodología y se adaptó al estudio de anuncios de Airbnb en Bogotá. El análisis y la preparación de este informe se realizaron con apoyo de Codex de OpenAI, utilizado como herramienta para organizar el código, revisar los resultados y mejorar su presentación. La selección del tema, la interpretación y las decisiones académicas corresponden al grupo.</p>
</section>

<section>
  <h2>Pregunta y datos</h2>
  <div class="summary">
    <p><strong>Pregunta de investigación.</strong> ¿Cómo se relacionan la capacidad del alojamiento y el tipo de espacio con el precio anunciado por noche en Airbnb en Bogotá?</p>
    <p>Se utilizaron microdatos de anuncios de Bogotá descargados de Inside Airbnb, correspondientes a la captura del 14 de septiembre de 2026. Cada fila representa un anuncio. No se tomó una muestra aleatoria: se analizaron todos los registros de la captura que cumplieron los criterios de inclusión. Tras excluir precios faltantes o no válidos y tipos de alojamiento distintos de “alojamiento completo” y “habitación privada”, quedaron 18.648 registros.</p>
    <p><strong>Modelo.</strong> Se estimó una regresión lineal múltiple con el logaritmo natural del precio como variable respuesta y la capacidad (número de huéspedes) y el tipo de alojamiento como variables explicativas. La categoría de referencia fue alojamiento completo.</p>
  </div>
</section>

<section>
  <h2>Resultados principales</h2>
  <p>El modelo obtuvo un R² ajustado de <span class="metric">0,316</span>. Manteniendo constante el tipo de alojamiento, cada huésped adicional de capacidad se asoció con un precio anunciado aproximadamente 12,1 % mayor (IC del 95 %: 11,1 % a 13,1 %). A igual capacidad, el precio anunciado de una habitación privada fue aproximadamente 44,1 % menor que el de un alojamiento completo (IC del 95 %: −46,6 % a −41,6 %). Para ambos coeficientes, p &lt; 0,001.</p>
  <p>La inferencia se calculó con errores estándar agrupados por anfitrión, pues una proporción importante de los anuncios corresponde a anfitriones con más de una publicación. Este ajuste sigue la recomendación de considerar la dependencia dentro de grupos al calcular la incertidumbre (Cameron &amp; Miller, 2015). Los resultados describen asociaciones y no permiten atribuir causalidad.</p>
  <table>
    <thead><tr><th>Parámetro</th><th>Coeficiente (log)</th><th>Error estándar agrupado</th><th>p</th><th>IC del 95 % del coeficiente</th></tr></thead>
    <tbody>
      <tr><td>Intercepto</td><td>11,8026</td><td>0,0207</td><td>&lt; 0,001</td><td>[11,7621; 11,8431]</td></tr>
      <tr><td>Capacidad (por huésped adicional)</td><td>0,1144</td><td>0,0046</td><td>&lt; 0,001</td><td>[0,1055; 0,1234]</td></tr>
      <tr><td>Habitación privada (ref.: alojamiento completo)</td><td>−0,5821</td><td>0,0227</td><td>&lt; 0,001</td><td>[−0,6266; −0,5375]</td></tr>
    </tbody>
  </table>
  <p class="note">El intercepto se incluye para completar la especificación; representa el valor esperado para capacidad cero en la categoría de referencia, una condición fuera del rango práctico de los anuncios analizados.</p>
  <figure>
    <img src="__FIGURA_RESULTADOS__" alt="Coeficientes porcentuales estimados e intervalos de confianza del 95 por ciento">
    <figcaption><strong>Figura 1.</strong> Asociaciones estimadas entre capacidad, tipo de alojamiento y precio anunciado. Los puntos representan los cambios porcentuales estimados y las barras sus intervalos de confianza del 95 %. Los errores estándar se agruparon por anfitrión. La línea vertical señala el cambio de 0 %. Elaboración propia.</figcaption>
  </figure>
</section>

<section>
  <h2>Evaluación de supuestos y limitaciones</h2>
  <p>Los diagnósticos sugieren que los residuos se apartan de la normalidad (Jarque–Bera = 187.024,6; p &lt; 0,001) y que existe heterocedasticidad (Breusch–Pagan/Koenker = 93,65; p &lt; 0,001). El VIF fue 1,068 para ambas variables explicativas, sin señal de multicolinealidad preocupante. La independencia no puede garantizarse: 69,06 % de los anuncios pertenece a anfitriones con publicaciones repetidas. Por ello se reportaron errores estándar agrupados por anfitrión. Esta medida ajusta la incertidumbre ante posibles relaciones dentro de cada anfitrión, pero no corrige por sí sola otros problemas de especificación.
  </p>
  <figure>
    <img src="__FIGURA_DIAGNOSTICOS__" alt="Cuatro gráficos de diagnóstico de residuos del modelo lineal">
    <figcaption><strong>Figura 2.</strong> Diagnóstico del modelo con el logaritmo del precio. El gráfico Q-Q muestra desviaciones de la normalidad y los gráficos de residuos sugieren variación desigual y algunas observaciones que conviene revisar. Estos gráficos orientan la evaluación, pero no prueban por sí solos que se cumplan los supuestos. Elaboración propia.</figcaption>
  </figure>
  <p class="note">El análisis usa únicamente capacidad y tipo de alojamiento; no incluye ubicación específica, servicios, calificaciones u otras características que también podrían relacionarse con el precio. Por ello, el R² y los coeficientes deben interpretarse dentro del alcance del modelo.</p>
  <h3>Alternativas consideradas</h3>
  <p>La transformación logarítmica reduce la asimetría del precio, aunque no eliminó la heterocedasticidad ni las desviaciones de normalidad. Para la heterocedasticidad se compararon errores estándar clásicos, robustos HC3 (MacKinnon &amp; White, 1985) y agrupados por anfitrión; se presentan los agrupados porque también consideran la posible relación entre anuncios del mismo anfitrión (Cameron &amp; Miller, 2015). Las estimaciones de los coeficientes no cambian al modificar el cálculo de los errores estándar, pero sí cambia su incertidumbre. Como siguiente mejora, se recomienda ampliar el modelo con ubicación y otras características disponibles, y revisar la sensibilidad de los resultados. Los puntos señalados por distancia de Cook se toman como casos para revisión, no como razón automática para eliminar anuncios.</p>
</section>

<section>
  <h2>Relación con estudios previos</h2>
  <p>Toader et al. (2022) estudian factores vinculados al precio de Airbnb, entre ellos características del anuncio, participación del anfitrión, reputación, ubicación y políticas de alquiler. Sus resultados señalan que las características del anuncio y la participación del anfitrión se relacionan con el precio. Esto coincide en términos generales con que las características del alojamiento aportan información, aunque la comparación es limitada: ese estudio utiliza modelos de ecuaciones estructurales y otra población; aquí se usa regresión lineal con dos predictores en anuncios de Bogotá.</p>
</section>

<section>
  <h2>Decisión grupal y aportes de la retroalimentación</h2>
  <p>Para esta entrega, el grupo tomó como base la propuesta sobre precios anunciados en Airbnb Bogotá y acordó desarrollar una sola pregunta y un solo modelo, tal como solicita la actividad. Las propuestas individuales de los integrantes emplean otros conjuntos de datos y preguntas; por eso se conservan como ejercicios independientes y no se mezclan sus observaciones ni sus resultados con esta estimación.</p>
  <p>En la retroalimentación, Edwin Martínez Pinzón y Cristian Martínez Zapata recomendaron considerar la ubicación y revisar los anuncios con residuos extremos. Estas observaciones se incorporan como limitaciones y líneas de mejora: la ubicación no se añadió al modelo actual y los valores extremos no se eliminaron sin verificar primero su validez. Leidy Yurani Benavides Zúñiga había desarrollado en Python el trabajo tomado como referencia metodológica para organizar este análisis. Los comentarios de los compañeros ayudan a precisar el alcance del modelo y las verificaciones que convendría realizar en una versión ampliada.</p>
  <p>El desarrollo reproducible, los scripts y el manual de análisis en Python están disponibles en el <a href="https://github.com/JulianOrtiz84/unidad3-airbnb-bogota">repositorio del proyecto</a>.</p>
</section>

<section class="references">
  <h2>Referencias</h2>
  <p>Cameron, A. C., &amp; Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. <em>Journal of Human Resources, 50</em>(2), 317–372. <a href="https://doi.org/10.3368/jhr.50.2.317">https://doi.org/10.3368/jhr.50.2.317</a></p>
  <p>MacKinnon, J. G., &amp; White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. <em>Journal of Econometrics, 29</em>(3), 305–325. <a href="https://doi.org/10.1016/0304-4076(85)90158-7">https://doi.org/10.1016/0304-4076(85)90158-7</a></p>
  <p>Inside Airbnb. (2026). <em>Bogotá: datos detallados de anuncios, 14 de septiembre de 2026</em> [Conjunto de datos]. <a href="https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz">Descarga de listings.csv.gz</a></p>
  <p>Toader, V., Negrușa, A. L., Bode, O. R., &amp; Rus, R. V. (2022). Analysis of price determinants in the case of Airbnb listings. <em>Economic Research-Ekonomska Istraživanja, 35</em>(1), 2493–2509. <a href="https://doi.org/10.1080/1331677X.2021.1962380">https://doi.org/10.1080/1331677X.2021.1962380</a></p>
</section>
<footer>Informe elaborado para la discusión académica de la Unidad 3. Los resultados se basan en los datos y el modelo descritos en este documento.</footer>
</main></body></html>'''

    html = html.replace("__FIGURA_RESULTADOS__", imagen_embebida(grafico_resultados))
    html = html.replace("__FIGURA_DIAGNOSTICOS__", imagen_embebida(grafico_diagnosticos))
    salida.write_text(html, encoding="utf-8")
    print(f"Informe HTML generado: {salida}")
    print(f"Tamaño: {salida.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
