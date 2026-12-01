
# Plan de pruebas y validación experimental — Banda transportadora

**Curso:** Control Automático · II Semestre 2026  
**Institución:** Tecnológico de Costa Rica  
**Período:** Octubre – Noviembre de 2026  
**Estado:** Plan consolidado de pruebas, con actividades ejecutadas y criterios de validación.

## 1. Propósito

Evaluar el funcionamiento de la banda transportadora mediante pruebas mecánicas, eléctricas, computacionales y de control automático.

El plan comprende desde las mediciones preliminares del motor y la construcción de la planta física hasta la identificación experimental, el diseño del controlador y la integración del sistema automático de posicionamiento mediante visión artificial.

Las pruebas se desarrollaron progresivamente durante el semestre, en paralelo con las propuestas y evaluaciones académicas del curso.

## 2. Objetivos específicos

- Caracterizar el comportamiento eléctrico y mecánico del motor.
- Evaluar el funcionamiento de la estructura mecánica de la banda.
- Identificar las limitaciones físicas del accionamiento.
- Comparar alternativas de visión artificial.
- Validar la detección y el seguimiento de las muestras.
- Calibrar espacialmente el sistema de medición.
- Obtener datos experimentales para identificar la planta.
- Diseñar y simular un controlador de posición.
- Evaluar la integración del controlador con la planta física.
- Verificar la lectura QR y el registro automático de estaciones.
- Evaluar la respuesta del sistema ante perturbaciones y fallos.
- Documentar las pruebas mediante registros, gráficas y material audiovisual.

## 3. Etapas del plan de pruebas

### 3.1. Caracterización preliminar del motor

**Período:** Etapa inicial del proyecto, anterior al 11 de noviembre.

Durante las primeras etapas de desarrollo se realizaron mediciones y pruebas preliminares del motor para orientar la construcción de la planta y el diseño del accionamiento.

Protocolo:

1. Identificar las características nominales del motor.
2. Verificar las condiciones de alimentación.
3. Evaluar el sentido de giro.
4. Determinar las condiciones necesarias para iniciar el movimiento.
5. Observar el comportamiento del motor ante diferentes niveles de alimentación.
6. Identificar los efectos de la fricción y la carga mecánica.
7. Considerar las limitaciones eléctricas del puente H.
8. Registrar las mediciones disponibles para orientar el diseño.

Estas actividades constituyen una caracterización preliminar y se distinguen de las corridas formales de identificación experimental realizadas posteriormente.

### 3.2. Construcción y validación mecánica

Protocolo:

1. Diseñar la estructura de soporte de la banda.
2. Seleccionar los componentes mecánicos.
3. Construir y ensamblar la planta física.
4. Verificar la alineación de los elementos de transmisión.
5. Evaluar el desplazamiento de la banda sin carga.
6. Evaluar el desplazamiento con una muestra.
7. Identificar problemas de fricción, deslizamiento o tensión mecánica.
8. Realizar los ajustes necesarios para conseguir un movimiento repetible.
9. Medir la longitud útil para el posicionamiento.
10. Definir las regiones correspondientes a las estaciones.

**Evidencia disponible:**

- [Video de la planta física](../pruebas/Cinta_Base.mp4).

### 3.3. Evaluación de alternativas de visión artificial

Inicialmente se consideraron diferentes arquitecturas para detectar las muestras y registrar su paso por las estaciones.

Las alternativas estudiadas fueron:

- Captura de imágenes mediante smartphone.
- Detección de objetos mediante segmentación de color.
- Utilización de cuatro cámaras independientes.
- Utilización de una sola cámara con división virtual de estaciones.
- Identificación individual mediante códigos QR.

Protocolo:

1. Verificar la adquisición de imágenes mediante OpenCV.
2. Evaluar la resolución y frecuencia de captura.
3. Comprobar la detección de objetos en diferentes posiciones.
4. Identificar pérdidas de seguimiento debido a distancia e iluminación.
5. Evaluar la división virtual de la imagen.
6. Comparar la complejidad de integración de las arquitecturas propuestas.
7. Seleccionar la alternativa adecuada para la planta física.

La solución adoptada utiliza una sola cámara para observar la banda y definir virtualmente las estaciones.

![Propuesta inicial de cuatro cámaras](imagenes/propuesta_cuatro_camaras.png)

*Figura 1. Arquitectura inicial propuesta.*

![Solución mediante una cámara](imagenes/solucion_una_camara.png)

*Figura 2. Arquitectura de visión adoptada.*

### 3.4. Calibración espacial y seguimiento

Protocolo:

1. Fijar la cámara en una posición estable.
2. Definir los extremos de la región útil de seguimiento.
3. Establecer la relación entre píxeles y centímetros.
4. Determinar las referencias de las cuatro estaciones.
5. Calibrar la posición de la zona de salida.
6. Desplazar una muestra a través de la banda.
7. Comprobar la continuidad de las mediciones.
8. Evaluar la influencia de la iluminación y la perspectiva.
9. Guardar los parámetros de calibración.

La longitud utilizada para la calibración del controlador proporcional es de 54 cm.

**Archivos asociados:**

- [Calibración de la banda](../Control_Banda_Windows/results/calibracion_banda.npz).
- [Configuración experimental](../Control_Banda_Windows/src/identificacion/config.json).
- [Video de pruebas de cámara](../pruebas/Prueba_Camara.mp4).

### 3.5. Integración del motor, ESP32 y PWM

Protocolo:

1. Verificar las características eléctricas del motor y la fuente.
2. Comprobar la compatibilidad del motor con la etapa de potencia.
3. Configurar la IdeaBoard ESP32.
4. Verificar la comunicación serial con la computadora.
5. Comprobar el avance y retroceso del motor.
6. Evaluar diferentes ciclos de trabajo PWM.
7. Identificar condiciones de falta de movimiento.
8. Comprobar la parada mediante software.
9. Evaluar las protecciones ante pérdida de comunicación.
10. Verificar el comportamiento durante cambios de sentido.

**Archivos asociados:**

- [Firmware de la IdeaBoard](../Control_Banda_Windows/src/firmware/BandaIdeaBoard.ino).
- [Prueba manual del motor](../Control_Banda_Windows/Test/probar_motor.py).
- [Prueba manual de PWM](../Control_Banda_Windows/Test/probar_pwm_manual.py).

### 3.6. Identificación experimental de la planta

**Fecha de las corridas registradas:** 25 de noviembre de 2026.

El objetivo de esta etapa fue obtener un modelo matemático representativo del comportamiento de la planta física.

Protocolo:

1. Calibrar el sistema de medición de posición.
2. Configurar las condiciones iniciales de cada experimento.
3. Aplicar entradas de diferentes magnitudes mediante PWM.
4. Registrar el voltaje estimado de entrada.
5. Registrar la posición de la muestra en función del tiempo.
6. Almacenar las mediciones y los metadatos de cada corrida.
7. Separar los datos de ajuste y validación.
8. Procesar las mediciones mediante MATLAB.
9. Comparar diferentes estructuras de funciones de transferencia.
10. Seleccionar un modelo adecuado para el diseño del controlador.

Se realizaron cuatro corridas experimentales:

| Tipo de corrida | Cantidad | Propósito |
| --- | --- | --- |
| Ajuste | 2 | Estimar los parámetros del modelo. |
| Validación | 2 | Evaluar el modelo con datos independientes. |
| Total | 4 | Identificación y validación experimental. |

El modelo seleccionado para el diseño proporcional fue:

$$
G(s)=\frac{4.1689}{s}
$$

**Parámetros utilizados en el diseño:**

| Parámetro | Valor |
| --- | --- |
| Ganancia de la planta | 4.1689 cm/(V·s) |
| Período de muestreo | 0.033405 s |
| Zona muerta considerada | 3.866 V |
| Voltaje máximo de diseño | 6 V |

**Archivos asociados:**

- [Programa de adquisición experimental](../Control_Banda_Windows/src/identificacion/experimento.py).
- [Identificación mediante MATLAB](../Control_Banda_Windows/src/identificacion/identificar.m).
- [Datos de ajuste](../Control_Banda_Windows/results/identificacion/datos/real/ajuste/).
- [Datos de validación](../Control_Banda_Windows/results/identificacion/datos/real/validacion/).
- [Modelos identificados](../Control_Banda_Windows/results/identificacion/modelos/).

### 3.7. Diseño y simulación del controlador

El diseño del controlador se desarrolló considerando tanto el modelo electromecánico nominal de las evaluaciones académicas como el modelo obtenido experimentalmente.

Sobre el modelo nominal se estudiaron estrategias de control proporcional y compensación PD filtrada.

Sobre el modelo experimental se diseñó un controlador proporcional:

$$
C(s)=K_p=0.5
$$

La función de transferencia ideal en lazo cerrado es:

$$
H(s)=\frac{2.08445}{s+2.08445}
$$

Protocolo:

1. Analizar la función de transferencia de la planta.
2. Seleccionar la estrategia de control.
3. Evaluar la estabilidad en lazo cerrado.
4. Simular la respuesta ante referencias escalón.
5. Discretizar el modelo.
6. Incorporar la saturación del actuador.
7. Incorporar la compensación de zona muerta.
8. Evaluar el error de seguimiento.
9. Analizar el comportamiento esperado del controlador.
10. Adaptar la ley de control a las limitaciones del prototipo.

Los resultados del modelo nominal y del modelo experimental deben mantenerse diferenciados.

**Archivo asociado:**

- [Diseño y simulación del controlador proporcional](../Control_Banda_Windows/results/identificacion/modelos/controlador_banda.m).

### 3.8. Pruebas del controlador proporcional físico

El controlador desarrollado en Python incorpora una acción proporcional modificada, compensación mediante PWM mínimo, saturación y supervisión del movimiento.

| Parámetro | Valor programado |
| --- | --- |
| Factor proporcional KP | 0.5 |
| Tolerancia de posición | ±0.8 cm |
| PWM mínimo | 217/255 |
| PWM máximo | 255/255 |
| Longitud de calibración | 54 cm |
| Antigüedad máxima de captura | 140 ms |
| Watchdog | 200 ms |

Protocolo:

1. Colocar una muestra dentro de la región de seguimiento.
2. Definir una referencia de posición.
3. Calcular el error entre la posición medida y la referencia.
4. Aplicar la acción proporcional modificada.
5. Evaluar el desplazamiento hacia la referencia.
6. Comprobar la detención dentro de la tolerancia establecida.
7. Evaluar el comportamiento ante errores positivos y negativos.
8. Comprobar la compensación ante falta de progreso.
9. Evaluar la saturación del PWM.
10. Registrar el comportamiento físico observado.
11. Comparar el desempeño experimental con el comportamiento simulado.

**Archivo asociado:**

- [Controlador proporcional de la banda](../Control_Banda_Windows/src/python/controlador_P_banda.py).

### 3.9. Validación de estaciones y códigos QR

Protocolo:

1. Introducir una muestra con código QR.
2. Identificar su posición inicial.
3. Determinar la estación correspondiente.
4. Desplazar la muestra hacia la referencia.
5. Detener el motor antes de realizar la lectura.
6. Obtener dos lecturas QR consecutivas coincidentes.
7. Registrar la estación y la hora.
8. Evitar registros duplicados dentro del mismo recorrido.
9. Comprobar que el identificador permanece asociado a la misma muestra.
10. Desplazar la muestra hacia las estaciones pendientes.
11. Verificar que las cuatro estaciones sean registradas antes de autorizar la salida.
12. Comprobar el almacenamiento del recorrido en Excel.

La muestra puede iniciar en cualquiera de las cuatro estaciones. El sistema determina la ruta correspondiente y completa las estaciones restantes.

La secuencia no tiene que ser necesariamente E1 → E2 → E3 → E4, pero deben registrarse las cuatro estaciones antes de permitir la descarga.

### 3.10. Validación de la salida y reinicio automático

Durante el desarrollo se identificaron dificultades para confirmar visualmente la salida completa de las muestras.

Para resolver esta limitación se programó una lógica de descarga que utiliza la zona naranja como referencia adicional de posicionamiento.

Protocolo:

1. Verificar que las cuatro estaciones estén registradas.
2. Desplazar la muestra hacia la referencia de salida.
3. Detener el motor dentro de la tolerancia.
4. Comprobar que la muestra se encuentra suficientemente quieta.
5. Mantener una pausa de dos segundos.
6. Ejecutar una expulsión temporizada de 1.5 segundos al PWM máximo.
7. Detener el motor.
8. Guardar el estado final del recorrido.
9. Preparar el sistema para recibir una nueva muestra.
10. Verificar que los datos de un recorrido no se mezclen con los del siguiente.

La expulsión temporizada no constituye una confirmación física independiente de la salida completa de la muestra.

### 3.11. Pruebas ante perturbaciones y fallos

Se consideran las siguientes condiciones para evaluar la capacidad de recuperación y las limitaciones del sistema:

| Condición de prueba | Comportamiento esperado |
| --- | --- |
| Pérdida temporal de seguimiento | Detención y recuperación del seguimiento. |
| Desplazamiento externo de la muestra | Corrección de la posición cuando se recupera una medición válida. |
| Cambio de iluminación | Mantener la detección o detenerse si no existe una medición confiable. |
| Cambio en la carga | Ajustar la acción de control dentro de los límites disponibles. |
| Falta de movimiento | Incrementar progresivamente el PWM mínimo. |
| Falta prolongada de progreso | Detener el motor por posible atasco. |
| Pérdida de comunicación serial | Detener el accionamiento mediante el watchdog. |
| Cambio de sentido | Detener antes de invertir el motor. |
| Lectura de un QR diferente | Evitar mezclar los registros de dos muestras. |
| Intento de salida anticipada | Impedir la descarga sin completar las cuatro estaciones. |
| Archivo Excel ocupado | Mantener el motor detenido y reintentar el registro. |

Estas pruebas permiten evaluar el funcionamiento esperado de las protecciones y de la lógica supervisora.

Los resultados individuales deben respaldarse mediante registros o evidencias de ejecución.

## 4. Comparación sin control y con control

Como parte de la evaluación del proyecto se plantea comparar el funcionamiento de la planta sin realimentación de posición y con el controlador proporcional.

### 4.1. Prueba sin control de posición

- Aplicar una entrada PWM definida.
- Registrar el desplazamiento de la muestra.
- Observar el comportamiento sin corrección automática del error.
- Evaluar los efectos de la fricción, carga y variaciones de velocidad.
- Registrar las limitaciones para detenerse en posiciones específicas.

### 4.2. Prueba con control de posición

- Definir una referencia de posición.
- Medir continuamente la posición mediante la cámara.
- Calcular el error de seguimiento.
- Ajustar el PWM según la ley de control.
- Detener el motor dentro de la tolerancia.
- Evaluar la capacidad de alcanzar las referencias.

### 4.3. Indicadores de comparación

| Indicador | Propósito |
| --- | --- |
| Error final de posición | Evaluar la precisión del posicionamiento. |
| Tiempo de llegada | Evaluar la rapidez del sistema. |
| Sobreimpulso | Determinar si la muestra sobrepasa la referencia. |
| Repetibilidad | Comparar resultados entre diferentes recorridos. |
| PWM aplicado | Evaluar el esfuerzo del controlador. |
| Recuperación ante perturbaciones | Evaluar la capacidad de corrección. |
| Lectura QR | Evaluar la integración entre posicionamiento e identificación. |

La comparación experimental debe distinguirse de los resultados obtenidos únicamente mediante simulación.

## 5. Registro consolidado de pruebas

| Prueba o actividad | Estado | Evidencia |
| --- | --- | --- |
| Propuesta académica de la planta | Documentada | Evaluación 1 de Control Automático. |
| Modelado electromecánico nominal | Documentado | Documentos académicos. |
| Mediciones preliminares del motor | Realizadas | Actividades de laboratorio reportadas por el equipo. |
| Construcción de la planta | Realizada | Video y documentación de la planta. |
| Captura mediante smartphone | Probada | Prototipo inicial de visión artificial. |
| Detección mediante color | Probada | Código inicial y pruebas de visión. |
| Evaluación de cuatro cámaras | Propuesta evaluada | Documentación de arquitectura. |
| Integración de una sola cámara | Implementada | Código y video de pruebas. |
| Calibración espacial | Implementada | calibracion_banda.npz. |
| Comunicación con ESP32 | Implementada | Firmware y programas de prueba. |
| Control manual mediante PWM | Pruebas reportadas | probar_pwm_manual.py. |
| Identificación experimental | Realizada | Cuatro corridas registradas. |
| Validación independiente del modelo | Realizada | Datos experimentales y modelos MATLAB. |
| Diseño proporcional | Realizado | controlador_banda.m. |
| Simulación continua y discreta | Realizada | Archivos MATLAB. |
| Simulación con saturación y zona muerta | Realizada | controlador_banda.m. |
| Control proporcional físico | Implementado en software | controlador_P_banda.py. |
| Lectura QR y registro por estaciones | Implementado en software | Controlador y detector. |
| Registro automático en Excel | Implementado en software | controlador_P_banda.py. |
| Recuperación ante pérdida de seguimiento | Implementada en software | Máquina de estados. |
| Protección ante atascos | Implementada en software | Controlador proporcional. |
| Expulsión temporizada | Implementada en software | Máquina de estados. |
| Reinicio automático | Implementado en software | Máquina de estados. |
| Validación cuantitativa integral del controlador físico | Sujeta a evidencia experimental | Registros y videos de demostración. |

La clasificación anterior distingue las actividades realizadas, las simulaciones disponibles y las funcionalidades implementadas en código. La existencia de una funcionalidad en el código no implica por sí sola su validación experimental completa.

## 6. Criterios de éxito

### Planta física

- Movimiento repetible de la banda.
- Ausencia de bloqueos mecánicos durante la operación normal.
- Capacidad de transportar la muestra.
- Accionamiento dentro de las limitaciones eléctricas del sistema.

### Sistema de visión artificial

- Detección de la muestra en la región útil.
- Medición de posición suficientemente estable.
- Identificación de las cuatro estaciones.
- Lectura consistente de los códigos QR.
- Detección de pérdidas de seguimiento.

### Sistema de control

- Estabilidad del modelo lineal ideal en lazo cerrado.
- Desplazamiento de la muestra hacia la referencia.
- Posicionamiento dentro de la tolerancia programada.
- Respeto de los límites del actuador.
- Capacidad de detenerse ante condiciones anormales.

### Sistema automático

- Registro individual de las cuatro estaciones.
- Prevención de registros duplicados dentro de un recorrido.
- Autorización de salida únicamente después de completar las estaciones.
- Registro de la información asociada al QR.
- Reinicio del proceso para una nueva muestra.

### Documentación

- Conservación de las mediciones experimentales.
- Separación de datos de ajuste y validación.
- Disponibilidad de los códigos fuente.
- Documentación del modelo matemático.
- Disponibilidad de simulaciones.
- Registro de las pruebas físicas y sus limitaciones.

## 7. Seguridad durante las pruebas

Las pruebas deben realizarse considerando las limitaciones eléctricas y mecánicas de la planta.

- Respetar el rango de alimentación del motor.
- Verificar la capacidad de la etapa de potencia.
- Mantener un mecanismo de parada accesible.
- Evitar manipular los componentes móviles durante la operación.
- Detener el accionamiento ante pérdidas de seguimiento o comunicación.
- Evitar inversiones instantáneas del sentido de giro.
- Supervisar las pruebas que involucren cambios de carga.
- No considerar el watchdog como sustituto de un mecanismo físico de parada.

## 8. Evidencias y documentación complementaria

- [Bitácora del proyecto](BITACORA.md).
- [Informe final de laboratorio](Informe_Final_Laboratorio_Control_Automatico.pdf).
- [Video de la planta física](../pruebas/Cinta_Base.mp4).
- [Video de pruebas de cámara](../pruebas/Prueba_Camara.mp4).
- [Información del video de demostración](../pruebas/VIDEO_DEMOSTRACION.md).
- [Código fuente y resultados experimentales](../Control_Banda_Windows/).

---

**Tecnológico de Costa Rica — Escuela de Ingeniería Electrónica**

**Control Automático — II Semestre 2026**
