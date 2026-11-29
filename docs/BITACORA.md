# Bitácora de trabajo — Control de banda transportadora

**Curso:** Control Automático · II Semestre 2026  
**Equipo:** Santiago Chavarría Azofeifa, Allan Arrieta Quirós, Ennos Saldaña Caseres, Jose Emanuel Varela Sobalvarro y Esteban Vargas Fernández.

**Período:** 2 al 27 de noviembre de 2026.

**Criterio:** registrar actividades, responsables, evidencias y pendientes. Las actividades semanales son una reconstrucción orientativa y las responsabilidades de revisión propuestas no equivalen a autoría histórica. Los intervalos reconstruidos son orientativos; las fechas exactas y autorías específicas no verificadas quedan sujetas a ratificación. El diseño de la planta fue liderado por Santiago y la construcción e integración se realizaron habitualmente con participación de los cinco integrantes.

## Registro cronológico de trabajo

| Fecha o período | Responsable / fuente | Actividad | Resultado / evidencia | Estado |
| --- | --- | --- | --- | --- |
| 02-11-2026 | Emanuel (trabajo documentado en el chat) | Preparación de cámara Samsung Android por USB, ADB y scrcpy; cámara virtual `v4l2loopback` en `/dev/video9`. | Video visualizado desde OpenCV en CachyOS. | Probado |
| 02-11-2026 | Emanuel (trabajo documentado en el chat) | Creación de `detector_cubo.py`, segmentación HSV rojo/verde/azul, extracción de contornos, centroide y recuadro. | Capturas del cubo rojo detectado con coordenadas en tiempo real. | Probado, con fallos a distancia |
| 02-11-2026 | Emanuel (trabajo documentado en el chat) | Ajuste de la interfaz a pantalla de laptop. | Se muestra una ventana más grande con estado de detección y coordenadas. | Probado |
| 02-11-2026 | Emanuel / propuesta generada durante el trabajo | División inicial de dos estaciones mediante marcador verde y clasificación del cubo rojo. | Código preparado para prueba; no se informó ejecución satisfactoria. | Pendiente de validar |
| 03-11-2026 | Allan (organización documentada en este intercambio) | Revisión de entregables oficiales y organización del repositorio Git, README y bitácora. | Archivos iniciales preparados para publicación. | Preparado inicialmente; repositorio actualmente disponible |
| 03-11-2026 | Grupo (decisión comunicada por Allan) | Plan de probar el teléfono con la banda física y considerar cuatro webcams como alternativa. | Sesión acordada para el 04-11-2026. | Programado; ejecución en esa fecha no confirmada |
| 04-11-2026 | Equipo | Sesión de laboratorio prevista para probar la cámara con la banda física. | Acuerdo del 03-11; ejecución ese día no confirmada. | Programada |
| 04–08-11-2026 (etapa orientativa) | Equipo; Emanuel y Allan como referentes de software | Discusión de identificación mediante QR y propuesta inicial de cuatro cámaras para cubrir las estaciones. Trabajo de ideas y código fuera del laboratorio. | Registro inicial y evolución del detector. | Propuesta inicial; fechas y autores específicos por confirmar |
| 04–24-11-2026 | Santiago (diseño); Ennos, Santiago y Esteban (montaje y pruebas físicas), con apoyo del equipo | Diseño, construcción, montaje e integración de la planta durante las sesiones presenciales. | Testimonio del equipo y [video de la planta](../pruebas/Cinta_Base.mp4). | Actividad reportada |
| 09–22-11-2026 (etapa orientativa) | Equipo; Allan y Emanuel como referentes de software | Evaluación de la alternativa de cuatro cámaras y desarrollo de la solución con una sola cámara, dividiendo su imagen en estaciones. Trabajo de diseño y programación fuera del laboratorio, con integración presencial. | [Detector Windows](../Control_Banda_Windows/src/python/detector_banda_windows.py) y [video de cámara](../pruebas/Prueba_Camara.mp4). | Solución de una cámara adoptada; autoría específica por confirmar |
| 04–25-11-2026 | Allan (pruebas de PWM y código); Emanuel (apoyo en laboratorio); Santiago, Ennos y Esteban (apoyo físico) | Integración de IdeaBoard ESP32, puente H, pruebas de dirección del motor y señales PWM. | `BandaIdeaBoard.ino`, `probar_motor.py`, `probar_pwm_manual.py`. | Código disponible y pruebas reportadas; validación completa del firmware pendiente según LEEME |
| Hasta el 25-11-2026 | Equipo; Allan y Emanuel (referentes de software) | Preparación de medición visual de posición, calibración espacial y configuración experimental. | `calibracion_banda.npz`, `config.json`, `experimento.py`. | Archivos disponibles; autoría específica por confirmar |
| 25-11-2026 | Equipo (operadores específicos por confirmar) | Cuatro corridas reales de identificación: dos de ajuste y dos de validación independiente. | [Datos reales](../Control_Banda_Windows/results/identificacion/datos/real/). | Corridas registradas |
| 25–27-11-2026 (etapa orientativa) | Equipo; revisión propuesta: Santiago y Esteban | Procesamiento de datos y estimación de modelos con entrada terminal y zona muerta efectiva en MATLAB. | `identificar.m`, `modelos_terminal.mat`, `modelos_efectivo.mat`, `planta_banda.mat`. | Modelos disponibles; autoría por confirmar |
| Hasta el 27-11-2026 | Equipo; revisión propuesta: Santiago y Allan | Diseño del controlador proporcional y simulaciones continuas, discretas y con saturación y zona muerta. | `controlador_banda.m`, `controlador_banda.mat`. | Diseño disponible; autoría y desempeño físico por confirmar |
| Hasta el 27-11-2026 | Equipo; revisión propuesta: Allan y Emanuel | Integración de control por estaciones con una cámara y alternativa proporcional basada en posición calibrada. | `detector_banda_windows.py`, `controlador_P_banda.py`, `LEEME.txt`. | Código disponible; estrategia de control demostrada por confirmar |
| 27-11-2026 (fecha de corte) | Equipo; revisión documental posterior: Ennos | Cierre del período de registro y recopilación de evidencias para la documentación. | Archivos del proyecto y bitácora. | Consolidación documental posterior al corte |

## Modalidad de trabajo y organización semanal

El equipo acudía al laboratorio aproximadamente dos días por semana, entre lunes y viernes, para montaje, integración y pruebas físicas. No se dispone de las fechas exactas de todas las visitas. Las discusiones de QR, cámaras, división de estaciones y programación podían realizarse fuera del laboratorio cualquier día de lunes a domingo, sin implicar trabajo diario.

| Semana de noviembre | Trabajo presencial (dos días habituales, fechas por confirmar) | Trabajo fuera del laboratorio (etapas orientativas) |
| --- | --- | --- |
| 02–08 | Planificación de pruebas de cámara y planta. | Prototipo de visión, organización del repositorio y propuestas de cámaras y QR. |
| 09–15 | Construcción, montaje e integración de la planta. | Desarrollo de alternativas de visión y estaciones. |
| 16–22 | Integración de componentes, pruebas de motor y cámara. | Ajustes del software y lógica de estaciones. |
| 23–27 | Pruebas físicas y adquisición de datos; corridas registradas el 25. | Procesamiento de datos, modelado y diseño del controlador. |

La distribución semanal es una reconstrucción por etapas para revisión del equipo, no un registro de asistencia ni una certificación de actividades en días específicos.

## Evolución del sistema de visión artificial

### Propuesta inicial: cuatro cámaras

Durante la planificación se consideró utilizar cuatro cámaras para identificar los códigos QR en diferentes estaciones de la banda transportadora. Cada cámara estaría destinada a observar una región específica. Esta alternativa habría requerido gestionar varias fuentes de video, sus conexiones y la configuración individual de cada dispositivo.

![Propuesta inicial con cuatro cámaras](imagenes/propuesta_cuatro_camaras.png)

*Figura 1. Representación conceptual de la propuesta inicial de visión artificial.*

### Solución implementada: una cámara dividida por estaciones

La solución adoptada consistió en utilizar una sola cámara y dividir virtualmente la imagen capturada en regiones correspondientes a las estaciones. El software identifica los códigos QR y relaciona su ubicación dentro de la imagen con la estación correspondiente. De esta manera, la separación de las zonas de detección se realiza mediante programación en lugar de utilizar una cámara independiente para cada estación.

![Solución con una cámara y estaciones virtuales](imagenes/solucion_una_camara.png)

*Figura 2. Representación conceptual de la solución implementada. Las cuatro zonas ilustradas son esquemáticas y no certifican la cantidad ni las dimensiones reales de las estaciones.*

### Comparación y justificación técnica

| Criterio | Propuesta inicial | Solución implementada |
| --- | --- | --- |
| Cámaras | Cuatro | Una |
| Captura | Varias fuentes de video | Una fuente de video |
| Separación de estaciones | Mediante cámaras independientes | Mediante regiones virtuales de la imagen |
| Integración | Configuración de varios dispositivos | Configuración de una cámara y sus regiones |
| Consideraciones | Mayor cantidad de conexiones y equipos | Requiere cobertura visual, iluminación y resolución adecuadas |

La solución de una cámara reduce la cantidad de dispositivos de captura y simplifica potencialmente la integración del sistema. Estas son ventajas técnicas esperadas de la arquitectura, no mediciones experimentales de ahorro o desempeño. Las ideas y el desarrollo de software se trabajaron también fuera del laboratorio; la integración con la planta se realizó durante las sesiones presenciales. Allan y Emanuel fueron referentes del trabajo de software, mientras Santiago, Ennos y Esteban apoyaron el montaje y las pruebas físicas, según la distribución de trabajo reportada.

## Resultados técnicos y decisiones

- Se planteó inicialmente utilizar cuatro cámaras para leer códigos QR en las estaciones. La solución final de visión empleó una sola cámara cuya imagen se divide en estaciones, según el testimonio del integrante.

- Se dispone de una planta física diseñada principalmente por Santiago y construida e integrada con participación grupal, según el testimonio recibido.
- Los datos de ajuste y validación del 25 de noviembre se mantienen separados para evitar evaluar el modelo únicamente con datos usados en su estimación.
- El script de diseño proporcional utiliza G(s) = 4.1689/s, Kp = 0.5, Ts = 0.033405 s, zona muerta de 3.866 V y límite de 6 V. Estos son parámetros del script, no una certificación del desempeño físico.
- La documentación distingue el control por estaciones, recomendado en `LEEME.txt`, de la alternativa proporcional. La estrategia finalmente demostrada deberá ratificarse.
- El repositorio contiene material audiovisual de la planta y de la cámara. Se debe verificar que la evidencia final incluya la comparación sin control/con control y, cuando exista, la sintonización.

## Registro de tareas por integrante

| Integrante | Contribuciones registradas | Pendientes de revisión o confirmación |
| --- | --- | --- |
| Santiago Chavarría Azofeifa | Responsable principal del diseño de la planta; montaje, integración y pruebas físicas junto con Ennos y Esteban. | Revisar modelado físico, identificación y diseño del controlador. |
| Allan Arrieta Quirós | Organización inicial del repositorio y documentación; trabajo principalmente en computadora, pruebas PWM y comprobación del funcionamiento del código. | Revisar firmware, scripts de control, simulaciones e historial Git. |
| Ennos Saldaña Caseres | Apoyo principalmente en montaje y pruebas de la planta junto con Santiago y Esteban; actualización de la bitácora posterior al período. | Consolidar documentación de implementación y evidencias del montaje. |
| Jose Emanuel Varela Sobalvarro | Prototipo de captura, detección por color, interfaz y propuesta de dos estaciones; apoyo a Allan en las sesiones de laboratorio. | Revisar QR, calibración y división de estaciones mediante una cámara. |
| Esteban Vargas Fernández | Apoyo en montaje, integración y pruebas físicas de la planta junto con Santiago y Ennos. | Revisar registros experimentales, validación y evidencia audiovisual. |

Las contribuciones de la segunda columna se basan en el registro inicial y en el testimonio del integrante. Las asignaciones de revisión de la tercera columna distribuyen el trabajo documental restante y no acreditan autoría histórica de archivos. Las responsabilidades técnicas no confirmadas deberán ratificarse con los integrantes.

## Evidencias y pendientes de cierre

- [Implementación Windows y guía de ejecución](../Control_Banda_Windows/LEEME.txt).
- [Descripción de datos](../Control_Banda_Windows/LEEME_DATOS.txt).
- [Corridas reales](../Control_Banda_Windows/results/identificacion/datos/real/).
- [Modelos y controlador](../Control_Banda_Windows/results/identificacion/modelos/).
- [Videos disponibles](../pruebas/).
- Ratificar fechas de montaje, integrantes responsables de cada archivo, resultados de pruebas físicas y contribuciones mediante el historial de commits.
- Incorporar la comparación audiovisual requerida y los resultados de desempeño del sistema controlado si no están registrados todavía.

## Para agregar una sesión nueva
**Fecha y hora:** __ / __ / ____ — __:__  
**Participantes:**  
**Objetivo:**  
**Actividades desarrolladas (quién hizo qué):**  
**Decisiones y razones:**  
**Resultados medibles / evidencia (captura, archivo, video, commit):**  
**Dificultades / fallos:**  
**Próximos pasos y responsables:**

## Criterio para el historial Git

Cada integrante debe crear sus propios commits con su cuenta y trabajo real. No fabricar commits ni adjudicarle a una persona aportes de otra; documentar contribuciones de montaje, electrónica, pruebas y redacción en la bitácora aunque no sean código.
