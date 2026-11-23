# Guía Paso a Paso de Armado y Simulación FBD en Siemens LOGO! Soft Comfort

**Proyecto:** Control, Protección y Co-Simulación 3D de Cinta Transportadora ($3{,}0\kW$, $380\V$)  
**Autómata:** Siemens LOGO! 24CE (`6ED1052-1CC08-0BA2`, 8 DI / 4 DO Transistor $24\V_{\text{DC}}$)  
**Entorno:** LOGO! Soft Comfort v8.3 / v8.4 (Lenguaje FBD)

---

## 1. Configuración Inicial del Proyecto en LOGO! Soft Comfort

1. Abrir **LOGO! Soft Comfort** e ir a **Archivo $\rightarrow$ Nuevo $\rightarrow$ Diagrama de funciones (FBD)**.
2. En **Herramientas $\rightarrow$ Seleccionar dispositivo** (o clic derecho sobre el diagrama $\rightarrow$ *Seleccionar dispositivo*), elegir **`LOGO! 8.3` / `LOGO! 8.4`** (o familia `0BA2` / `LOGO! 24CE` con salidas a transistor).
3. En **Archivo $\rightarrow$ Propiedades $\rightarrow$ Comentarios / Nombres de E/S** (o menú **Edición $\rightarrow$ Nombres de conexiones**), cargar los nombres de las señales de la Tabla 1 para visualizarlos directamente sobre cada pin.

### Tabla 1: Asignación de Entradas, Salidas y Marca Interna

| Conector | Tipo en LSC | Etiqueta | Lógica Eléctrica (Seguridad Positiva) | Función |
|---|---|---|---|---|
| `I1` | Entrada Digital (NA) | `Start` | `1` al pulsar, `0` en reposo | Pulsador de marcha local |
| `I2` | Entrada Digital (NC) | `Stop_NC` | **`1` en reposo**, `0` al pulsar | Parada normal (evacúa $2{,}0\s$) |
| `I3` | Entrada Digital (NC) | `E_Stop_NC` | **`1` normal**, `0` golpe de emergencia | Corte instantáneo de emergencia |
| `I4` | Entrada Digital (NC) | `QM1_Aux_NC` | **`1` normal**, `0` disparo `-QM1` | Auxiliar `3RV2921-1M` (65-66) |
| `I5` | Entrada Digital (NA) | `S1_Entrada` | `1` pieza detectada | Sensor fotoeléctrico de entrada |
| `I6` | Entrada Digital (NA) | `S2_Salida` | `1` pieza en descarga | Fin de carrera salida / atasco |
| `Q1` | Salida Digital | `KM1_Cinta` | `1` energizada ($24\V_{\text{DC}}$) | Bobina contactor `-KM1` (con diodo volante) |
| `Q2` | Salida Digital | `Baliza_Verde` | `1` marcha activa | Piloto verde `-H1` |
| `Q3` | Salida Digital | `Baliza_Roja` | `1` emergencia, `-QM1` o bloqueo | Piloto rojo `-H2` |
| `Q4` | Salida Digital | `Bocina_Alarma` | Pulso $0{,}5\s$ ON / $0{,}5\s$ OFF | Bocina acústica `-H3` |
| `M1` | Marca Interna | `M_Marcha_Act` | Copia de `Q1` | Realimentación sin lazo algebraico |

> **Nota clave para Simulación (`F9`):** En la barra inferior de simulación, hacer clic derecho sobre **`I2`**, **`I3`** e **`I4`** $\rightarrow$ **Propiedades de simulación** $\rightarrow$ elegir **Interruptor** (y dejarlos activados en **`1`** antes de comenzar las pruebas, simulando contactos NC cerrados en reposo). Configurar **`I1`** como **Pulsador (contacto normalmente abierto)**.

---

## 2. Lista Exacta de Bloques FBD (`B001` a `B032`) y Parámetros

Insertar los bloques desde el árbol izquierdo (**Instrucciones $\rightarrow$ Constantes / Funciones Básicas GF / Funciones Especiales SF**) respetando **exactamente** la numeración para que el orden de evaluación coincida con el simulador unitario:

### Tabla 2: Catálogo de Bloques FBD

| Bloque | Categoría LSC | Nombre Exacto en LSC | Función Lógica | Parámetros Exactos |
|---|---|---|---|---|
| `B001` | GF (Básicas) | `AND` | Seguridad eléctrica base (`I3 & I4`) | — |
| `B002` | GF (Básicas) | `AND (flanco)` | Flanco positivo **solo** en `I1` | Conectar **únicamente** pin 1 a `I1` |
| `B003` | GF (Básicas) | `NOT` | `S2` despejado (`NOT I6`) | — |
| `B004` | GF (Básicas) | `NOT` | `Stop` pulsado (`NOT I2`) | — |
| `B005` | GF (Básicas) | `AND` | Cinta en marcha con `S2` ocupado | — |
| `B006` | SF (Temporizadores) | `Retardo a la conexión (TON)` | Detección de bloqueo / atasco | `T = 05:00 s` ($5{,}0\s$), Remanencia: OFF |
| `B007` | GF (Básicas) | `AND` | Flanco `Start` habilitado para rearme | — |
| `B008` | GF (Básicas) | `OR` | Solicitud manual reset bloqueo (`Stop` o `Start`) | — |
| `B009` | GF (Básicas) | `AND` | Reset efectivo bloqueo (exige `S2 == 0`) | — |
| `B010` | SF (Otros) | `Relé autoenclavador (RS)` | Enclavamiento de estado **BLOQUEO** | **Prioridad Reset** (por defecto en LSC), Remanencia: OFF |
| `B011` | GF (Básicas) | `NOT` | Sin bloqueo activo (`NOT B010`) | — |
| `B012` | GF (Básicas) | `AND` | Habilitación integral de seguridad (`Seg_OK`) | — |
| `B013` | GF (Básicas) | `AND` | Set de marcha (`Flanco I1 & I2 & Seg_OK & S2=0`) | — |
| `B014` | GF (Básicas) | `NOT` | Alarma / Falla o Bloqueo (`NOT B012`) | — |
| `B015` | GF (Básicas) | `OR` | Reset de marcha (`Stop` o `Falla/Bloqueo`) | — |
| `B016` | SF (Otros) | `Relé autoenclavador (RS)` | Biestable principal de **MARCHA** | **Prioridad Reset**, Remanencia: OFF |
| `B017` | SF (Temporizadores) | `Retardo a la desconexión (TOF)` | Evacuación de piezas tras `Stop` | `T = 02:00 s` ($2{,}0\s$), Remanencia: OFF |
| `B018` | SF (Otros) | `Relé autoenclavador (RS)` | Permiso seguro de evacuación (corta reenganche tras falla) | **Prioridad Reset**, Remanencia: OFF |
| `B019` | GF (Básicas) | `AND` | Corte final de seguridad sobre `Q1` | — |
| `B020` | SF (Temporizadores) | `Generador de impulsos asincrónico` | Bocina intermitente ante falla o bloqueo | `TH = 00:50 s` ($0{,}5\s$), `TL = 00:50 s` ($0{,}5\s$), `Inv = 0` |
| `B021` | GF (Básicas) | `AND (flanco)` | Flanco positivo de pieza en descarga `S2` | Conectar **únicamente** pin 1 a `I6` |
| `B022` | GF (Básicas) | `AND` | Contar `S2` solo con cinta en marcha (`M1`) | — |
| `B023` | SF (Contadores) | `Contador adelante/atrás` | Contador de **Piezas Evacuadas** (`B_cnt`) | `On = 999999`, `Off = 0`, `StartVal = 0`, `Dir = 0` |
| `B024` | GF (Básicas) | `AND (flanco)` | Flanco positivo de pieza en entrada `S1` | Conectar **únicamente** pin 1 a `I5` |
| `B025` | GF (Básicas) | `AND` | Contar `S1` solo con cinta en marcha (`M1`) | — |
| `B026` | SF (Contadores) | `Contador adelante/atrás` | Contador de **Piezas Ingresadas** | `On = 999999`, `Off = 0`, `StartVal = 0`, `Dir = 0` |
| `B027` | SF (Contadores) | `Contador horas de funcionamiento` | Horómetro acumulado de cinta (`B_hor`) | `MI = 1000 h`, Remanencia: ON |
| `B028` | SF (Otros) | `Texto de aviso` | Pantalla estado **EMERGENCIA** | **Prioridad = 10**, Destino: LOGO! + Web |
| `B029` | SF (Otros) | `Texto de aviso` | Pantalla estado **FALLA QM1** | **Prioridad = 9**, Destino: LOGO! + Web |
| `B030` | SF (Otros) | `Texto de aviso` | Pantalla estado **BLOQUEO** | **Prioridad = 8**, Destino: LOGO! + Web |
| `B031` | SF (Otros) | `Texto de aviso` | Pantalla estado **MARCHA** | **Prioridad = 2**, Destino: LOGO! + Web |
| `B032` | SF (Otros) | `Texto de aviso` | Pantalla estado **PARADA** | **Prioridad = 1**, Destino: LOGO! + Web |

> **Nota sobre `B028..B032` (Texto de Aviso):** En LOGO! Soft Comfort, todo bloque `Texto de aviso` necesita tener su salida conectada a una **Marca abierta** (`X` / `Conector abierto` o `M2..M6`) para que el compilador no reporte bloques sin salida. Configurar en las 4 líneas de cada texto:
> - Línea 1: `EST: <ESTADO>` (`EMERGENCIA` / `FALLA QM1` / `BLOQUEO` / `MARCHA` / `PARADA`)
> - Línea 2: `EV:<B023 Cnt> IN:<B026 Cnt>` (arrastrar parámetro *Contador* de `B023` y `B026`)
> - Línea 3: `HOR:<B027 OT>h <B027 MN>m` (arrastrar *OT* y *MN* de `B027`)
> - Línea 4: `LOGO! 24CE FBD`

---

## 3. Tabla Exacta de Conexiones (Pin a Pin)

Realizar el cableado siguiendo exactamente esta lista de conexiones:

### Tabla 3: Matriz de Cableado de Bloques FBD

| Bloque Destino | Pin | Señal / Bloque Origen | Observación |
|---|---|---|---|
| `B001` (`AND`) | `In1`, `In2` | `I3`, `I4` | Dejar pines 3-4 libres |
| `B002` (`AND flanco`) | `In1` | `I1` | **No conectar** `I2/I3/I4` aquí (evita rearranque automático) |
| `B003` (`NOT`) | `In` | `I6` | `S2 == 0` |
| `B004` (`NOT`) | `In` | `I2` | `Stop == 0` |
| `B005` (`AND`) | `In1`, `In2` | `M1`, `I6` | Usa marca `M1` para evitar lazo directo en LSC |
| `B006` (`TON`) | `Trg` | `B005` | Tiempo $5{,}0\s$ |
| `B007` (`AND`) | `In1`, `In2`, `In3` | `B002`, `I2`, `B001` | Rearme válido por `Start` |
| `B008` (`OR`) | `In1`, `In2` | `B004`, `B007` | `Stop` o nuevo `Start` |
| `B009` (`AND`) | `In1`, `In2` | `B003`, `B008` | Requiere `S2` despejado |
| `B010` (`RS`) | `S` / `R` | `B006` / `B009` | Latch de bloqueo (Reset prioritario) |
| `B011` (`NOT`) | `In` | `B010` | `1` si no hay bloqueo |
| `B012` (`AND`) | `In1`, `In2` | `B001`, `B011` | `Seg_OK` |
| `B013` (`AND`) | `In1`..`In4` | `B002`, `I2`, `B012`, `B003` | Condición completa de arranque |
| `B014` (`NOT`) | `In` | `B012` | Falla crítica o bloqueo |
| `B015` (`OR`) | `In1`, `In2` | `B004`, `B014` | Reset de marcha |
| `B016` (`RS`) | `S` / `R` | `B013` / `B015` | Biestable de marcha |
| `B017` (`TOF`) | `Trg` | `B016` | Evacuación $2{,}0\s$ |
| `B018` (`RS`) | `S` / `R` | `B016` / `B014` | Evita reenganche si `I3/I4` cae durante `TOF` |
| `B019` (`AND`) | `In1`, `In2`, `In3` | `B017`, `B018`, `B012` | Corte final de seguridad |
| `Q1`, `Q2`, `M1` | `In` | `B019` | Conectar `B019` a `Q1`, `Q2` y `M1` |
| `Q3` | `In` | `B014` | Baliza Roja ante `I3=0`, `I4=0` o bloqueo |
| `B020` (`Gen. Imp.`) | `En` | `B014` | `Inv` libre (0); salida de `B020` $\rightarrow$ **`Q4`** |
| `B021` (`AND flanco`) | `In1` | `I6` | Flanco de `S2` |
| `B022` (`AND`) | `In1`, `In2` | `B021`, `M1` | Solo cuenta si marcha está activa |
| `B023` (`Contador`) | `Cnt` | `B022` | `Dir` libre (Up), `R` libre (o `NI7`) |
| `B024` (`AND flanco`) | `In1` | `I5` | Flanco de `S1` |
| `B025` (`AND`) | `In1`, `In2` | `B024`, `M1` | Solo cuenta si marcha está activa |
| `B026` (`Contador`) | `Cnt` | `B025` | `Dir` libre (Up), `R` libre (o `NI7`) |
| `B027` (`Horómetro`) | `En` | `M1` | `R` conectado a estado bajo (`Low` / libre) |
| `B028` (`Texto`) | `En` | `NOT` auxiliar de `I3` (o invertir pin `En` con doble clic) | En LSC se puede invertir directamente el pin `En` (círculo negador) sobre `I3` |
| `B029` (`Texto`) | `En` | `I4` (pin `En` invertido) | Activo cuando `I4 == 0` |
| `B030` (`Texto`) | `En` | `B010` | Activo en bloqueo |
| `B031` (`Texto`) | `En` | `M1` | Activo en marcha |
| `B032` (`Texto`) | `En` | `M1` (pin `En` invertido) | Activo en parada |

> **Tip rápido en LSC:** Para no gastar bloques `NOT` en `B028`, `B029` y `B032`, hacer doble clic sobre el pin `En` del bloque `Texto de aviso` (o clic derecho $\rightarrow$ *Invertir conector*) para poner el punto de negación directamente sobre la patita de entrada.

---

## 4. Puente con Factory I/O (Opción A): Marcas de Red y Mapa VM

Para enlazar la lógica con el gemelo digital 3D en **Factory I/O** (Fase 4 de Valentino) mediante el driver **Siemens LOGO!** (servidor S7 local en puerto TCP `102`, TSAP `02.00`), se sustituyen o puentean las entradas/salidas con **Entradas de Red (`NI1..NI7`)**, **Salidas de Red (`NQ1..NQ4`)** y el **Mapeo de Parámetros VM** (`Herramientas -> Mapeo de parámetros VM`):

### Tabla 4: Mapa de Memoria Variable (VM) para Co-Simulación S7

| Variable del Proceso | Canal Físico | Marca de Red | Dirección VM | Tipo / Formato | Dirección de Flujo |
|---|---|---|---|---|---|
| Pulsador Marcha (`Start`) | `I1` | `NI1` | `V0.0` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Pulsador Parada (`Stop` NC) | `I2` | `NI2` | `V0.1` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Parada de Emergencia (`E-Stop` NC) | `I3` | `NI3` | `V0.2` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Auxiliar Guardamotor `-QM1` (NC) | `I4` | `NI4` | `V0.3` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Sensor Entrada `S1` (NA) | `I5` | `NI5` | `V0.4` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Sensor Descarga `S2` (NA) | `I6` | `NI6` | `V0.5` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Reset Remoto Contadores (opc.) | — | `NI7` | `V0.6` | Bit (Bool) | Factory I/O $\rightarrow$ LOGO! |
| Bobina `-KM1` (Marcha Cinta) | `Q1` | `NQ1` | `V1.0` | Bit (Bool) | LOGO! $\rightarrow$ Factory I/O |
| Baliza Verde (`-H1`) | `Q2` | `NQ2` | `V1.1` | Bit (Bool) | LOGO! $\rightarrow$ Factory I/O |
| Baliza Roja (`-H2`) | `Q3` | `NQ3` | `V1.2` | Bit (Bool) | LOGO! $\rightarrow$ Factory I/O |
| Bocina Acústica (`-H3`) | `Q4` | `NQ4` | `V1.3` | Bit (Bool) | LOGO! $\rightarrow$ Factory I/O |
| Piezas Evacuadas (`B023.Cnt`) | Interno | — | `VW2` | Word (16 bits) | LOGO! $\rightarrow$ Web / FIO |
| Piezas Ingresadas (`B026.Cnt`) | Interno | — | `VW4` | Word (16 bits) | LOGO! $\rightarrow$ Web / FIO |
| Horas de Marcha (`B027.OT`) | Interno | — | `VW6` | Word (16 bits) | LOGO! $\rightarrow$ Web / FIO |
| Minutos Residuales (`B027.MN`) | Interno | — | `VW8` | Word (16 bits) | LOGO! $\rightarrow$ Web / FIO |
| Código de Estado del Sistema | Interno | — | `VW10` | Word (16 bits) | LOGO! $\rightarrow$ Web / FIO (`0..4`) |

> **Nota de puenteo limpio:** En la versión para Factory I/O, si se desea conservar compatibilidad simultánea con pruebas locales `F9`, se puede utilizar un selector `V0.7` (`Modo_FIO`) o directamente reemplazar `I1..I6` por `NI1..NI6` en el archivo `.lsc` de co-simulación, añadiendo en paralelo las bobinas `NQ1..NQ4` conectadas a las mismas salidas de `B019`, `B014` y `B020`.

---

## 5. Secuencia de Pruebas en Simulación (`F9`) de LOGO! Soft Comfort

Presionar **`F9`** (o el icono **SIM**) en LOGO! Soft Comfort. Verificar que `I2 = 1`, `I3 = 1`, `I4 = 1`, `I1 = 0`, `I5 = 0`, `I6 = 0` antes de iniciar:

1. **Prueba 1 — Arranque normal y retención:**
   - Pulsar y soltar `I1` (`0 -> 1 -> 0`).
   - **Resultado esperado:** `Q1 = 1`, `Q2 = 1`, `Q3 = 0`, `Q4 = 0`. Al soltar `I1`, `Q1` permanece en `1`. Display: `EST: MARCHA`.
2. **Prueba 2 — Parada normal con evacuación ($2{,}0\s$):**
   - Con `Q1 = 1`, pasar `I2` a `0` y volver a `1`.
   - **Resultado esperado:** `B016` cae a `0` al instante, pero `B017 (TOF)` sostiene `Q1 = 1` y `Q2 = 1` exactamente durante **$2{,}0\s$**, luego pasan a `0`. Display cambia a `EST: PARADA`.
3. **Prueba 3 — Corte instantáneo por Emergencia (`I3 = 0`):**
   - Arrancar nuevamente (`I1`). Pasar `I3` a `0`.
   - **Resultado esperado:** `Q1` y `Q2` caen a `0` **instantáneamente** (sin esperar $2{,}0\s$); `Q3 = 1` constante; `Q4` oscila $0{,}5\s$ ON / $0{,}5\s$ OFF. Display: `EST: EMERGENCIA`.
4. **Prueba 4 — Corte instantáneo por Guardamotor `-QM1` (`I4 = 0`):**
   - Restaurar `I3 = 1`, arrancar (`I1`), luego pasar `I4` a `0`.
   - **Resultado esperado:** Corte inmediato de `Q1` y `Q2`, `Q3 = 1`, `Q4` intermitente. Display: `EST: FALLA QM1`.
5. **Prueba 5 — Inhibición de rearranque automático con `I1` mantenido:**
   - Mantener `I1 = 1` mientras `I3 = 0` (o `I4 = 0`).
   - Liberar `I3 = 1` (y `I4 = 1`) **sin soltar `I1`**.
   - **Resultado esperado:** `Q1` **permanece en `0`** gracias a `B002` (`AND` de flanco solo en `I1`). Soltar `I1` (`0`) y volver a pulsarlo (`1`): recién entonces arranca `Q1`.
6. **Prueba 6 — Bloqueo / Atasco en `S2` ($\ge 5{,}0\s$) y rearme manual:**
   - Con cinta en marcha (`Q1 = 1`), activar `I6 = 1` (`S2`) durante más de $5{,}0\s$.
   - **Resultado esperado:** Al cumplirse $5{,}0\s$ en `B006`, se enclava `B010`, cae `Q1 = 0`, enciende `Q3 = 1`, `Q4` pulsa $0{,}5\s$ ON / $0{,}5\s$ OFF. Display: `EST: BLOQUEO`.
   - Pasar `I6` a `0` (despejar pieza): el bloqueo **no** se borra ni arranca solo. Pulsar `I1` (`0 -> 1`) o `I2` (`1 -> 0 -> 1`) para confirmar rearme manual controlado.
7. **Prueba 7 — Conteo de piezas y horómetro:**
   - Con `Q1 = 1`, pulsar `I5` (`S1`) 3 veces y `I6` (`S2`) 3 veces (pulsos $< 5\s$).
   - **Resultado esperado:** `B026 = 3`, `B023 = 3`, `B027` incrementa tiempo de operación. El display muestra `EV:0003 IN:0003`.

---

## 6. Lista de Capturas Requeridas para el Informe

Guardar las capturas de pantalla de LOGO! Soft Comfort dentro de la carpeta **`fase3_logo/capturas/`** con estos nombres exactos:

1. `fase3_logo/capturas/01_fbd_completo.png` — Vista general del diagrama FBD completo (`B001..B032`) en modo edición.
2. `fase3_logo/capturas/02_sim_reposo.png` — Simulación `F9` en reposo (`I2=I3=I4=1`, `Q1..Q4=0`).
3. `fase3_logo/capturas/03_sim_marcha.png` — Simulación `F9` en marcha sostenida (`Q1=1`, `Q2=1`, línea roja energizada).
4. `fase3_logo/capturas/04_sim_evacuacion_2s.png` — Simulación `F9` tras pulsar `I2=0` mostrando el conteo activo del `TOF` (`B017`) manteniendo `Q1=1`.
5. `fase3_logo/capturas/05_sim_emergencia_i3.png` — Corte instantáneo por `I3=0` con `Q3=1`, `Q4` pulsante y display `EMERGENCIA`.
6. `fase3_logo/capturas/06_sim_falla_qm1_i4.png` — Disparo de guardamotor `I4=0` con `Q3=1` y display `FALLA QM1`.
7. `fase3_logo/capturas/07_sim_bloqueo_s2_5s.png` — Disparo de bloqueo por `S2` (`I6=1`) $\ge 5\s$ con `B010` enclavado, `Q3=1`, `Q4` intermitente y display `BLOQUEO`.
8. `fase3_logo/capturas/08_mapeo_vm.png` — Ventana *Herramientas $\rightarrow$ Mapeo de parámetros VM* mostrando `VW2..VW10`.
