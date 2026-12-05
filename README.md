# Regresión lineal múltiple: anuncios de Airbnb en Bogotá

Proyecto académico para estudiar la asociación entre capacidad, tipo de alojamiento y precio anunciado por noche en Bogotá. El trabajo usa microdatos de anuncios de Inside Airbnb y Python.

## Pregunta

¿Cómo se relacionan la capacidad del alojamiento y el tipo de espacio con el precio anunciado por noche en Bogotá?

## Datos

Se usa la captura de Bogotá del **14 de septiembre de 2026**. Cada registro corresponde a un anuncio. Se requiere el archivo detallado `listings.csv.gz`, disponible en [Inside Airbnb - Bogotá, 14 de septiembre de 2026](https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz). Guárdalo en `data/raw/`.

El archivo original y los archivos de datos procesados están excluidos de Git. Descárgalos localmente para reproducir el análisis; no se incluye la base en este proyecto.

## Preparación

Desde la carpeta raíz del proyecto, instalar los paquetes:

```powershell
python -m pip install -r requirements.txt
```

La estructura esperada es:

```text
unidad3_airbnb_bogota/
  data/raw/listings.csv.gz
  data/processed/       # se crea durante el análisis; ignorada por Git
  figuras/
  informes/
  output/pdf/
  scripts/
```

## Ejecutar el análisis completo

Con `listings.csv.gz` dentro de `data/raw/`, ejecutar:

```powershell
python scripts/08_ejecutar_pipeline.py
```

El flujo revisa y prepara la base, estima la regresión, evalúa supuestos, compara errores estándar, crea las figuras y genera el informe HTML y el manual PDF. También puede ejecutarse cada etapa por separado:

1. `01_revision_base.py`: dimensiones, campos, formatos y revisión inicial.
2. `02_preparacion_datos.py`: limpieza del precio, filtros documentados y logaritmo del precio.
3. `03_regresion_lineal.py`: modelos con precio original y log-precio; errores clásicos y HC3.
4. `04_diagnosticos_supuestos.py`: residuos, normalidad, heterocedasticidad, VIF, Cook y repetición por anfitrión.
5. `05_comparar_errores_estandar.py`: errores clásicos, HC3 y agrupados por anfitrión.
6. `06_grafico_resultados_foro.py`: gráfico de coeficientes e intervalos de confianza.
7. `07_generar_informe_foro.py`: informe HTML con imágenes incrustadas.
8. `09_generar_manual_pdf.py`: manual en PDF.
9. `10_generar_resumen_foro.py`: resumen breve organizado según los cinco requisitos del punto 3.

## Resultados del análisis actual

- Anuncios analizados: **18.648** (13.655 alojamientos completos y 4.993 habitaciones privadas).
- Modelo: `log_price ~ accommodates_num + room_type`.
- R² ajustado: **0,3158**.
- Capacidad: asociación estimada de aproximadamente **+12,1 %** por huésped adicional (IC 95 % agrupado por anfitrión: +11,1 % a +13,1 %; p < 0,001).
- Habitación privada frente a alojamiento completo, a igual capacidad: aproximadamente **−44,1 %** (IC 95 %: −46,6 % a −41,6 %; p < 0,001).
- Heterocedasticidad y desviaciones de normalidad detectadas; VIF de 1,068; posible agrupación dentro de anfitriones. Por ello se reportan errores estándar agrupados por anfitrión.

Los coeficientes describen asociaciones en los anuncios analizados; no identifican efectos causales. Los precios extremos no se eliminan automáticamente: solo se excluirían con evidencia verificable de que sean datos inválidos.

## Entregables

- Informe para adjuntar al foro: `informes/U3_Aporte_Foro_Airbnb_Bogota.html` (autónomo, con gráficos incrustados).
- Resumen punto por punto para el foro: `informes/U3_Resumen_Foro_Punto_por_Punto.html` (autónomo, con gráficos incrustados).
- Manual de ejecución: `output/pdf/Manual_Python_Analisis_Airbnb_Bogota.pdf`.
- Gráficos: `figuras/`.
- Scripts reproducibles y comentados: `scripts/`.

## Unidad 4: preparación de modelos adicionales

Las propuestas de regresión logística y de Poisson se documentan por separado. La preparación conserva el mismo universo analítico de la Unidad 3: anuncios con precio positivo y capacidad válida, clasificados como alojamientos completos o habitaciones privadas. No se eliminan anuncios por tener precios o conteos extremos.

El script `scripts/11_preparacion_datos_unidad4.py` genera dos bases de trabajo:

- `data/processed/datos_logistico_superhost_anfitrion.csv`: una fila por anfitrión. La respuesta es la condición `superhost`; los predictores resumen el portafolio del anfitrión mediante cantidad de anuncios, capacidad mediana, precio mediano en logaritmo y proporción de alojamientos completos.
- `data/processed/datos_poisson_resenas_anuncio.csv`: una fila por anuncio. La respuesta principal es el conteo de reseñas de los últimos 12 meses; también conserva el conteo de los últimos 30 días para análisis de sensibilidad. `host_id` se conserva para considerar la posible dependencia entre anuncios del mismo anfitrión.

Para reproducir la preparación desde la carpeta raíz del proyecto:

```powershell
python scripts/11_preparacion_datos_unidad4.py
```

Cuando el programa lo solicite, se puede indicar la ruta local de `listings.csv.gz` o `listings.csv`, la carpeta que contiene el archivo, o presionar Enter si `data/raw/listings.csv.gz` ya está en el proyecto. El archivo original y las bases procesadas están excluidos del repositorio. La preparación informa el número de anfitriones y anuncios, los ceros y la razón varianza/media de los conteos. Esta última es una alerta descriptiva para revisar la sobredispersión; por sí sola no determina qué modelo debe usarse. La estimación y los diagnósticos de los modelos se documentarán en etapas posteriores.

En la captura analizada, la preparación produjo 8.110 anfitriones y 18.648 anuncios. Para las reseñas de 12 meses, la varianza fue 38,6 veces la media; para las de 30 días, 4,6 veces. Estos valores son diagnósticos iniciales de los conteos, no resultados de modelos ajustados.

La especificación de los modelos se apoya primero en la lectura fundamental de la Unidad 4 y se complementa con bibliografía metodológica sobre modelos lineales generalizados.

La estimación logística está implementada en `scripts/12_modelo_logistico_superhost.py`. El modelo usa una observación por anfitrión y relaciona su condición superhost con las características resumidas de su portafolio. En la muestra preparada (8.110 anfitriones), el pseudo-R² de McFadden es 0,064 y el AUC es 0,666. Los VIF están entre 1,02 y 1,63. Con el umbral de clasificación ilustrativo de 0,5, la sensibilidad es 0,041 y la especificidad 0,972; por ello, el modelo sirve para estudiar asociaciones, pero ese umbral no ofrece una clasificación equilibrada de ambas categorías.

Las tablas logísticas se guardan localmente en `data/processed/resultados_logistico_superhost.csv`, `data/processed/vif_logistico_superhost.csv` y `data/processed/metricas_logistico_superhost.csv`.

El modelo Poisson de referencia está en `scripts/13_modelo_poisson_resenas.py`; la comparación con binomial negativa NB2 se ejecuta con `scripts/14_comparar_poisson_binomial_negativa.py`. En ambos modelos de conteo se usan errores estándar agrupados por anfitrión. En la muestra preparada, Poisson presenta dispersión Pearson/gl = 37,21 y predice alrededor de 31 ceros, frente a 6.303 observados. NB2 reduce la dispersión Pearson/gl a 1,32 y predice aproximadamente 6.081 ceros. Su AIC es 112.677, frente a 415.786 para Poisson. Estos resultados favorecen NB2 como modelo provisional; todavía deben revisarse residuos y desempeño por grupos de predicción antes de cerrar las conclusiones.

Las tablas Poisson y NB2 se guardan localmente en `data/processed/resultados_poisson_resenas.csv`, `data/processed/vif_poisson_resenas.csv`, `data/processed/metricas_poisson_resenas.csv`, `data/processed/comparacion_modelos_conteo.csv` y `data/processed/coeficientes_modelos_conteo.csv`. Los archivos derivados se excluyen del repositorio.

El script `scripts/15_diagnosticos_binomial_negativa.py` genera residuos cuantílicos, gráfico Q-Q y comparaciones observadas/predichas por decil para NB2. Aunque el modelo predice 6.081 ceros frente a 6.303 observados y presenta dispersión residual/gl = 1,32, la calibración por deciles no es uniforme y hay desviaciones en la cola superior del Q-Q. NB2 es el candidato mejor ajustado hasta ahora frente a Poisson, pero sus diagnósticos aún requieren discusión antes de presentarlo como plenamente adecuado.

El script `scripts/16_comparar_nb2_ubicacion_estancia.py` compara el NB2 base con una ampliación que incluye la ubicación del anuncio y el logaritmo de `minimum_nights`. La ubicación usa Chapinero como categoría de referencia, por ser la más frecuente. Para comparar ambos modelos en la misma muestra se excluyen siete anuncios sin dato válido de mínimo de noches; quedan 18.641 anuncios. Frente al NB2 base, el ampliado reduce el AIC de 112.561 a 107.543 y el BIC de 112.600 a 107.738. La dispersión Pearson/gl aumenta levemente de 1,26 a 1,35, y los ceros esperados disminuyen de 6.075 a 5.932, todavía por debajo de los 6.303 observados. La calibración de la media por deciles mejora visualmente, pero la diferencia en ceros persiste; por tanto, la ampliación mejora el ajuste relativo sin resolver todos los diagnósticos.

El script guarda `data/processed/comparacion_nb2_base_ampliado.csv`, `data/processed/calibracion_nb2_base_ampliado.csv` y `data/processed/coeficientes_nb2_ampliado.csv`, además de la figura `figuras/comparacion_calibracion_nb2.png`.

## Referencias principales

Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. *Journal of Human Resources, 50*(2), 317-372. https://doi.org/10.3368/jhr.50.2.317

Mendoza Lozano, F. A. (2026). *Otros modelos de regresión* [Lectura fundamental de la Unidad 4]. Institución Universitaria Politécnico Grancolombiano.

MacKinnon, J. G., & White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. *Journal of Econometrics, 29*(3), 305-325. https://doi.org/10.1016/0304-4076(85)90158-7

Inside Airbnb. (2026). *Bogotá, detailed listings, September 14, 2026* [Data set]. https://data.insideairbnb.com/colombia/dc/bogot%C3%A1/2026-09-14/data/listings.csv.gz

Toader, V., Negrușa, A. L., Bode, O. R., & Rus, R. V. (2022). Analysis of price determinants in the case of Airbnb listings. *Economic Research-Ekonomska Istraživanja, 35*(1), 2493-2509. https://doi.org/10.1080/1331677X.2021.1962380

## Borradores de entrega de la Unidad 4

Se prepararon dos informes HTML autónomos como borradores de respaldo para revisión grupal. Ambos incluyen los cinco integrantes, figuras incrustadas, resultados y referencias. La versión con código incluye los scripts analíticos como anexo; la versión sin código presenta el informe para lectura.

- `informes/U4_Informe_Grupo_Airbnb_sin_codigo.html`
- `informes/U4_Informe_Grupo_Airbnb_con_codigo.html`

Para regenerarlos después de actualizar análisis, tablas o figuras, ejecute desde la carpeta raíz:

```powershell
python scripts/17_generar_informes_unidad4.py
```

Los informes están identificados como borradores y requieren revisión de los integrantes antes de cargarse a la tarea del curso. Las tablas completas de coeficientes están desplegables en el navegador; las figuras quedan embebidas en cada HTML.
