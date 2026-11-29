"""Genera un manual PDF reproducible para el análisis de Airbnb en Bogotá."""

from pathlib import Path
import sys

# En el equipo de trabajo, reutiliza las bibliotecas PDF incluidas con Codex.
# Al clonar el repositorio, la dependencia se instala con requirements.txt.
RUNTIME = Path(r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\Lib\site-packages")
if RUNTIME.is_dir():
    # Carga Pillow del Python local antes de añadir paquetes del runtime Codex,
    # porque sus extensiones binarias pueden pertenecer a otra versión Python.
    try:
        import PIL.Image  # noqa: F401
    except ImportError:
        pass
    sys.path.insert(0, str(RUNTIME))

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageBreak, PageTemplate, Paragraph, Preformatted,
    Spacer, Table, TableStyle,
)


NAVY = colors.HexColor("#17324D")
BLUE = colors.HexColor("#246A8D")
PALE = colors.HexColor("#F2F6F9")
INK = colors.HexColor("#263443")
MUTED = colors.HexColor("#5B6B7B")


def main() -> None:
    proyecto = Path(__file__).resolve().parent.parent
    destino = proyecto / "output" / "pdf" / "Manual_Python_Analisis_Airbnb_Bogota.pdf"
    destino.parent.mkdir(parents=True, exist_ok=True)

    regular = Path(r"C:\Windows\Fonts\arial.ttf")
    bold = Path(r"C:\Windows\Fonts\arialbd.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("ArialLocal", str(regular)))
        pdfmetrics.registerFont(TTFont("ArialLocal-Bold", str(bold)))
        font, font_bold = "ArialLocal", "ArialLocal-Bold"
    else:
        font, font_bold = "Helvetica", "Helvetica-Bold"

    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("titlex", parent=base["Title"], fontName=font_bold, fontSize=23, leading=29, textColor=NAVY, alignment=1, spaceAfter=12),
        "sub": ParagraphStyle("subx", parent=base["Normal"], fontName=font, fontSize=11, leading=16, textColor=MUTED, alignment=1, spaceAfter=8),
        "h1": ParagraphStyle("h1x", parent=base["Heading1"], fontName=font_bold, fontSize=17, leading=21, textColor=NAVY, spaceAfter=9),
        "h2": ParagraphStyle("h2x", parent=base["Heading2"], fontName=font_bold, fontSize=11.5, leading=14, textColor=BLUE, spaceBefore=7, spaceAfter=4),
        "body": ParagraphStyle("bodyx", parent=base["BodyText"], fontName=font, fontSize=9.1, leading=13, textColor=INK, spaceAfter=6),
        "small": ParagraphStyle("smallx", parent=base["BodyText"], fontName=font, fontSize=7.8, leading=10.5, textColor=MUTED, spaceAfter=4),
        "code": ParagraphStyle("codex", fontName="Courier", fontSize=7.6, leading=9.5, backColor=PALE, borderColor=colors.HexColor("#D9E2EA"), borderWidth=.5, borderPadding=6, textColor=INK, spaceBefore=3, spaceAfter=7),
    }
    doc = BaseDocTemplate(str(destino), pagesize=A4, leftMargin=19*mm, rightMargin=19*mm,
                          topMargin=18*mm, bottomMargin=21*mm,
                          title="Manual de análisis Airbnb Bogotá en Python")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="body")

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#D9E2EA"))
        canvas.line(19*mm, 15*mm, A4[0]-19*mm, 15*mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(19*mm, 10*mm, "Guía de análisis de regresión en Python | Unidad 3")
        canvas.drawRightString(A4[0]-19*mm, 10*mm, f"Página {document.page}")
        canvas.restoreState()

    doc.addPageTemplates([PageTemplate(id="pages", frames=frame, onPage=footer)])

    def p(text, style="body"):
        return Paragraph(text, styles[style])

    def c(text):
        return Preformatted(text.strip("\n"), styles["code"], maxLineLength=100)

    story = [Spacer(1, 25*mm), p("MANUAL PASO A PASO", "sub"),
             p("Análisis de precios de Airbnb en Bogotá con Python", "title"),
             p("Regresión lineal múltiple, interpretación y evaluación de supuestos", "sub"),
             Spacer(1, 12*mm), p("Maestría en Analítica de Datos", "sub"),
             p("Institución Universitaria Politécnico Grancolombiano · Inferencia y Regresión", "sub"),
             Spacer(1, 12*mm),
             p("<b>Pregunta:</b> ¿Cómo se relacionan la capacidad del alojamiento y el tipo de espacio con el precio anunciado por noche en Bogotá?"),
             p("Esta guía explica cómo repetir el análisis desde la descarga de los microdatos hasta la obtención de los resultados y el informe HTML. El código completo y comentado se encuentra en la carpeta scripts/.", "body"),
             PageBreak(),
             p("1. Preparar y revisar los datos", "h1"),
             p("Instala Python y las bibliotecas incluidas en requirements.txt. Desde PowerShell, ubicado en la raíz del proyecto, ejecuta:", "body"),
             c("python -m pip install -r requirements.txt"),
             p("Descarga el archivo detallado listings.csv.gz de Bogotá para la captura del 14 de septiembre de 2026 y guárdalo en data/raw/. Inside Airbnb publica el archivo en: https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz. El CSV comprimido se puede leer directamente.", "body"),
             p("Cada fila corresponde a un anuncio. El archivo original y los datos procesados permanecen localmente y están excluidos del repositorio.", "body"),
             p("Revisión inicial - scripts/01_revision_base.py", "h2"),
             p("Este paso cuenta filas y columnas, confirma las variables price, accommodates y room_type, revisa faltantes y formatos y muestra precios altos. No filtra ni elimina datos.", "body"),
             c("python scripts/01_revision_base.py\n# Pega la ruta de listings.csv.gz cuando se solicite"),
             p("La captura revisada tiene 19.505 filas. Un precio extremo debe verificarse; su tamaño, por sí solo, no demuestra un error de digitación.", "body"),
             PageBreak(),
             p("2. Limpiar y definir los registros analizados", "h1"),
             p("El script 02_preparacion_datos.py elimina del texto el símbolo de moneda y separadores de miles y convierte el precio y la capacidad a números. Un texto que no pueda convertirse queda como dato faltante.", "body"),
             c("texto = serie.astype(\"string\").str.strip()\ntexto = texto.str.replace(r\"[$,]\", \"\", regex=True)\nprecio_num = pd.to_numeric(texto, errors=\"coerce\")"),
             p("Criterios: precio disponible, numérico y positivo; capacidad numérica y positiva; y tipo alojamiento completo o habitación privada. Se excluyen hoteles y habitaciones compartidas porque no forman parte de la pregunta.", "body"),
             p("Quedan 18.648 anuncios: 13.655 alojamientos completos y 4.993 habitaciones privadas. Los 711 precios faltantes o no convertibles no se utilizan. No se tomó una muestra aleatoria: se incluyeron todos los registros de la captura que cumplen los filtros. Los extremos se mantienen porque la revisión no confirmó que fueran errores.", "body"),
             p("Transformación de la respuesta", "h2"),
             p("El precio es positivo, así que se puede calcular su logaritmo natural. La transformación reduce la asimetría y permite traducir coeficientes a cambios porcentuales. No garantiza que los supuestos se cumplan.", "body"),
             c("modelo[\"log_price\"] = np.log(modelo[\"price_num\"])"),
             PageBreak(),
             p("3. Especificar y estimar la regresión", "h1"),
             p("El script 03_regresion_lineal.py compara el modelo de precio original con el modelo principal de log-precio. Su ecuación es:", "body"),
             c("ln(precio_i) = beta0 + beta1 capacidad_i\n              + beta2 habitacion_privada_i + error_i"),
             p("Alojamiento completo es la categoría de referencia. beta1 compara anuncios con un huésped adicional, manteniendo el tipo fijo. beta2 compara habitaciones privadas y alojamientos completos de igual capacidad.", "body"),
             c("formula = \"log_price ~ accommodates_num + C(room_type, Treatment(reference=\\\"Entire home/apt\\\"))\"\nmodelo = smf.ols(formula=formula, data=datos).fit()"),
             p("El R² ajustado del modelo logarítmico es 0,3158. Describe el ajuste a la variación del logaritmo del precio en estos datos y con estos predictores; no es porcentaje de precios individuales correctamente explicados ni evidencia causal.", "body"),
             p("Resultados con errores estándar agrupados por anfitrión", "h2")]

    tabla = [
        ["Término", "Coeficiente", "EE", "p", "IC 95 %"],
        ["Intercepto", "11,8026", "0,0207", "< 0,001", "[11,7621; 11,8431]"],
        ["Capacidad", "0,1144", "0,0046", "< 0,001", "[0,1055; 0,1234]"],
        ["Habitación privada", "-0,5821", "0,0227", "< 0,001", "[-0,6266; -0,5375]"],
    ]
    t = Table(tabla, colWidths=[37*mm, 26*mm, 19*mm, 19*mm, 49*mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,-1),"Helvetica"),("FONTSIZE",(0,0),(-1,-1),7.3),
        ("GRID",(0,0),(-1,-1),.35,colors.HexColor("#D9E2EA")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),5),
        ("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),6),
        ("BOTTOMPADDING",(0,0),(-1,-1),6),
    ]))
    story += [t, Spacer(1, 3*mm),
              p("El intercepto se incluye por completitud; capacidad cero no corresponde a un anuncio válido de este conjunto.", "small"),
              PageBreak(),
              p("4. Interpretar los resultados", "h1"),
              p("En el modelo con logaritmo de la respuesta, el cambio porcentual es 100 x [exp(coeficiente) - 1]. Así se obtienen estas interpretaciones:", "body"),
              p("<b>Capacidad:</b> cada huésped adicional se asocia con aproximadamente 12,1 % más en el precio anunciado (IC 95 %: 11,1 % a 13,1 %), manteniendo constante el tipo.", "body"),
              p("<b>Habitación privada:</b> a igual capacidad, se asocia con aproximadamente 44,1 % menos que un alojamiento completo (IC 95 %: -46,6 % a -41,6 %). Ambos p-valores son menores que 0,001.", "body"),
              p("Los resultados describen asociaciones observadas, no efectos causales.", "body"),
              p("Por qué agrupar por anfitrión", "h2"),
              p("Varios anuncios del mismo anfitrión pueden compartir características no observadas. La agrupación ajusta la incertidumbre de coeficientes para posibles correlaciones dentro de anfitrión; no cambia los coeficientes ni el R².", "body"),
              c("resultado = modelo.get_robustcov_results(\n    cov_type=\"cluster\",\n    groups=datos[\"host_id\"].astype(str),\n    use_correction=True,\n)"),
              p("La agrupación no demuestra independencia entre anfitriones ni repara una especificación incompleta. La referencia metodológica para este ajuste es Cameron y Miller (2015).", "body"),
              PageBreak(),
              p("5. Evaluar los supuestos", "h1"),
              p("El script 04_diagnosticos_supuestos.py combina gráficos con pruebas. Las pruebas deben interpretarse con el tamaño de los datos y los gráficos, no de forma aislada.", "body")]
    supuestos = [
        ["Aspecto", "Resultado", "Lectura"],
        ["Normalidad", "Jarque-Bera = 187.024,6; p < 0,001", "Colas alejadas en el gráfico Q-Q"],
        ["Varianza", "Breusch-Pagan/Koenker = 93,65; p < 0,001", "Señal de heterocedasticidad"],
        ["Multicolinealidad", "VIF = 1,068", "No señala un problema importante"],
        ["Independencia", "69,06 % con anfitrión repetido", "Posible dependencia, no prueba formal"],
    ]
    t = Table(supuestos, colWidths=[31*mm, 62*mm, 57*mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,-1),"Helvetica"),("FONTSIZE",(0,0),(-1,-1),7.2),
        ("LEADING",(0,0),(-1,-1),9),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#D9E2EA")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    story += [Spacer(1, 3*mm), t,
              p("Jarque-Bera evalúa si los residuos se apartan de la normalidad. Breusch-Pagan/Koenker evalúa si la varianza residual cambia. El VIF evalúa cuánto se asocian linealmente los predictores.", "body"),
              p("La repetición de anfitriones alerta de posible dependencia. La agrupación por anfitrión ajusta la incertidumbre ante esta estructura, pero no es una prueba formal de independencia.", "body"),
              PageBreak(),
              p("6. Alternativas y límites", "h1"),
              p("Heterocedasticidad", "h2"),
              p("La transformación logarítmica no eliminó la varianza desigual. Se compararon errores estándar clásicos, HC3 y agrupados por anfitrión. HC3 hace más robusta la inferencia ante heterocedasticidad (MacKinnon & White, 1985); la agrupación atiende además posibles correlaciones dentro de anfitrión (Cameron & Miller, 2015). Estos ajustes cambian errores e intervalos, no coeficientes ni R².", "body"),
              p("Normalidad e influencia", "h2"),
              p("La muestra grande permite aproximaciones asintóticas, pero los residuos extremos requieren cautela. Como trabajo futuro puede remuestrearse por anfitrión. La distancia de Cook prioriza casos para revisión; la regla 4/n no es una orden de eliminación. Solo se eliminaría un registro con evidencia comprobable de invalidez y criterio documentado.", "body"),
              p("Multicolinealidad", "h2"),
              p("El VIF de 1,068 no muestra problema importante entre los dos predictores. Si se amplía el modelo, se vuelve a revisar.", "body"),
              p("Comparación con literatura", "h2"),
              p("Toader et al. (2022) estudiaron determinantes del precio de Airbnb, incluidas características de anuncios, involucramiento del anfitrión, reputación, ubicación y políticas. El trabajo señala que características e involucramiento se relacionan con el precio. Sirve como antecedente, aunque utilizó ecuaciones estructurales y otra población; sus tamaños de efecto no se comparan directamente con esta regresión para Bogotá.", "body"),
              p("El modelo actual no incluye ubicación, servicios ni reputación; es observacional, de una ciudad y una captura. R² ajustado 0,3158 es un ajuste moderado en esta especificación, no evidencia de causalidad.", "body"),
              PageBreak(),
              p("7. Ejecutar el flujo y publicar", "h1"),
              p("Coloca listings.csv.gz en data/raw/, instala requirements.txt y desde la raíz ejecuta:", "body"),
              c("python scripts/08_ejecutar_pipeline.py"),
              p("El flujo realiza estas etapas:", "body"),
              p("01: inspección inicial. 02: limpieza y filtros. 03: modelos y resultados. 04: diagnósticos y gráficos. 05: comparación de errores estándar. 06: gráfico de coeficientes. 07: informe completo en HTML. 09: este manual PDF. 10: resumen HTML del foro, organizado punto por punto.", "body"),
              p("Entregables: informes/U3_Aporte_Foro_Airbnb_Bogota.html; informes/U3_Resumen_Foro_Punto_por_Punto.html; output/pdf/Manual_Python_Analisis_Airbnb_Bogota.pdf; figuras/; código comentado en scripts/. La base original y la base procesada se excluyen de Git.", "body"),
              p("Si Windows impide escribir en data/processed/, permite acceso de escritura a Python en la carpeta del proyecto o mueve el proyecto a una ubicación con permiso. No alteres los filtros para resolver un problema de permisos.", "body"),
              p("Referencias", "h2"),
              p("Cameron, A. C., &amp; Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. <i>Journal of Human Resources, 50</i>(2), 317-372. https://doi.org/10.3368/jhr.50.2.317", "small"),
              p("MacKinnon, J. G., &amp; White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. <i>Journal of Econometrics, 29</i>(3), 305-325. https://doi.org/10.1016/0304-4076(85)90158-7", "small"),
              p("Inside Airbnb. (2026). Bogotá, detailed listings, September 14, 2026 [Data set]. https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz", "small"),
              p("Toader, V., Negrușa, A. L., Bode, O. R., &amp; Rus, R. V. (2022). Analysis of price determinants in the case of Airbnb listings. <i>Economic Research-Ekonomska Istraživanja, 35</i>(1), 2493-2509. https://doi.org/10.1080/1331677X.2021.1962380", "small")]

    doc.build(story)
    print(f"Manual PDF generado: {destino}")


if __name__ == "__main__":
    main()
