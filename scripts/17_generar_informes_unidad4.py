"""Genera los informes HTML de Unidad 4, con código y sin código."""

from base64 import b64encode
import csv
from html import escape
from pathlib import Path


# Identifica las carpetas del proyecto a partir de la ubicación del generador.
RAIZ = Path(__file__).resolve().parents[1]
INFORMES = RAIZ / "informes"
FIGURAS = RAIZ / "figuras"
SCRIPTS = RAIZ / "scripts"

# Declara los integrantes del informe grupal.
INTEGRANTES = [
    "Martinez Pinzon Edwin David",
    "Juan Duarte Romero",
    "Cristian Martinez Zapata",
    "Julian Andres Ortiz Patiño",
    "Leidy Yurani Benavides Zúñiga",
]

# Reúne los scripts de preparación, estimación y diagnóstico que reproducen
# los modelos descritos en el informe con código.
SCRIPTS_ANALISIS = [
    "02_preparacion_datos.py",
    "03_regresion_lineal.py",
    "04_diagnosticos_supuestos.py",
    "05_comparar_errores_estandar.py",
    "06_grafico_resultados_foro.py",
    "11_preparacion_datos_unidad4.py",
    "12_modelo_logistico_superhost.py",
    "13_modelo_poisson_resenas.py",
    "14_comparar_poisson_binomial_negativa.py",
    "15_diagnosticos_binomial_negativa.py",
    "16_comparar_nb2_ubicacion_estancia.py",
    "18_comparar_precio_con_ubicacion.py",
    "17_generar_informes_unidad4.py",
]


def figura_embebida(nombre: str, texto_alternativo: str) -> str:
    """Devuelve una imagen PNG embebida para que cada HTML sea autónomo."""
    ruta = FIGURAS / nombre
    datos = b64encode(ruta.read_bytes()).decode("ascii")
    return (
        f'<figure><img src="data:image/png;base64,{datos}" '
        f'alt="{escape(texto_alternativo)}"><figcaption>'
        f'{escape(texto_alternativo)}</figcaption></figure>'
    )


def tabla_csv(nombre: str, titulo: str, columnas: list[tuple[str, str]], filtro=None) -> str:
    """Inserta tablas completas de coeficientes guardadas por los scripts.

    Cada elemento de columnas indica el nombre original del campo y su rótulo.
    El parámetro filtro permite mostrar solo una submuestra, como errores agrupados.
    """
    ruta = RAIZ / "data" / "processed" / nombre
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    if filtro:
        filas = [fila for fila in filas if filtro(fila)]
    encabezados = "".join(f"<th>{escape(rotulo)}</th>" for _, rotulo in columnas)
    cuerpo = []
    for fila in filas:
        valores = []
        for campo, _ in columnas:
            valor = fila.get(campo, "")
            # Presenta p-valores en formato legible y evita mostrarlos como cero.
            if campo in {"p", "valor_p"}:
                try:
                    p_valor = float(valor)
                    valor = "&lt; 0,001" if p_valor < 0.001 else f"{p_valor:.3f}".replace(".", ",")
                except (TypeError, ValueError):
                    valor = escape(valor)
            else:
                # Redondea valores numéricos de anexos para facilitar su lectura.
                try:
                    valor = f"{float(valor):.4f}".replace(".", ",")
                except (TypeError, ValueError):
                    valor = escape(valor)
            valores.append(f"<td>{valor}</td>")
        celdas = "".join(valores)
        cuerpo.append(f"<tr>{celdas}</tr>")
    return (
        f"<details class='result-table'><summary>{escape(titulo)}</summary>"
        f"<div class='table-scroll'><table><thead><tr>{encabezados}</tr></thead>"
        f"<tbody>{''.join(cuerpo)}</tbody></table></div></details>"
    )


def sensibilidad_precio_html() -> str:
    """Construye tabla y texto de comparación del precio con control local."""
    carpeta = RAIZ / "data" / "processed"
    with (carpeta / "comparacion_precio_ubicacion.csv").open(
        encoding="utf-8-sig", newline=""
    ) as archivo:
        metricas = {fila["modelo"]: fila for fila in csv.DictReader(archivo)}
    with (carpeta / "coeficientes_precio_ubicacion.csv").open(
        encoding="utf-8-sig", newline=""
    ) as archivo:
        coeficientes = list(csv.DictReader(archivo))

    base = metricas["Modelo base"]
    ampliado = metricas["Modelo + localidad"]
    n_muestra = f"{int(float(base['anuncios'])):,}".replace(",", ".")
    terminos = {
        "accommodates_num": "Capacidad (por huésped adicional)",
        "C(room_type, Treatment(reference='Entire home/apt'))[T.Private room]":
            "Habitación privada (vs. alojamiento completo)",
    }
    filas_efectos = {
        (fila["modelo"], fila["termino"]): fila for fila in coeficientes
    }

    def numero(valor: str, digitos: int = 3) -> str:
        """Formatea un decimal con coma para el informe en español."""
        return f"{float(valor):.{digitos}f}".replace(".", ",")

    def valor_p(valor: str) -> str:
        """Expresa p-valores pequeños sin redondearlos a cero."""
        p = float(valor)
        return "&lt; 0,001" if p < 0.001 else numero(valor, 3)

    filas_tabla = []
    for modelo, valores in [("Modelo base", base), ("Modelo + localidad", ampliado)]:
        filas_tabla.append(
            "<tr>"
            f"<td>{escape(modelo)}</td><td>{int(float(valores['anuncios'])):,}".replace(",", ".") + "</td>"
            f"<td>{numero(valores['R2_ajustado'], 4)}</td>"
            f"<td>{numero(valores['AIC'], 1)}</td>"
            f"<td>{numero(valores['BIC'], 1)}</td></tr>"
        )

    efectos_tabla = []
    for termino, etiqueta in terminos.items():
        celdas = []
        for modelo in ["Modelo base", "Modelo + localidad"]:
            fila = filas_efectos[(modelo, termino)]
            celdas.append(
                f"<td>{numero(fila['cambio_porcentual'], 1)} % "
                f"[{numero(fila['IC95_inferior_porcentaje'], 1)}; "
                f"{numero(fila['IC95_superior_porcentaje'], 1)}]</td>"
            )
            celdas.append(f"<td>{valor_p(fila['valor_p'])}</td>")
        efectos_tabla.append(
            f"<tr><td>{escape(etiqueta)}</td>{''.join(celdas)}</tr>"
        )

    cambio_r2 = float(ampliado["R2_ajustado"]) - float(base["R2_ajustado"])
    privada_base = float(
        filas_efectos[("Modelo base", list(terminos)[1])]["cambio_porcentual"]
    )
    privada_local = float(
        filas_efectos[("Modelo + localidad", list(terminos)[1])]["cambio_porcentual"]
    )
    capacidad_local = float(
        filas_efectos[("Modelo + localidad", "accommodates_num")]["cambio_porcentual"]
    )

    return f"""
      <h3>Sensibilidad del modelo de precio a la ubicación</h3>
      <p>Como análisis de sensibilidad, se comparó el modelo original con una especificación que incorpora controles categóricos para las 20 localidades registradas en <code>neighbourhood_cleansed</code>. Ambos modelos se estimaron con los mismos {n_muestra} anuncios y errores estándar agrupados por anfitrión; Chapinero es la categoría de referencia. La comparación permite evaluar cuánto cambian las asociaciones principales al controlar por ubicación.</p>
      <table><thead><tr><th>Especificación</th><th>n</th><th>R² ajustado</th><th>AIC</th><th>BIC</th></tr></thead><tbody>{''.join(filas_tabla)}</tbody></table>
      <p>Al incluir localidad, el R² ajustado aumenta en {numero(cambio_r2, 4)}. La asociación estimada para habitación privada pasa de {numero(privada_base, 1)} % a {numero(privada_local, 1)} %, mientras que la de capacidad queda en {numero(capacidad_local, 1)} % por huésped adicional. El cambio indica que la comparación entre tipos de alojamiento depende parcialmente de la composición por localidad; sigue siendo una asociación condicionada a las variables observadas.</p>
      <table><thead><tr><th>Asociación</th><th>Modelo base, % [IC 95 %]</th><th>p</th><th>Con localidad, % [IC 95 %]</th><th>p</th></tr></thead><tbody>{''.join(efectos_tabla)}</tbody></table>
      {figura_embebida('comparacion_precio_ubicacion.png','Figura 2. Comparación de los cambios porcentuales estimados para capacidad y tipo de alojamiento, con y sin controles por localidad; intervalos del 95 % con errores agrupados por anfitrión.')}
      <p class="small">La comparación se limita a localidad, capacidad y tipo de alojamiento. No incluye variables de barrio a una escala más detallada, amenidades, calidad percibida ni tiempo de respuesta. El VIF reportado en el análisis principal corresponde al modelo sin localidad; no se calculó un VIF para esta especificación ampliada.</p>
    """


def anexo_codigo() -> str:
    """Incluye los scripts analíticos comentados en el HTML con código."""
    bloques = []
    for nombre in SCRIPTS_ANALISIS:
        ruta = SCRIPTS / nombre
        codigo = escape(ruta.read_text(encoding="utf-8"))
        bloques.append(
            f'<details open><summary>{escape(nombre)}</summary>'
            f'<pre><code>{codigo}</code></pre></details>'
        )
    return "\n".join(bloques)


def html_informe(con_codigo: bool) -> str:
    """Construye una versión completa con o sin el anexo de código Python."""
    portada = f"""
    <section class="page cover">
      <p class="institution">Institución Universitaria Politécnico Grancolombiano</p>
      <p class="program">Maestría en Analítica de Datos · Inferencia y Regresión</p>
      <div class="rule"></div>
      <h1>Características de alojamientos, anfitriones y reseñas en Airbnb Bogotá</h1>
      <p class="subtitle">Regresión lineal, logística y modelos de conteo · Unidad 4</p>
      <h2>Integrantes</h2>
      <ul class="authors">{''.join(f'<li>{escape(nombre)}</li>' for nombre in INTEGRANTES)}</ul>
      <p class="cover-note">Captura de Bogotá de Inside Airbnb del 14 de septiembre de 2026.<br>
      Informe en formato HTML {"con código Python" if con_codigo else "sin código"}.</p>
      <p class="repo">Repositorio de análisis: <a href="https://github.com/JulianOrtiz84/unidad3-airbnb-bogota">github.com/JulianOrtiz84/unidad3-airbnb-bogota</a></p>
    </section>
    """

    introduccion = """
    <section class="page">
      <h1>1. Planteamiento y objetivos</h1>
      <p>Los alojamientos publicados en plataformas digitales presentan diferencias de precio, actividad de reseñas y características de anfitrión. Analizar estos resultados con un único modelo no sería adecuado: el precio es continuo, la condición <em>superhost</em> es binaria y las reseñas son conteos no negativos. Por ello, este estudio complementa la regresión lineal de la Unidad 3 con regresión logística y modelos de conteo. La metodología se apoya en la lectura de la Unidad 4 y se complementa con textos sobre modelos lineales generalizados y su aplicación (Mendoza Lozano, 2026; McCullagh &amp; Nelder, 1989; Roback &amp; Legler, 2021).</p>
      <p><strong>Pregunta general.</strong> ¿Cómo se asocian las características de los anuncios y de los anfitriones con el precio anunciado, la condición <em>superhost</em> y la cantidad de reseñas en Airbnb Bogotá?</p>
      <p><strong>Objetivo general.</strong> Analizar dichas asociaciones mediante modelos lineal, logístico y de conteo, y evaluar el ajuste y las limitaciones de cada especificación.</p>
      <p><strong>Objetivos específicos.</strong></p>
      <ol>
        <li>Estimar la asociación de capacidad y tipo de alojamiento con el logaritmo del precio por noche.</li>
        <li>Evaluar cómo las características resumidas del portafolio de un anfitrión se asocian con que figure como <em>superhost</em>.</li>
        <li>Modelar el número de reseñas de los últimos 12 meses por anuncio y evaluar Poisson frente a la alternativa binomial negativa NB2.</li>
        <li>Revisar supuestos, diagnósticos y sensibilidad para delimitar el alcance de los resultados.</li>
      </ol>
      <h2>Datos y selección de la muestra</h2>
      <p>Se utilizó la captura pública de anuncios de Bogotá publicada por Inside Airbnb el 14 de septiembre de 2026. La base original tenía 19.505 registros. Se conservaron anuncios con precio y capacidad positivos y válidos, alojamiento completo o habitación privada, identificador de anfitrión, condición <em>superhost</em> y conteo de reseñas de 12 meses válidos. La muestra resultante contiene 18.648 anuncios: 13.655 alojamientos completos y 4.993 habitaciones privadas. No se eliminaron precios extremos de manera automática. Para la comparación NB2 ampliada se excluyeron siete registros sin dato válido de mínimo de noches y se compararon ambos modelos sobre los mismos 18.641 anuncios.</p>
      <p>Los archivos originales no forman parte del repositorio. Las variables derivadas se guardan localmente y se excluyen de Git. La unidad de análisis varía según la respuesta: anfitrión para la logística y anuncio para los modelos de precio y reseñas.</p>
      <p class="small">Fuente: Inside Airbnb (2026), captura Bogotá del 14 de septiembre de 2026.</p>
    </section>
    """

    resumen = """
    <section class="page">
      <h1>Resumen</h1>
      <p>Este estudio analiza cómo se asocian las características de los alojamientos y de sus anfitriones con el precio anunciado, la condición <em>superhost</em> y la cantidad de reseñas en Airbnb Bogotá. Se utilizó la captura de Inside Airbnb del 14 de septiembre de 2026. La muestra incluye 18.648 anuncios y, para la regresión logística, 8.110 anfitriones. Se estimó una regresión lineal para el logaritmo del precio, una regresión logística para la condición <em>superhost</em> y modelos Poisson y binomial negativo NB2 para el conteo de reseñas. Como análisis de sensibilidad, se añadieron controles por localidad al modelo de precio. El R² ajustado pasó de 0,3158 a 0,3873 y la asociación estimada de habitación privada cambió de −44,1 % a −37,7 %. El NB2 superó el ajuste de Poisson, aunque en su especificación ampliada predijo 371 ceros menos que los observados. Los resultados describen asociaciones en una captura transversal y no permiten establecer causalidad.</p>
      <p><strong>Palabras clave:</strong> Airbnb, precio anunciado, regresión lineal, regresión logística, binomial negativa, Bogotá.</p>
    </section>
    """

    metodologia = """
    <section class="page">
      <h1>2. Metodología</h1>
      <h2>Regresión lineal múltiple: precio anunciado</h2>
      <p>La respuesta es el logaritmo natural del precio anunciado por noche. Los predictores son capacidad de huéspedes y tipo de alojamiento, con alojamiento completo como categoría de referencia. El modelo se estimó por mínimos cuadrados ordinarios. Para la inferencia se presentan errores estándar agrupados por anfitrión, dado que un anfitrión puede publicar varios anuncios (Cameron &amp; Miller, 2015).</p>
      <p class="formula">ln(precioᵢ) = β₀ + β₁·capacidadᵢ + β₂·habitación privadaᵢ + εᵢ</p>
      <p>Como análisis de sensibilidad, se estimó una segunda especificación que añade indicadores para las localidades disponibles en <code>neighbourhood_cleansed</code>, con Chapinero como referencia. Se usó la misma muestra en ambas especificaciones y se mantuvo el agrupamiento de errores por anfitrión. Esta comparación permite observar cuánto cambian las asociaciones principales al controlar por ubicación; no se interpretan como efectos causales.</p>
      <p>Para facilitar la revisión de valores extremos, se identificaron los 20 anuncios con mayor precio y se conservaron en la muestra. No se estimó una regresión robusta tipo M de Huber; por ello, la sensibilidad de los resultados a observaciones extremas no queda evaluada con ese método.</p>
      <h2>Regresión logística: condición superhost</h2>
      <p>La respuesta binaria toma el valor 1 si el anfitrión figura como <em>superhost</em> y 0 en caso contrario. Se usa una observación por anfitrión (n = 8.110). Los predictores resumen su portafolio de anuncios elegibles en la muestra: logaritmo de la cantidad de anuncios, capacidad mediana, mediana de los logaritmos naturales de los precios por anuncio y proporción de alojamientos completos. La regresión logística se estimó por máxima verosimilitud (Mendoza Lozano, 2026; Roback &amp; Legler, 2021). Los coeficientes se exponen como razones de momios (OR, <em>odds ratios</em>). El pseudo-R² y el área bajo la curva ROC (AUC) se reportan como medidas de desempeño distintas del R² lineal; el puntaje de Brier resume el error probabilístico (Brier, 1950; Hosmer et al., 2013; James et al., 2021; McFadden, 1974).</p>
      <p class="formula">logit[P(superhostⱼ = 1)] = α₀ + α₁·ln(1 + anunciosⱼ) + α₂·mediana(capacidadⱼ) + α₃·mediana[ln(precio_anuncio)]ⱼ + α₄·proporción_completoⱼ</p>
      <h2>Modelos de conteo: reseñas</h2>
      <p>La respuesta principal es <code>number_of_reviews_ltm</code>, cantidad de reseñas registradas para el anuncio durante los 12 meses previos a la captura; no mide reservas efectivas ni huéspedes. El modelo de Poisson se estimó como referencia, con enlace logarítmico, y se comparó con la binomial negativa NB2 por máxima verosimilitud. En esta parametrización, si μ es la media condicional y α &gt; 0 el parámetro de dispersión, la varianza es μ + αμ²; esto permite que la varianza crezca más rápido que la media, a diferencia del supuesto de igualdad media-varianza de Poisson (Cameron &amp; Trivedi, 2013). Los errores estándar se agrupan por anfitrión. La especificación ampliada añade localidad y log(1 + mínimo de noches), con Chapinero como referencia. Los coeficientes exponenciados se interpretan como razones de tasas de incidencia (IRR, <em>incidence rate ratios</em>).</p>
      <p class="formula">log[E(reseñasᵢ | Xᵢ)] = γ₀ + γ₁·tipoᵢ + γ₂·capacidadᵢ + γ₃·ln(precioᵢ) + γ₄·localidadᵢ + γ₅·ln(1 + mínimo_nochesᵢ)</p>
      <p>Se compararon el criterio de información de Akaike (AIC) y el criterio de información bayesiano (BIC) sobre muestras equivalentes. En ambos, valores menores indican mejor ajuste relativo al penalizar la complejidad, pero no prueban causalidad ni sustituyen el análisis de residuos (Akaike, 1974). También se revisaron la dispersión de Pearson, el número de ceros observado y esperado, residuos cuantílicos y calibración por deciles.</p>
      <p>El factor de inflación de la varianza (VIF) se calculó para los predictores del modelo lineal de precio, del modelo logístico y del Poisson base. No se recalculó para el NB2 ampliado, por lo que el resultado del VIF no debe extenderse a esa especificación.</p>
    </section>

    <section class="page">
      <h1>2.1 Variables del estudio</h1>
      <p>La tabla resume la definición operativa, escala y función de cada variable. En los modelos por anuncio, se conserva la identificación del anfitrión únicamente para agrupar errores estándar; en la regresión logística se agrega la información de anuncios a una fila por anfitrión.</p>
      <table><thead><tr><th>Variable</th><th>Definición operativa</th><th>Tipo / escala</th><th>Rol y modelo</th></tr></thead><tbody>
      <tr><td>Precio anunciado</td><td>Precio por noche del anuncio; se modela su logaritmo natural.</td><td>Cuantitativa continua</td><td>Respuesta del modelo lineal.</td></tr>
      <tr><td>Capacidad (<code>accommodates</code>)</td><td>Número máximo de huéspedes permitido.</td><td>Cuantitativa discreta</td><td>Predictor lineal y de conteo; mediana por anfitrión en logística.</td></tr>
      <tr><td>Tipo de alojamiento (<code>room_type</code>)</td><td>Alojamiento completo o habitación privada; alojamiento completo es referencia.</td><td>Categórica nominal</td><td>Predictor lineal y de conteo.</td></tr>
      <tr><td>Condición <em>superhost</em></td><td>Indicador 1 si el anfitrión figura como superhost y 0 en caso contrario.</td><td>Binaria</td><td>Respuesta del modelo logístico a nivel de anfitrión.</td></tr>
      <tr><td>Cantidad de anuncios elegibles</td><td>Número de anuncios del anfitrión que permanecen en la muestra analítica tras aplicar filtros; se transforma con ln(1 + cantidad).</td><td>Conteo / transformada</td><td>Predictor logístico, resumido por anfitrión.</td></tr>
      <tr><td>Capacidad mediana</td><td>Mediana de huéspedes permitidos en los anuncios del anfitrión.</td><td>Cuantitativa discreta resumida</td><td>Predictor logístico.</td></tr>
      <tr><td>Mediana de log(precio)</td><td>Mediana de los valores ln(precio) de los anuncios del anfitrión; no es el logaritmo de la mediana del precio.</td><td>Cuantitativa continua resumida</td><td>Predictor logístico.</td></tr>
      <tr><td>Proporción de alojamientos completos</td><td>Fracción de anuncios elegibles del anfitrión que son alojamientos completos.</td><td>Proporción de 0 a 1</td><td>Predictor logístico.</td></tr>
      <tr><td>Reseñas últimos 12 meses (<code>number_of_reviews_ltm</code>)</td><td>Número de reseñas recibidas por el anuncio en los 12 meses previos a la captura.</td><td>Conteo entero no negativo</td><td>Respuesta Poisson y NB2 por anuncio.</td></tr>
      <tr><td>Ubicación (<code>neighbourhood_cleansed</code>)</td><td>Localidad reportada por Inside Airbnb; Chapinero es referencia en las especificaciones ampliadas.</td><td>Categórica nominal</td><td>Predictor en la sensibilidad del precio y en el NB2 ampliado.</td></tr>
      <tr><td>Mínimo de noches (<code>minimum_nights</code>)</td><td>Número mínimo de noches exigido para reservar; se transforma con ln(1 + valor).</td><td>Cuantitativa discreta / transformada</td><td>Predictor en el NB2 ampliado.</td></tr>
      <tr><td>Anfitrión (<code>host_id</code>)</td><td>Identificador usado para reconocer anuncios repetidos del mismo anfitrión.</td><td>Identificador nominal</td><td>Unidad de análisis logística y agrupación de errores en modelos por anuncio.</td></tr>
      </tbody></table>
      <h2>Abreviaturas y medidas</h2>
      <table><thead><tr><th>Abreviatura</th><th>Significado</th><th>Uso en el informe</th></tr></thead><tbody>
      <tr><td>AIC</td><td>Criterio de información de Akaike</td><td>Compara ajuste relativo penalizando la cantidad de parámetros.</td></tr>
      <tr><td>BIC</td><td>Criterio de información bayesiano (criterio de Schwarz)</td><td>Compara ajuste relativo con una penalización por complejidad que depende del tamaño muestral.</td></tr>
      <tr><td>AUC</td><td>Área bajo la curva ROC</td><td>Mide la capacidad del modelo logístico para ordenar casos positivos sobre negativos.</td></tr>
      <tr><td>ROC</td><td>Característica operativa del receptor</td><td>Curva de sensibilidad frente a tasa de falsos positivos para distintos umbrales.</td></tr>
      <tr><td>VIF</td><td>Factor de inflación de la varianza</td><td>Diagnóstico de multicolinealidad entre predictores.</td></tr>
      <tr><td>OR</td><td>Razón de momios (<em>odds ratio</em>)</td><td>Exponencial del coeficiente logístico; compara momios, no probabilidades directamente.</td></tr>
      <tr><td>IRR</td><td>Razón de tasas de incidencia</td><td>Exponencial del coeficiente de un modelo de conteo con enlace log.</td></tr>
      <tr><td>NB2</td><td>Parametrización NB2 de la distribución binomial negativa</td><td>Modelo de conteo con varianza μ + αμ² para representar sobredispersión.</td></tr>
      <tr><td>ZINB</td><td>Binomial negativa inflada en ceros</td><td>Alternativa que modela un proceso adicional para ceros; solo se propone como análisis futuro.</td></tr>
      <tr><td>EE</td><td>Error estándar</td><td>Cuantifica la incertidumbre de una estimación; agrupado por anfitrión en modelos por anuncio.</td></tr>
      <tr><td>IC 95 %</td><td>Intervalo de confianza del 95 %</td><td>Rango de valores compatibles con la estimación bajo el procedimiento inferencial utilizado.</td></tr>
      <tr><td>R² ajustado</td><td>Coeficiente de determinación ajustado</td><td>Proporción de variación explicada por la regresión lineal, con ajuste por cantidad de predictores.</td></tr>
      </tbody></table>
      <p class="small">La muestra se limita a anuncios con precio y capacidad válidos, de tipo alojamiento completo o habitación privada. En el modelo ampliado de conteo se trabaja con 18.641 anuncios por siete datos faltantes en mínimo de noches.</p>
    </section>
    """

    resultados = f"""
    <section class="page">
      <h1>3. Resultados</h1>
      <h2>Precio anunciado</h2>
      <p>El modelo lineal tiene R² ajustado de 0,3158. Manteniendo constante el tipo de alojamiento, un huésped adicional de capacidad se asocia con un precio geométrico estimado 12,1 % mayor (IC 95 % agrupado: 11,1 % a 13,1 %; p &lt; 0,001). A igual capacidad, una habitación privada se asocia con un precio 44,1 % menor que un alojamiento completo (IC 95 %: −46,6 % a −41,6 %; p &lt; 0,001). Los porcentajes se obtienen con 100·(exp(β)−1).</p>
      <table><thead><tr><th>Predictor</th><th>Coeficiente log</th><th>Error estándar agrupado</th><th>IC 95 % log</th><th>Cambio porcentual</th></tr></thead><tbody>
      <tr><td>Capacidad (por huésped)</td><td>0,1144</td><td>0,0046</td><td>[0,1055; 0,1234]</td><td>+12,1 % [11,1; 13,1]</td></tr>
      <tr><td>Habitación privada vs. alojamiento completo</td><td>−0,5821</td><td>0,0227</td><td>[−0,6266; −0,5375]</td><td>−44,1 % [−46,6; −41,6]</td></tr>
      </tbody></table>
      {tabla_csv('comparacion_errores_estandar.csv','Coeficientes completos del modelo lineal (errores agrupados por anfitrión)', [('termino','Término'),('coeficiente_log','β'),('error_estandar','EE agrupado'),('valor_p','p'),('IC95_inferior','IC 95 % inf.'),('IC95_superior','IC 95 % sup.'),('cambio_porcentual','Cambio %')], lambda fila: fila['metodo_error_estandar'] == 'Agrupado por anfitrión')}
      {figura_embebida('coeficientes_agrupados_anfitrion.png','Figura 1. Asociaciones estimadas con el precio: capacidad y tipo de alojamiento; intervalos de confianza del 95 % con errores agrupados por anfitrión.')}
      {sensibilidad_precio_html()}
      <p>Los diagnósticos del modelo lineal señalaron desviaciones de normalidad y heterocedasticidad; el factor de inflación de la varianza (VIF) fue 1,068. Los errores agrupados ajustan la incertidumbre ante la repetición de anuncios por anfitrión, pero no corrigen por sí solos la forma funcional ni variables omitidas.</p>
    </section>

    <section class="page">
      <h1>3. Resultados: condición superhost</h1>
      <h2>Condición superhost</h2>
      <p>De los 8.110 anfitriones, 2.537 (31,3 %) figuran como <em>superhost</em>. El pseudo-R² de McFadden fue 0,064, el área bajo la curva ROC (AUC) 0,666 y el puntaje de Brier 0,200; AIC = 9.443,35 y BIC = 9.478,36. Los factores de inflación de la varianza (VIF) estuvieron entre 1,02 y 1,63. Estas medidas indican discriminación modesta, no un R² lineal.</p>
      <p>Como referencia, un modelo sin predictores que asignara a todos los anfitriones la prevalencia observada (31,3 %) tendría un Brier de aproximadamente 0,215. El 0,200 del modelo es menor en cerca de 6,9 %, una mejora modesta en esta misma muestra; no es una validación fuera de muestra.</p>
      <p>La unidad de análisis es el anfitrión, por lo que cada anfitrión aporta una fila, ya tenga uno o varios anuncios elegibles en esta muestra. Hay 5.769 anfitriones con un anuncio elegible (71,1 %; superhost en 27,7 %) y 2.341 con varios (28,9 %; superhost en 40,2 %). Un anfitrión clasificado con un anuncio elegible puede tener otros anuncios que quedaron fuera por los filtros. Para los portafolios con varios anuncios elegibles, capacidad y log-precio se resumen con medianas y el tipo de alojamiento con una proporción; la cantidad de anuncios también entra como predictor. Estas diferencias son descriptivas y no implican que tener más anuncios cause la condición superhost.</p>
      <table><thead><tr><th>Predictor</th><th>OR</th><th>IC 95 % OR</th><th>p</th><th>Interpretación breve</th></tr></thead><tbody>
      <tr><td>ln(1 + cantidad de anuncios)</td><td>1,397</td><td>[1,278; 1,528]</td><td>&lt; 0,001</td><td>Odds mayores por unidad de la variable transformada</td></tr>
      <tr><td>Capacidad mediana</td><td>0,958</td><td>[0,929; 0,987]</td><td>0,005</td><td>Odds 4,2 % menores por huésped adicional en la mediana</td></tr>
      <tr><td>Mediana de ln(precio)</td><td>1,248</td><td>[1,136; 1,371]</td><td>&lt; 0,001</td><td>Asociación positiva por unidad de la mediana de los log-precios</td></tr>
      <tr><td>Proporción de alojamientos completos</td><td>4,011</td><td>[3,439; 4,679]</td><td>&lt; 0,001</td><td>OR para cambio de 0 a 1; por 10 puntos porcentuales, OR ≈ 1,149</td></tr>
      </tbody></table>
      {tabla_csv('resultados_logistico_superhost.csv','Tabla completa de parámetros logísticos', [('termino','Término'),('coeficiente_log_odds','β log-odds'),('error_estandar','EE'),('valor_p','p'),('IC95_inferior_log_odds','IC 95 % inf.'),('IC95_superior_log_odds','IC 95 % sup.'),('odds_ratio','OR'),('IC95_inferior_OR','IC 95 % OR inf.'),('IC95_superior_OR','IC 95 % OR sup.')])}
      <p>Con el umbral ilustrativo 0,5, la sensibilidad fue 0,041 y la especificidad 0,972. El modelo identifica pocos anfitriones superhost con ese corte; su valor aquí es describir asociaciones y no establecer una regla operativa de clasificación.</p>
    </section>

    <section class="page">
      <h1>3. Resultados: modelos de reseñas</h1>
      <h2>Reseñas: Poisson y binomial negativa</h2>
      <p>En los 18.648 anuncios, el conteo de reseñas anuales tiene media 10,11, varianza 390,23 y 6.303 ceros. La razón varianza/media es 38,61. Poisson presenta dispersión Pearson/gl = 37,21 y predice aproximadamente 31 ceros; por tanto, no representa adecuadamente la variabilidad observada. Los errores agrupados por anfitrión no eliminan este problema.</p>
      <table><thead><tr><th>Modelo</th><th>n</th><th>AIC</th><th>BIC</th><th>Dispersión Pearson/gl</th><th>Ceros predichos (observados: 6.303)</th></tr></thead><tbody>
      <tr><td>Poisson</td><td>18.648</td><td>415.786</td><td>415.818</td><td>37,21</td><td>31</td></tr>
      <tr><td>NB2 base</td><td>18.648</td><td>112.677</td><td>112.717</td><td>1,32</td><td>6.081</td></tr>
      </tbody></table>
      {tabla_csv('coeficientes_modelos_conteo.csv','Coeficientes completos de Poisson y NB2 base', [('modelo','Modelo'),('termino','Término'),('coeficiente_log','β'),('error_estandar_agrupado','EE agrupado'),('valor_p','p'),('IC95_inferior_log','IC 95 % inf.'),('IC95_superior_log','IC 95 % sup.'),('IRR','IRR'),('IC95_inferior_IRR','IC 95 % IRR inf.'),('IC95_superior_IRR','IC 95 % IRR sup.')])}
      <p>NB2 mejora sustancialmente AIC/BIC frente a Poisson y reproduce mucho mejor la cantidad total de ceros. La evaluación ampliada se hizo sobre una muestra común de 18.641 anuncios, al excluir siete sin mínimo de noches válido.</p>
      <table><thead><tr><th>Modelo NB2, muestra común</th><th>AIC</th><th>BIC</th><th>Alpha</th><th>Dispersión Pearson/gl</th><th>Ceros observados</th><th>Ceros esperados</th><th>Déficit de ceros</th></tr></thead><tbody>
      <tr><td>Base</td><td>112.561</td><td>112.600</td><td>2,997</td><td>1,263</td><td>6.303</td><td>6.075</td><td>228</td></tr>
      <tr><td>Ubicación + mínimo de noches</td><td>107.543</td><td>107.738</td><td>2,193</td><td>1,351</td><td>6.303</td><td>5.932</td><td>371</td></tr>
      </tbody></table>
      <p>El NB2 ampliado predice unos 371 ceros menos que los 6.303 observados. Aunque mejora AIC/BIC y la calibración de las medias por deciles, su dispersión residual aumenta levemente y persiste la subestimación de ceros. La respuesta representa reseñas registradas, no reservas efectivas.</p>
      <p>La diferencia de ceros sugiere evaluar en una futura extensión modelos de inflación de ceros, como la binomial negativa inflada en ceros (ZINB), que combina un proceso para ceros adicionales con una distribución de conteo. Esta alternativa no se ajustó aquí y no se adopta automáticamente: requeriría una justificación sustantiva de ceros estructurales y una comparación diagnóstica formal (Cameron &amp; Trivedi, 2013).</p>
      {tabla_csv('coeficientes_nb2_ampliado.csv','Coeficientes completos de NB2 ampliado (incluye efectos de localidad)', [('termino','Término'),('coeficiente_log','β'),('error_estandar_agrupado','EE agrupado'),('valor_p','p'),('IC95_inferior_log','IC 95 % inf.'),('IC95_superior_log','IC 95 % sup.'),('IRR','IRR'),('IC95_inferior_IRR','IC 95 % IRR inf.'),('IC95_superior_IRR','IC 95 % IRR sup.')])}
      {figura_embebida('comparacion_calibracion_nb2.png','Figura 3. Calibración por deciles del NB2 base y ampliado. La línea diagonal representa igualdad entre media observada y predicha.')}
    </section>

    <section class="page">
      <h1>4. Discusión y evaluación</h1>
      <h2>Interpretación de los resultados</h2>
      <p>La asociación positiva entre capacidad y precio, y la diferencia entre alojamientos completos y habitaciones privadas, son coherentes con estudios sobre determinantes del precio de Airbnb que consideran atributos y tipo de anuncio (Toader et al., 2022). La comparación es cualitativa: el estudio de Toader y colegas analiza Cluj-Napoca con otra metodología y no permite transferir magnitudes a Bogotá. Al controlar por localidad, la diferencia estimada para habitaciones privadas se atenúa de −44,1 % a −37,7 % y el R² ajustado aumenta de 0,3158 a 0,3873. Esto sugiere que parte de la diferencia inicial se relaciona con la composición por localidad; permanecen posibles factores omitidos, como amenidades y calidad del anuncio.</p>
      <p>Para el conteo de reseñas, los resultados muestran por qué no basta con ajustar Poisson cuando la varianza supera ampliamente la media. La binomial negativa es una alternativa estándar para conteos sobredispersos (Cameron &amp; Trivedi, 2013). Biswas, Sengupta y Chatterjee (2020) también comparan modelos de conteo, incluida la binomial negativa, para estudiar reseñas de Airbnb en diez ciudades; la coincidencia es metodológica, aunque su muestra, periodo y definición del conteo no son idénticos. Agregar localidad y mínimo de noches mejora AIC/BIC y la calibración promedio; aun así, el NB2 ampliado predice 5.932 ceros frente a 6.303 observados, una diferencia de aproximadamente 371. Este residuo de ceros justifica explorar en otro análisis un modelo binomial negativo con inflación de ceros (ZINB), que representa por separado el proceso de ceros y el de conteos positivos; aquí no se estimó y no se afirma que vaya a resolverlo.</p>
      <p>La condición <em>superhost</em> se analiza a nivel del anfitrión para evitar repetir la respuesta en cada anuncio. Gunter (2018) encuentra en San Francisco y el área de la bahía que las calificaciones excelentes y la condición de proveedor comercial se relacionan con la condición superhost. Esto ofrece un contraste conceptual para nuestras asociaciones con el tamaño y composición del portafolio, pero los predictores y el contexto geográfico son distintos. La clasificación con umbral 0,5 tiene sensibilidad baja, por lo que no se recomienda describir el modelo como predictor operativo. Los OR son asociaciones condicionales y no representan cambios directos en probabilidad.</p>
      <h2>Diagnósticos</h2>
      <p>Para la regresión lineal, la heterocedasticidad y las desviaciones de normalidad aconsejan cautela en la inferencia clásica; los errores se agruparon por anfitrión para considerar la dependencia de anuncios del mismo host (Cameron &amp; Miller, 2015). Los VIF fueron 1,068 en el modelo lineal, de 1,02 a 1,63 en el logístico y de 1,24 a 1,46 en Poisson base; no se recalcularon para el NB2 ampliado. En la logística también se revisaron discriminación y Brier. Para los conteos se reportaron dispersión, ceros, AIC/BIC y calibración. Ningún indicador aislado valida un modelo: deben leerse en conjunto con la pregunta, la selección de muestra y los residuos (Mendoza Lozano, 2026; Roback &amp; Legler, 2021).</p>
      {figura_embebida('diagnosticos_binomial_negativa_resenas.png','Figura 4. Diagnósticos del NB2 base: residuos cuantílicos, gráfico Q-Q y calibración de medias y ceros por deciles.')}
    </section>

    <section class="page">
      <h1>5. Conclusiones y limitaciones</h1>
      <ol>
        <li><strong>Precio.</strong> Mayor capacidad se asocia con mayor precio anunciado y una habitación privada con menor precio que un alojamiento completo. Al incluir localidad, la asociación estimada de habitación privada se reduce en magnitud (de −44,1 % a −37,7 %) y el R² ajustado aumenta de 0,3158 a 0,3873. La sensibilidad muestra que la ubicación modifica la comparación, en línea con la relevancia de los atributos del anuncio descrita por Toader et al. (2022); aún se omiten amenidades y calidad específica.</li>
        <li><strong>Superhost.</strong> Algunas características resumidas del portafolio se asocian con la condición superhost, aunque la discriminación es modesta y la sensibilidad al umbral 0,5 baja. Este resultado ofrece un contraste contextual con los factores de anfitrión descritos por Gunter (2018), pero no respalda usar el modelo para clasificar decisiones reales.</li>
        <li><strong>Reseñas.</strong> Poisson simple es inadecuado por sobredispersión y exceso de ceros. NB2 mejora el ajuste, y añadir localidad y mínimo de noches reduce AIC/BIC; sin embargo, el modelo ampliado predice alrededor de 371 ceros menos que los observados. Esto coincide con la utilidad de la binomial negativa para conteos sobredispersos (Cameron &amp; Trivedi, 2013); la ZINB queda como posible extensión, no como solución ya demostrada.</li>
        <li><strong>Diagnósticos y sensibilidad.</strong> Los errores agrupados consideran la dependencia entre anuncios de un mismo anfitrión, pero no eliminan la heterocedasticidad, las desviaciones de normalidad ni la posible influencia de valores extremos. Este alcance es coherente con las recomendaciones de inferencia agrupada de Cameron y Miller (2015). La lista de precios extremos y una regresión robusta M deben analizarse en una extensión posterior.</li>
      </ol>
      <h2>Alcance</h2>
      <p>El análisis es observacional, transversal y limitado a anuncios de Bogotá en una captura de septiembre de 2026. Los coeficientes muestran asociaciones, no efectos causales ni resultados generalizables automáticamente a otros periodos o ciudades. Las características, el precio, la disponibilidad y las reseñas pueden estar relacionadas simultáneamente. La duración exacta de exposición de cada anuncio a reseñas durante el año no está medida de forma completa; por ello, el conteo anual puede favorecer anuncios activos durante más tiempo. La logística usa una fila por anfitrión; los modelos por anuncio permiten dependencia dentro del anfitrión mediante errores agrupados, pero la posible dependencia por ubicación no fue modelada con efectos agrupados.</p>
      <p>Como rutas de mejora se recomienda comprobar un modelo de dos partes para la presencia y cantidad de reseñas, estimar una regresión robusta tipo M como sensibilidad a valores extremos (Huber, 1981), y enriquecer el análisis con amenidades, calificaciones y tiempo de respuesta de los anfitriones. También conviene validar la estabilidad en otra captura temporal. El modelo ampliado se presenta como la mejor alternativa evaluada dentro de este análisis, no como especificación definitiva.</p>
      <p class="small">Todos los efectos se interpretan como asociaciones condicionadas a las variables incluidas. Los modelos no autorizan conclusiones causales.</p>
    </section>
    """

    referencias = """
    <section class="page">
      <h1>Referencias</h1>
      <ol class="refs">
        <li>Akaike, H. (1974). A new look at the statistical model identification. <em>IEEE Transactions on Automatic Control, 19</em>(6), 716–723. <a href="https://doi.org/10.1109/TAC.1974.1100705">https://doi.org/10.1109/TAC.1974.1100705</a></li>
        <li>Biswas, B., Sengupta, P., &amp; Chatterjee, D. (2020). Examining the determinants of the count of customer reviews in peer-to-peer home-sharing platforms using clustering and count regression techniques. <em>Decision Support Systems, 135</em>, 113324. <a href="https://doi.org/10.1016/j.dss.2020.113324">https://doi.org/10.1016/j.dss.2020.113324</a></li>
        <li>Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. <em>Monthly Weather Review, 78</em>(1), 1–3.</li>
        <li>Cameron, A. C., &amp; Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. <em>Journal of Human Resources, 50</em>(2), 317–372. <a href="https://doi.org/10.3368/jhr.50.2.317">https://doi.org/10.3368/jhr.50.2.317</a></li>
        <li>Cameron, A. C., &amp; Trivedi, P. K. (2013). <em>Regression analysis of count data</em> (2nd ed.). Cambridge University Press. <a href="https://www.cambridge.org/core/books/regression-analysis-of-count-data/2AB83B406C5798030F7C91ECC99B1BE4">Cambridge University Press</a>.</li>
        <li>Gunter, U. (2018). What makes an Airbnb host a superhost? Empirical evidence from San Francisco and the Bay Area. <em>Tourism Management, 64</em>, 26–37. <a href="https://doi.org/10.1016/j.tourman.2017.11.003">https://doi.org/10.1016/j.tourman.2017.11.003</a></li>
        <li>Hosmer, D. W., Lemeshow, S., &amp; Sturdivant, R. X. (2013). <em>Applied logistic regression</em> (3rd ed.). Wiley.</li>
        <li>Huber, P. J. (1981). <em>Robust statistics</em>. John Wiley &amp; Sons.</li>
        <li>Inside Airbnb. (2026). <em>Bogotá: detailed listings, September 14, 2026</em> [Data set]. <a href="https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz">https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz</a></li>
        <li>James, G., Witten, D., Hastie, T., &amp; Tibshirani, R. (2021). <em>An introduction to statistical learning: With applications in R</em> (2nd ed.). Springer. <a href="https://doi.org/10.1007/978-1-0716-1418-1">https://doi.org/10.1007/978-1-0716-1418-1</a></li>
        <li>McCullagh, P., &amp; Nelder, J. A. (1989). <em>Generalized linear models</em> (2nd ed.). Chapman &amp; Hall.</li>
        <li>McFadden, D. (1974). Conditional logit analysis of qualitative choice behavior. In P. Zarembka (Ed.), <em>Frontiers in econometrics</em> (pp. 105–142). Academic Press.</li>
        <li>Mendoza Lozano, F. A. (2026). <em>Otros modelos de regresión</em> [Lectura fundamental de la Unidad 4]. Institución Universitaria Politécnico Grancolombiano.</li>
        <li>Roback, P., &amp; Legler, J. (2021). <em>Beyond multiple linear regression: Applied generalized linear models and multilevel models in R</em>. CRC Press.</li>
        <li>Toader, V., Negrușa, A. L., Bode, O. R., &amp; Rus, R. V. (2022). Analysis of price determinants in the case of Airbnb listings. <em>Economic Research-Ekonomska Istraživanja, 35</em>(1), 2493–2509. <a href="https://doi.org/10.1080/1331677X.2021.1962380">https://doi.org/10.1080/1331677X.2021.1962380</a></li>
      </ol>
    </section>
    """

    codigo = ""
    if con_codigo:
        codigo = f"""
        <section class="page code-appendix">
          <h1>Anexo. Código reproducible</h1>
          <p>Los siguientes scripts, con comentarios en español, documentan la preparación de datos, estimación y diagnósticos. El archivo <code>requirements.txt</code> registra las dependencias. Los datos originales se obtienen desde Inside Airbnb y no se incluyen en el repositorio; los resultados derivados se generan localmente.</p>
          <p>Repositorio: <a href="https://github.com/JulianOrtiz84/unidad3-airbnb-bogota">https://github.com/JulianOrtiz84/unidad3-airbnb-bogota</a></p>
          {anexo_codigo()}
        </section>
        """

    css = """
    :root{--navy:#172b4d;--blue:#245b8f;--pale:#edf3f8;--line:#cbd5df;--ink:#243244;--gray:#5b6775}
    *{box-sizing:border-box}body{margin:0;background:#eef2f5;color:var(--ink);font:15px/1.62 Arial,Helvetica,sans-serif}
    main{max-width:980px;margin:28px auto;background:white;padding:52px 68px;box-shadow:0 2px 18px #1c2d3d20}
    h1,h2,h3{color:var(--navy);line-height:1.25}h1{font-size:26px;margin:0 0 18px;border-bottom:2px solid var(--line);padding-bottom:10px}h2{font-size:19px;margin:24px 0 8px}p{margin:10px 0}li{margin:6px 0}
    .cover{min-height:900px;display:flex;flex-direction:column;justify-content:center}.institution{font-weight:700;color:var(--navy);font-size:17px}.program{color:var(--gray)}.rule{height:4px;background:var(--blue);width:100%;margin:22px 0}.cover h1{font-size:34px;border:0;max-width:720px}.subtitle{font-size:20px;color:var(--blue)}.status{display:inline-block;background:var(--pale);padding:8px 12px;border-left:4px solid var(--blue);margin:28px 0}.authors{columns:2;padding-left:20px}.cover-note{margin-top:35px}.repo{font-size:13px;color:var(--gray)}
    table{width:100%;border-collapse:collapse;margin:16px 0;font-size:13px}th{background:var(--navy);color:white;text-align:left;padding:9px}td{border-bottom:1px solid var(--line);padding:8px;vertical-align:top}tr:nth-child(even) td{background:#f7f9fb}
    figure{margin:20px auto;text-align:center}figure img{max-width:100%;height:auto;border:1px solid #e1e6eb}figcaption{font-size:12px;color:var(--gray);margin-top:6px}.formula{background:var(--pale);padding:12px 16px;font-family:Georgia,serif;text-align:center;border-left:3px solid var(--blue)}.small{font-size:12px;color:var(--gray)}.refs{padding-left:24px}.refs li{padding-left:4px;margin-bottom:12px;overflow-wrap:anywhere}
    .code-appendix details{margin:12px 0;border:1px solid var(--line);border-radius:4px}.code-appendix summary{padding:10px;background:var(--pale);font-weight:700;cursor:pointer}.code-appendix pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f7f8fa;padding:14px;margin:0;font:10px/1.35 Consolas,monospace}.code-appendix code{font-family:Consolas,monospace}
    .result-table{margin:14px 0;border:1px solid var(--line);border-radius:4px}.result-table summary{padding:9px;background:var(--pale);font-weight:700;cursor:pointer}.table-scroll{overflow-x:auto;padding:0 8px}.result-table table{font-size:11px}.result-table td,.result-table th{white-space:nowrap}
    a{color:#145e9b}.page{margin-bottom:60px}
    @media print{@page{size:A4;margin:18mm}body{background:white;font-size:11pt}main{max-width:none;margin:0;padding:0;box-shadow:none}.page{break-before:page;page-break-before:always;margin:0}.cover{break-before:auto;page-break-before:auto;min-height:250mm}a{color:inherit;text-decoration:none}.code-appendix details{break-inside:avoid}.code-appendix details[open] pre{display:block}figure{break-inside:avoid}h1,h2{break-after:avoid}}
    """
    title = "Informe grupal Unidad 4 · Airbnb Bogotá"
    note = "Con código Python" if con_codigo else "Sin código"
    return (
        "<!doctype html><html lang='es'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{title} — {note}</title><style>{css}</style></head><body><main>"
        + portada + resumen + introduccion + metodologia + resultados + referencias + codigo
        + "</main></body></html>"
    )


def main() -> None:
    """Genera los dos informes autónomos dentro de la carpeta de entregables."""
    INFORMES.mkdir(parents=True, exist_ok=True)
    sin_codigo = INFORMES / "U4_Informe_Grupo_Airbnb_sin_codigo.html"
    con_codigo = INFORMES / "U4_Informe_Grupo_Airbnb_con_codigo.html"
    # Limpia espacios al final de línea para mantener HTML legible y diffs limpios.
    contenido_sin_codigo = "\n".join(
        linea.rstrip() for linea in html_informe(False).splitlines()
    ) + "\n"
    contenido_con_codigo = "\n".join(
        linea.rstrip() for linea in html_informe(True).splitlines()
    ) + "\n"
    sin_codigo.write_text(contenido_sin_codigo, encoding="utf-8")
    con_codigo.write_text(contenido_con_codigo, encoding="utf-8")
    print("Informes HTML generados:")
    print("-", sin_codigo)
    print("-", con_codigo)
    print("Las figuras están incrustadas y ambos archivos se pueden abrir en un navegador.")


if __name__ == "__main__":
    main()
