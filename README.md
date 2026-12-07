# Airbnb Bogotá: análisis de precios, anfitriones y reseñas

Proyecto académico de Inferencia y Regresión, Maestría en Analítica de Datos. Integra el análisis de precio anunciado de la Unidad 3 con modelos logísticos y de conteo de la Unidad 4. El código utiliza Python y está organizado en scripts reproducibles.

## Preguntas del análisis

- ¿Cómo se relacionan la capacidad y el tipo de alojamiento con el precio anunciado por noche?
- ¿Qué características resumidas del portafolio se asocian con que un anfitrión figure como *superhost*?
- ¿Cómo se relacionan el tipo de alojamiento, la capacidad, el precio, la ubicación y el mínimo de noches con el número de reseñas de los últimos 12 meses?

Los modelos describen asociaciones en una captura transversal de anuncios de Bogotá. No identifican efectos causales.

## Datos y privacidad

La fuente es la captura de Bogotá de Inside Airbnb del 14 de septiembre de 2026. Descarga `listings.csv.gz` desde [Inside Airbnb](https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz) y guárdalo en `data/raw/`. También se puede proporcionar al script una ruta local al archivo.

Los microdatos originales y los archivos procesados permanecen en el equipo local y están excluidos del repositorio mediante `.gitignore`. En Git solo se conservan los archivos README que explican esas carpetas.

## Preparar el entorno

Desde la carpeta raíz del proyecto, instala las dependencias:

```powershell
python -m pip install -r requirements.txt
```

Para ejecutar el análisis lineal completo de la Unidad 3:

```powershell
python scripts/08_ejecutar_pipeline.py
```

El flujo revisa y prepara los datos, estima la regresión lineal, evalúa diagnósticos, compara errores estándar y genera los informes y el manual de la Unidad 3. Los scripts `01` a `10` también se pueden ejecutar individualmente; sus etapas y salidas están descritas en el propio código y en el manual.

## Modelos de la Unidad 4

Con la captura disponible en `data/raw/`, ejecuta los scripts en este orden para regenerar las tablas, figuras e informes:

```powershell
python scripts/11_preparacion_datos_unidad4.py
python scripts/12_modelo_logistico_superhost.py
python scripts/13_modelo_poisson_resenas.py
python scripts/14_comparar_poisson_binomial_negativa.py
python scripts/15_diagnosticos_binomial_negativa.py
python scripts/16_comparar_nb2_ubicacion_estancia.py
python scripts/18_comparar_precio_con_ubicacion.py
python scripts/17_generar_informes_unidad4.py
```

El primer script solicita la ruta de `listings.csv.gz` o `listings.csv`; se puede presionar Enter si el archivo comprimido está en `data/raw/`. Las tablas intermedias y resultados se escriben en `data/processed/`, carpeta ignorada por Git. Las figuras finales se guardan en `figuras/`.

La unidad de análisis depende del modelo: cada anuncio aporta una fila a los modelos de precio y reseñas; la regresión logística usa una fila por anfitrión. Su predictor de precio es la mediana de los logaritmos de precio de sus anuncios elegibles, es decir, `median(log(price))`.

## Resultados principales

- **Precio:** en el modelo principal (n = 18.648), R² ajustado = 0,3158. Un huésped adicional de capacidad se asocia con un precio estimado 12,1 % mayor; una habitación privada, con un precio 44,1 % menor que un alojamiento completo, manteniendo constante la capacidad. Como análisis de sensibilidad, al añadir controles por las 20 localidades el R² ajustado sube a 0,3873; la asociación de habitación privada cambia a −37,7 % y la de capacidad a +13,1 %. Ambos modelos usan la misma muestra y errores estándar agrupados por anfitrión. Los resultados describen asociaciones.
- **Superhost:** n = 8.110 anfitriones; prevalencia = 31,3 %, AUC = 0,666 y Brier = 0,200. El Brier de referencia que predice la prevalencia a todos es 0,215. La comparación es dentro de la muestra y el desempeño es modesto.
- **Reseñas:** `number_of_reviews_ltm` cuenta reseñas registradas en los 12 meses previos a la captura; no mide reservas. Poisson presenta dispersión Pearson/gl = 37,21. NB2 mejora el ajuste relativo. En la comparación ampliada, hecha sobre 18.641 anuncios, añadir ubicación y mínimo de noches reduce AIC de 112.561 a 107.543, pero el modelo predice cerca de 371 ceros menos que los 6.303 observados. ZINB se plantea como una extensión posible; no se estimó.

Los diagnósticos, intervalos de confianza, errores estándar, valores p y tablas completas están en los informes HTML. El VIF se calculó para el modelo lineal principal, el logístico y el Poisson base; no se calculó para los modelos ampliados de precio ni NB2.

La preparación exporta los 20 precios más altos para inspección; no se eliminaron anuncios por ser extremos ni se estimó una regresión robusta tipo M de Huber. Esta comparación queda como posible análisis complementario. Amenidades, calificaciones y tiempos de respuesta tampoco se incorporaron a los modelos actuales.

## Informes y material

- [Informe de Unidad 4 sin código](informes/U4_Informe_Grupo_Airbnb_sin_codigo.html)
- [Informe de Unidad 4 con código Python](informes/U4_Informe_Grupo_Airbnb_con_codigo.html)
- [Manual de análisis en HTML](informes/Manual_Python_Analisis_Airbnb_Bogota.html)
- [Manual de análisis en PDF](output/pdf/Manual_Python_Analisis_Airbnb_Bogota.pdf)
- [Resumen del foro de Unidad 3](informes/U3_Resumen_Foro_Punto_por_Punto.html)
- [Código fuente y figuras](scripts/)

Los informes de la Unidad 4 se regeneran con `scripts/17_generar_informes_unidad4.py` después de ejecutar los análisis. Ambos HTML contienen las figuras incrustadas; el informe con código incluye los scripts analíticos en un anexo.

## Referencias principales

Biswas, B., Sengupta, P., & Chatterjee, D. (2020). Examining the determinants of the count of customer reviews in peer-to-peer home-sharing platforms using clustering and count regression techniques. *Decision Support Systems, 135*, 113324. https://doi.org/10.1016/j.dss.2020.113324

Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. *Journal of Human Resources, 50*(2), 317–372. https://doi.org/10.3368/jhr.50.2.317

Cameron, A. C., & Trivedi, P. K. (2013). *Regression analysis of count data* (2nd ed.). Cambridge University Press.

Gunter, U. (2018). What makes an Airbnb host a superhost? Empirical evidence from San Francisco and the Bay Area. *Tourism Management, 64*, 26–37. https://doi.org/10.1016/j.tourman.2017.11.003

Mendoza Lozano, F. A. (2026). *Otros modelos de regresión* [Lectura fundamental de la Unidad 4]. Institución Universitaria Politécnico Grancolombiano.

Toader, V., Negrușa, A. L., Bode, O. R., & Rus, R. V. (2022). Analysis of price determinants in the case of Airbnb listings. *Economic Research-Ekonomska Istraživanja, 35*(1), 2493–2509. https://doi.org/10.1080/1331677X.2021.1962380
