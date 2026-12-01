
# Bitácora de trabajo — Control de banda transportadora

**Curso:** Control Automático · II Semestre 2026  
**Institución:** Tecnológico de Costa Rica  
**Profesor:** Hayden Phillips  

**Equipo:**

- Santiago Chavarría Azofeifa
- Allan Arrieta Quirós
- Ennos Saldaña Caseres
- Jose Emanuel Varela Sobalvarro
- Esteban Vargas Fernández

**Período:** Octubre al 27 de noviembre de 2026.

## 1. Antecedentes y desarrollo del proyecto

El proyecto de control de una banda transportadora comenzó a desarrollarse desde octubre de 2026, como parte de las evaluaciones y actividades del curso de Control Automático.

Durante las primeras etapas se trabajó en la formulación de propuestas, el modelado matemático de la planta, la selección del sistema de accionamiento y la definición de una arquitectura capaz de controlar la posición de una muestra a través de cuatro estaciones.

Paralelamente al desarrollo académico, se realizaron mediciones preliminares del motor, pruebas de funcionamiento y actividades relacionadas con el diseño y construcción de la planta física. Estas actividades comenzaron antes del 11 de noviembre y continuaron durante las posteriores sesiones de laboratorio.

El diseño mecánico de la planta fue liderado principalmente por Santiago, mientras que la construcción, integración y validación del sistema contaron con la participación de los cinco integrantes.

Los documentos académicos, códigos fuente, registros experimentales y materiales audiovisuales del repositorio permiten documentar la evolución del proyecto desde su planteamiento inicial hasta la integración del prototipo.

## 2. Registro cronológico de trabajo

| Fecha o período | Responsables | Actividad | Resultado o evidencia | Estado |
| --- | --- | --- | --- | --- |
| Octubre de 2026 | Equipo | Formulación de la propuesta de una banda transportadora con cuatro estaciones de lectura QR y control digital de posición. | Documento de Evaluación 1 de Control Automático. | Documentado |
| Octubre de 2026 | Equipo | Definición de las variables del sistema, referencias de posición, accionamiento, realimentación y perturbaciones. | Propuesta académica del sistema de control. | Documentado |
| Octubre de 2026 | Equipo | Desarrollo del modelo electromecánico nominal mediante las ecuaciones eléctricas y mecánicas del motor DC. | Función de transferencia de la planta. | Completado |
| Octubre de 2026 | Equipo | Discretización mediante retenedor de orden cero, análisis de polos y ceros, estabilidad mediante Jury y análisis del error estacionario. | Evaluación 1 de Control Automático. | Completado |
| Etapa inicial, anterior al 11-11-2026 | Equipo | Mediciones preliminares del motor y evaluación de sus características de funcionamiento. | Pruebas y mediciones realizadas durante las actividades de laboratorio. | Realizado |
| Etapa inicial, anterior al 11-11-2026 | Santiago, con participación del equipo | Diseño de la estructura mecánica, selección de componentes e inicio de la construcción de la planta física. | Desarrollo inicial de la banda transportadora. | Realizado |
| Etapa inicial, anterior al 11-11-2026 | Santiago, Ennos y Esteban, con apoyo del equipo | Construcción, montaje y pruebas preliminares del conjunto motor-banda. | Planta física en desarrollo. | Realizado |
| 02-11-2026 | Emanuel | Preparación de cámara Samsung Android mediante USB, ADB y scrcpy; configuración de cámara virtual v4l2loopback. | Captura de video mediante OpenCV en CachyOS. | Probado |
| 02-11-2026 | Emanuel | Desarrollo de detector_cubo.py mediante segmentación HSV, extracción de contornos y cálculo del centroide. | Detección visual del objeto y sus coordenadas. | Probado |
| 02-11-2026 | Emanuel | Ajuste de la interfaz gráfica para facilitar la visualización de la detección. | Ventana de seguimiento y visualización de coordenadas. | Probado |
| 02-11-2026 | Emanuel | Propuesta inicial de división de la banda en dos estaciones mediante un marcador visual. | Código preliminar de detección por estaciones. | Propuesta inicial |
| 03-11-2026 | Allan | Revisión de entregables oficiales y organización del repositorio Git, README y bitácora. | Estructura inicial del repositorio. | Realizado |
| 03–08-11-2026 | Equipo | Evaluación de alternativas para integrar cámaras con la planta física, incluyendo la posibilidad de utilizar cuatro cámaras independientes. | Propuestas de arquitectura de visión artificial. | Evaluado |
| Primera mitad de noviembre | Equipo | Continuación de las mediciones del motor, construcción de la banda, ajustes mecánicos y pruebas preliminares. | Avance de la planta física. | Realizado |
| Durante noviembre | Equipo; Santiago como referente del diseño mecánico | Construcción, montaje e integración progresiva de la planta. | [Video de la planta física](pruebas/Cinta_Base.mp4). | Realizado |
| 09–22-11-2026 | Allan y Emanuel, con participación del equipo | Desarrollo de una alternativa de visión utilizando una sola cámara y división virtual de estaciones. | [Detector Windows](Control_Banda_Windows/src/python/detector_banda_windows.py) y [prueba de cámara](pruebas/Prueba_Camara.mp4). | Implementado |
| Durante noviembre | Equipo | Desarrollo del diseño teórico del controlador, análisis del comportamiento dinámico y evaluación de estrategias de compensación. | Documentos académicos de Control Automático. | Documentado |
| Durante noviembre, hasta el 25-11-2026 | Allan y Emanuel, con apoyo del equipo | Integración de IdeaBoard ESP32, puente H, pruebas de dirección del motor y señales PWM. | BandaIdeaBoard.ino, probar_motor.py y probar_pwm_manual.py. | Implementado y probado parcialmente |
| Hasta el 25-11-2026 | Equipo | Preparación de la medición visual de posición, calibración espacial y configuración de experimentos. | calibracion_banda.npz, config.json y experimento.py. | Realizado |
| 25-11-2026 | Equipo | Ejecución de cuatro corridas experimentales: dos de ajuste y dos de validación independiente. | [Datos experimentales reales](Control_Banda_Windows/results/identificacion/datos/real/). | Completado |
| 25–27-11-2026 | Equipo | Procesamiento de datos, identificación de modelos y evaluación de la zona muerta del motor mediante MATLAB. | identificar.m, modelos_terminal.mat, modelos_efectivo.mat y planta_banda.mat. | Completado |
| Hasta el 27-11-2026 | Equipo | Diseño del controlador proporcional, discretización y simulaciones con saturación y compensación de zona muerta. | controlador_banda.m y controlador_banda.mat. | Diseño completado |
| Hasta el 27-11-2026 | Allan y Emanuel, con participación del equipo | Integración del control de posición, lectura QR, registro por estaciones y lógica de movimiento automático. | detector_banda_windows.py y controlador_P_banda.py. | Implementado en software |
| Etapa final | Equipo | Incorporación de la lógica de salida, registro automático en Excel y preparación para procesar nuevas muestras. | Máquina de estados y controlador proporcional. | Implementado en software |
| 27-11-2026 | Equipo | Consolidación de resultados, documentación técnica, recopilación de evidencias y preparación de entregables. | Informe final, repositorio y material de defensa. | Documentado |

## 3. Modalidad de trabajo y organización semanal

El desarrollo del proyecto combinó tres áreas principales:

- Desarrollo académico y modelado matemático.
- Construcción, montaje y pruebas físicas de laboratorio.
- Desarrollo de software, visión artificial y control automático.

Durante la etapa de implementación, el equipo acudía al laboratorio aproximadamente dos días por semana, entre lunes y viernes, para realizar actividades de construcción, medición, integración y pruebas.

Las actividades de programación, simulación, investigación y documentación también se desarrollaron fuera del laboratorio, de acuerdo con la disponibilidad de los integrantes.

| Período | Trabajo presencial y experimental | Trabajo académico y de software |
| --- | --- | --- |
| Octubre de 2026 | Planificación de la planta y preparación de actividades experimentales. | Formulación de propuestas, modelado electromecánico, discretización y análisis de estabilidad. |
| Etapa anterior al 11 de noviembre | Mediciones preliminares del motor, diseño mecánico, construcción y primeras pruebas de la planta. | Evaluación de alternativas de accionamiento, visión artificial y estrategias de control. |
| 02–08 de noviembre | Continuación de actividades de construcción y preparación de pruebas de integración. | Prototipo de visión, organización del repositorio y desarrollo de propuestas de cámaras y QR. |
| 09–15 de noviembre | Continuación de la construcción, montaje, mediciones y ajustes del accionamiento. | Desarrollo de alternativas de detección y división virtual de estaciones. |
| 16–22 de noviembre | Integración de componentes físicos, pruebas del motor y cámara. | Ajustes del software, comunicación serial y lógica de estaciones. |
| 23–27 de noviembre | Pruebas físicas, adquisición formal de datos e identificación experimental. | Procesamiento de datos, diseño del controlador, simulaciones e integración del sistema. |
| Etapa de cierre | Preparación de la demostración del prototipo. | Consolidación de informes, documentación y presentación final. |

La distribución anterior representa las etapas generales de desarrollo del proyecto. Las fechas exactas de algunas sesiones preliminares de laboratorio no se encuentran individualizadas.

## 4. Evolución del sistema de visión artificial

### 4.1. Propuesta inicial: cuatro cámaras

Durante las primeras etapas del proyecto se planteó utilizar cuatro cámaras independientes para identificar los códigos QR en las diferentes estaciones de la banda transportadora.

Cada cámara estaría destinada a observar una región específica, permitiendo identificar el paso de las muestras y registrar su procesamiento.

Esta alternativa implicaba gestionar múltiples fuentes de video, conexiones, configuraciones y procesos de adquisición de imágenes.

![Propuesta inicial con cuatro cámaras](docs/imagenes/propuesta_cuatro_camaras.png)

*Figura 1. Representación conceptual de la propuesta inicial de visión artificial mediante cuatro cámaras.*

### 4.2. Solución implementada: una cámara dividida por estaciones

Posteriormente, se desarrolló una solución que utiliza una sola cámara para observar la banda transportadora.

Mediante procesamiento digital de imágenes, el campo visual de la cámara se divide virtualmente en cuatro regiones correspondientes a las estaciones.

El software permite determinar la posición de la muestra, identificar su código QR y relacionar su ubicación con la estación correspondiente.

Esta solución reduce la cantidad de dispositivos necesarios y simplifica la integración física y computacional del sistema.

![Solución con una cámara y estaciones virtuales](docs/imagenes/solucion_una_camara.png)

*Figura 2. Representación conceptual de la solución mediante una cámara y división virtual de estaciones.*

### 4.3. Comparación de alternativas

| Criterio | Propuesta inicial | Solución implementada |
| --- | --- | --- |
| Cantidad de cámaras | Cuatro | Una |
| Captura de imágenes | Múltiples fuentes | Una fuente |
| Separación de estaciones | Cámaras independientes | Regiones virtuales |
| Conexiones físicas | Mayor cantidad | Menor cantidad |
| Complejidad de integración | Mayor | Menor |
| Calibración | Individual por cámara | Calibración espacial centralizada |
| Posicionamiento | Detección localizada | Seguimiento longitudinal |
| Limitaciones | Sincronización y múltiples dispositivos | Dependencia de la resolución, perspectiva e iluminación |

La solución con una sola cámara permite utilizar el mismo sistema de visión para la identificación QR, la estimación de posición y la supervisión del recorrido de las muestras.

## 5. Desarrollo del sistema de control

### 5.1. Modelo electromecánico nominal

Durante la etapa académica se desarrolló un modelo matemático de posición de la banda transportadora a partir de las ecuaciones eléctricas y mecánicas del motor DC.

La función de transferencia nominal utilizada fue:

$$
G_x(s)=\frac{0.05}{s(0.1s+1)}
$$

Sobre este modelo se realizaron actividades de:

- Análisis de estabilidad.
- Discretización mediante ZOH.
- Evaluación del error estacionario.
- Diseño de control proporcional.
- Diseño de compensación PD filtrada.
- Análisis de respuesta temporal y frecuencial.
- Evaluación de alternativas de control y robustez.

Los resultados de esta etapa corresponden al modelo nominal de diseño y se distinguen de los resultados experimentales obtenidos posteriormente con la planta física.

### 5.2. Mediciones preliminares del motor

Desde las primeras etapas de construcción se realizaron pruebas y mediciones para conocer las características del motor y determinar las condiciones necesarias para producir el movimiento de la banda.

Estas actividades permitieron orientar el diseño mecánico, la selección de la alimentación y las posteriores pruebas del sistema de accionamiento.

Durante el desarrollo se consideraron aspectos como:

- Voltaje de alimentación.
- Sentido de giro.
- Comportamiento ante diferentes niveles de PWM.
- Condiciones de arranque.
- Fricción mecánica.
- Zona muerta del accionamiento.
- Limitaciones físicas del motor.

Estas mediciones preliminares son independientes de las corridas formales de identificación experimental efectuadas el 25 de noviembre.

### 5.3. Identificación experimental de la planta

Una vez integrada la planta física, se realizaron pruebas de adquisición de datos utilizando diferentes entradas de voltaje estimado y mediciones de posición obtenidas mediante visión artificial.

Se realizaron cuatro corridas experimentales:

- Dos corridas de ajuste.
- Dos corridas de validación independiente.

Los datos fueron procesados mediante MATLAB para evaluar distintas estructuras de modelos.

Para el diseño del controlador proporcional se seleccionó el siguiente modelo simplificado:

$$
G_{\mathrm{exp}}(s)=\frac{4.1689}{s}
$$

Los parámetros utilizados en el script de diseño fueron:

| Parámetro | Valor |
| --- | --- |
| Ganancia experimental | 4.1689 cm/(V·s) |
| Período de muestreo | 0.033405 s |
| Zona muerta considerada | 3.866 V |
| Voltaje máximo de diseño | 6 V |
| Ganancia proporcional de diseño | 0.5 V/cm |

La separación entre los datos de ajuste y validación permite evaluar el modelo utilizando mediciones que no participaron directamente en la estimación de sus parámetros.

### 5.4. Controlador proporcional

Sobre el modelo experimental se diseñó un controlador proporcional:

$$
C(s)=K_p
$$

Con:

$$
K_p=0.5
$$

El modelo ideal en lazo cerrado resultante es:

$$
H(s)=\frac{2.08445}{s+2.08445}
$$

El controlador se estudió tanto en tiempo continuo como en tiempo discreto, considerando adicionalmente las limitaciones físicas de la planta.

Para la implementación en Python se incorporó una ley proporcional modificada basada en el error de posición y ajustada a las características del motor.

Entre los ajustes programados se incluyen:

- Compensación mediante PWM mínimo.
- Saturación del PWM máximo.
- Tolerancia de posición.
- Incremento de PWM ante falta de progreso.
- Detección de pérdida de seguimiento.
- Recuperación automática.
- Protección ante posibles atascos.
- Comunicación supervisada con el ESP32.

### 5.5. Parámetros de la implementación física

| Parámetro | Valor programado |
| --- | --- |
| Factor proporcional KP | 0.5 |
| Tolerancia de posición | ±0.8 cm |
| Longitud de calibración | 54 cm |
| PWM mínimo | 217/255 |
| PWM máximo | 255/255 |
| Antigüedad máxima de captura | 140 ms |
| Watchdog del ESP32 | 200 ms |
| Pausa antes de invertir el motor | 25 ms |
| Pausa en la estación de salida | 2 s |
| Tiempo de expulsión | 1.5 s |

Estos parámetros corresponden al código del controlador proporcional y al firmware disponibles en el repositorio.

## 6. Integración del funcionamiento automático

El sistema integra el control de posición con una máquina de estados encargada de supervisar el recorrido de cada muestra.

El funcionamiento general comprende:

1. Esperar el ingreso de una muestra.
2. Detectar visualmente su posición.
3. Determinar la estación inicial.
4. Desplazar la muestra hacia la referencia correspondiente.
5. Detener el motor dentro de la tolerancia de posición.
6. Validar el código QR.
7. Registrar la estación y la hora.
8. Continuar hacia las estaciones restantes.
9. Verificar que las cuatro estaciones fueron completadas.
10. Desplazar la muestra hacia la zona de salida.
11. Realizar una pausa de dos segundos.
12. Ejecutar una expulsión temporizada.
13. Guardar el registro final y preparar el sistema para una nueva muestra.

La salida solamente se habilita después de registrar las cuatro estaciones.

La expulsión temporizada simplifica la descarga, aunque no constituye una confirmación física independiente de que la muestra haya abandonado completamente la banda.

## 7. Resultados técnicos y decisiones

- El proyecto comenzó con las propuestas y el modelado académico desarrollados desde octubre de 2026.

- Las mediciones preliminares del motor y las actividades de construcción de la planta comenzaron antes del 11 de noviembre.

- El desarrollo teórico y la construcción física se realizaron de manera paralela durante distintas etapas del semestre.

- Se desarrolló un modelo electromecánico nominal para analizar la dinámica y diseñar estrategias de control.

- Se construyó una planta física con participación de los cinco integrantes.

- Se evaluó inicialmente una arquitectura de cuatro cámaras y posteriormente se desarrolló una solución mediante una sola cámara.

- Se implementaron mecanismos de identificación mediante QR y seguimiento visual de posición.

- Se realizaron cuatro corridas formales de identificación experimental el 25 de noviembre.

- Se mantuvieron separados los datos de ajuste y validación del modelo.

- Se diseñó un controlador proporcional basado en la planta experimental.

- Se incorporaron compensaciones para afrontar las limitaciones físicas del motor y del sistema de medición.

- Se desarrolló una máquina de estados para coordinar las estaciones, registrar información y gestionar la salida de las muestras.

- Se incorporaron mecanismos de protección ante pérdidas de seguimiento, comunicación y falta de movimiento.

- Se consolidaron los códigos fuente, modelos matemáticos, resultados experimentales y documentos técnicos en el repositorio del proyecto.

## 8. Registro de contribuciones por integrante

| Integrante | Contribuciones principales |
| --- | --- |
| Santiago Chavarría Azofeifa | Liderazgo en el diseño de la planta física, construcción, montaje, pruebas mecánicas e integración del sistema. |
| Allan Arrieta Quirós | Organización del repositorio, desarrollo de software, pruebas PWM, integración del accionamiento y comprobación del funcionamiento del código. |
| Ennos Saldaña Caseres | Construcción, montaje, pruebas físicas, integración de componentes y consolidación de la documentación del proyecto. |
| Jose Emanuel Varela Sobalvarro | Desarrollo del prototipo de visión artificial, captura de video, detección por color, interfaz gráfica, propuestas de estaciones y apoyo en la integración del software y la planta. |
| Esteban Vargas Fernández | Construcción, montaje, mediciones del motor, pruebas físicas e integración de los componentes de la planta. |

El desarrollo académico, las decisiones de diseño, las actividades experimentales y la integración final fueron realizados de manera colaborativa por los integrantes del equipo.

Las contribuciones indicadas representan las áreas principales de participación y no excluyen la colaboración de otros integrantes en las actividades correspondientes.

## 9. Evidencias y documentación

### Documentos académicos

- [Evaluación 1 — Modelado y control digital de posición](docs/Evaluación_1_Chavarría_Arrieta_Saldaña_Varela_Vargas__3_.pdf)
- [Informe final de laboratorio](docs/Informe_Final_Laboratorio_Control_Automatico.pdf)
- [Presentación de defensa](docs/Control%20digital%20de%20banda%20transportadora%20%20Defensa%20ampliada%20de%2032%20diapositivas.pdf)

### Código fuente

- [Controlador proporcional](Control_Banda_Windows/src/python/controlador_P_banda.py)
- [Control por estaciones](Control_Banda_Windows/src/python/detector_banda_windows.py)
- [Firmware ESP32](Control_Banda_Windows/src/firmware/BandaIdeaBoard.ino)
- [Identificación experimental en MATLAB](Control_Banda_Windows/src/identificacion/identificar.m)
- [Diseño y simulación del controlador](Control_Banda_Windows/results/identificacion/modelos/controlador_banda.m)
- [Adquisición de datos experimentales](Control_Banda_Windows/src/identificacion/experimento.py)

### Resultados experimentales

- [Datos de ajuste](Control_Banda_Windows/results/identificacion/datos/real/ajuste/)
- [Datos de validación](Control_Banda_Windows/results/identificacion/datos/real/validacion/)
- [Modelos identificados](Control_Banda_Windows/results/identificacion/modelos/)

### Material audiovisual

- [Video de la planta física](pruebas/Cinta_Base.mp4)
- [Video de pruebas de cámara](pruebas/Prueba_Camara.mp4)
- [Información del video de demostración](pruebas/VIDEO_DEMOSTRACION.md)

---

**Tecnológico de Costa Rica — Escuela de Ingeniería Electrónica**

**Control Automático — II Semestre 2026**
