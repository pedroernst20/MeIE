# Guía de Co-Simulación 3D en Factory I/O (Opción A — Windows)

Esta guía está diseñada para que Valentino ejecute en **Windows** la puesta en marcha virtual (*Virtual Commissioning*) entre **Factory I/O** y el **Controlador Virtual Siemens LOGO! 24CE** (`fase4_factoryio/plc_virtual_factoryio.py`), **sin instalar librerías externas de Python** y **sin requerir hardware físico ni TIA Portal**.

---

## 1. Arquitectura de Conexión (Software-in-the-Loop)

Debido a que la versión Demo / simulación `F3` de LOGO! Soft Comfort no habilita comunicación externa por red sin un PLC físico, el script `plc_virtual_factoryio.py` ejecuta exactamente los mismos **32 bloques FBD (`B001`–`B032`)** ya validados en la Fase 3 (`fase3_logo/simulador_logica_logo.py`) y levanta simultáneamente:
1. Un **Servidor Modbus TCP/IP** en `127.0.0.1:502` al cual se conecta el driver **Modbus TCP/IP Client** de Factory I/O.
2. Un **Servidor Web HTTP de Telemetría** en `http://127.0.0.1:8080` con réplica del display LCD $4\times16$, LEDs de I/O, botón interactivo de disparo del guardamotor `-QM1`, medidor de latencia real ($\text{ms}$) y registro de alarmas.

---

## 2. Armado de la Escena 3D en Factory I/O

Crear una escena nueva en Factory I/O e insertar los siguientes elementos desde la paleta de componentes:

| Categoría en Factory I/O | Elemento 3D exacto | Etiqueta sugerida | Rol en el sistema |
| :--- | :--- | :--- | :--- |
| **Stations / Conveyors** | `Belt Conveyor (6 m)` *(o `4 m`)* | `Conveyor_M1` | Cinta transportadora accionada por motor `M1` (`Q1`) |
| **Items** | `Emitter` (cajas medianas) | `Emitter_In` | Generador de cajas en el extremo de entrada |
| **Items** | `Remover` | `Remover_Out` | Retiro de cajas en descarga *(desactivar temporalmente para simular atasco)* |
| **Sensors** | `Diffuse Sensor` *(o `Retroreflective Sensor`)* | `S1_Entrada` | Sensor fotoeléctrico entrada (`-B1`, conectado a `I5`) |
| **Sensors** | `Diffuse Sensor` *(o `Limit Switch`)* | `S2_Salida` | Sensor de descarga (`-B2`, conectado a `I6`) |
| **Operators** | `Control Panel` (columna + gabinete) | `Tablero_Local` | Soporte de pulsadores y balizas |
| **Operators** | `Start Button` (pulsador verde NA) | `S1_Start` | Marcha local (`I1`) |
| **Operators** | `Stop Button` (pulsador rojo NC) | `S2_Stop` | Parada normal con evacuación $2\text{ s}$ (`I2`, nativo NC) |
| **Operators** | `Emergency Stop` (seta roja NC) | `S0_EStop` | Parada de emergencia instantánea (`I3`, nativo NC) |
| **Warning Devices** | `Stack Light` (`Green` + `Red`) *(o 2 `Indicator Light`)* | `H1_Verde`, `H2_Roja` | Baliza marcha (`Q2`) y falla/alarma (`Q3`) |
| **Warning Devices** | `Siren` *(o `Horn`)* | `H3_Bocina` | Alarma sonora intermitente por bloqueo/falla (`Q4`) |

> **Tip para ensayar el bloqueo de 5 s (`S2`):** ubicá el sensor `S2_Salida` justo antes del `Remover`. Para provocar un atasco controlado, seleccioná el `Remover` y presioná **Force -> Off** (o arrastrá una caja frente a `S2` durante más de $5\text{ s}$).

---

## 3. Arranque del PLC Virtual en Windows

1. Abrir **PowerShell** o **CMD** en la carpeta raíz del proyecto (`tp final`).
2. Ejecutar el servidor (solo usa Python 3 estándar, sin `pip install`):
   ```bat
   python fase4_factoryio\plc_virtual_factoryio.py --i4-bypass
   ```
   > **¿Por qué `--i4-bypass`?** Si en la escena 3D de Factory I/O no agregás un interruptor físico para simular el contacto auxiliar del guardamotor `-QM1` (`Coil 3`), Factory I/O enviará `0` en esa posición. Con `--i4-bypass`, el canal Modbus de `I4` queda en `1` (reposo normal) y podés **disparar y rearmar `-QM1` directamente con el botón rojo de la interfaz web** en `http://127.0.0.1:8080`.
   > *(Si agregás un `Selector Switch` NC para `-QM1` conectado a `Coil 3`, podés omitir `--i4-bypass`.)*
3. Abrir el navegador en **`http://127.0.0.1:8080`** y verificar que aparezca el display LCD del LOGO! indicando `EST: PARADA`.

---

## 4. Configuración del Driver Modbus TCP/IP Client en Factory I/O

En Factory I/O, ir a **`File -> Drivers`** (o presionar `F4`) y seleccionar **`Modbus TCP/IP Client`**:

### 4.1 Parámetros en `Configuration`
1. **Host:** `127.0.0.1`
2. **Port:** `502`
3. **Slave ID:** `1`
4. **Read Digital:** seleccionar **`Inputs`** *(usa Function Code `02` para leer `Q1..Q4` sin colisión de direcciones con los Coils de entrada)*.
5. **I/O Points:**
   - **Digital Inputs** *(sensores y pulsadores escritos por Factory I/O vía Coils FC05/FC15)*:
     * `Offset`: **`0`**
     * `Count`: **`6`** *(expone `Coil 0` .. `Coil 5`)*
   - **Digital Outputs** *(actuadores leídos por Factory I/O vía Discrete Inputs FC02)*:
     * `Offset`: **`0`**
     * `Count`: **`4`** *(expone `Input 0` .. `Input 3`)*
   - *(Opcional — telemetría en display 3D)* **Read Register:** `Input Registers`, `Offset = 0`, `Count = 5`.

### 4.2 Tabla de Mapeo Exacto en el Driver

Conectar cada bloque de Factory I/O en la pantalla de Drivers siguiendo esta tabla:

| Dirección Modbus | Área / FC | Canal LOGO! | Etiqueta Factory I/O | Lógica / Polaridad |
| :--- | :--- | :--- | :--- | :--- |
| **`Coil 0`** | `0x` (FC05/15) | `I1` (NA) | `S1_Start` | `1` al presionar |
| **`Coil 1`** | `0x` (FC05/15) | `I2` (NC) | `S2_Stop` | `1` reposo, `0` al presionar *(nativo NC en Factory I/O)* |
| **`Coil 2`** | `0x` (FC05/15) | `I3` (NC) | `S0_EStop` | `1` normal, `0` al pulsar seta *(nativo NC)* |
| **`Coil 3`** | `0x` (FC05/15) | `I4` (NC) | *(Opcional o Web HMI)* | `1` normal, `0` disparo `-QM1` *(usar `--i4-bypass` + botón Web)* |
| **`Coil 4`** | `0x` (FC05/15) | `I5` (NA) | `S1_Entrada` | `1` al detectar caja entrante |
| **`Coil 5`** | `0x` (FC05/15) | `I6` (NA) | `S2_Salida` | `1` al detectar caja en descarga |
| **`Input 0`** | `1x` (FC02) | `Q1` | `Conveyor_M1` | `1` marcha cinta transportadora |
| **`Input 1`** | `1x` (FC02) | `Q2` | `H1_Verde` | `1` baliza verde encendida |
| **`Input 2`** | `1x` (FC02) | `Q3` | `H2_Roja` | `1` baliza roja falla/emergencia/bloqueo |
| **`Input 3`** | `1x` (FC02) | `Q4` | `H3_Bocina` | Pulso `0.5 s ON / 0.5 s OFF` ante alarma |

6. Presionar **`Connect`** en la parte superior del driver y verificar el ícono **tilde verde** de conexión establecida.

---

## 5. Secuencia de Ensayos y Capturas Obligatorias

Pasar Factory I/O a modo **Play** (`F5`) con el navegador abierto al lado (o en segundo monitor) y ejecutar:

1. **Marcha normal y conteo de piezas:**
   - Pulsar `S1_Start`. Verificar arranque de `Conveyor_M1`, baliza `H1_Verde` encendida, y aumento de contadores `IN` y `EV` en la web al pasar cajas por `S1_Entrada` y `S2_Salida`.
2. **Parada normal con evacuación ($2{,}0\text{ s}$):**
   - Pulsar `S2_Stop`. Comprobar que la cinta continúa moviéndose exactamente $2{,}0\text{ s}$ adicionales para evacuar la última caja y luego se detiene suavemente.
3. **Parada de emergencia instantánea:**
   - Con la cinta en marcha (o durante la evacuación de $2\text{ s}$), presionar `S0_EStop`. Comprobar corte inmediato, baliza `H2_Roja` y bocina `H3_Bocina` intermitente. Liberar la seta y verificar que no arranca sola.
4. **Disparo de guardamotor `-QM1` desde HMI Web:**
   - Con la cinta en marcha, hacer clic en **"Disparar Guardamotor -QM1"** en `http://127.0.0.1:8080`. Verificar parada instantánea en Factory I/O y mensaje `EST: FALLA QM1` en el LCD virtual. Rearmar desde el botón verde web y reanudar con `S1_Start`.
5. **Atasco en descarga ($\ge 5{,}0\text{ s}$):**
   - Mantener una caja obstruyendo `S2_Salida` durante $5{,}0\text{ s}$ continuos. Comprobar parada automática por `BLOQUEO`, alarma `H2_Roja` + `H3_Bocina`, despeje de la caja y rearme manual con `S1_Start`.

### Lista exacta de capturas a guardar en `fase4_factoryio/capturas/`
Guardar los siguientes 4 archivos `.png` (el informe LaTeX los insertará automáticamente al compilar):
1. `fase4_factoryio/capturas/01_escena_3d_marcha.png` — Escena 3D completa en operación normal (`Conveyor_M1` transportando cajas, `H1_Verde` encendida).
2. `fase4_factoryio/capturas/02_evacuacion_parada.png` — Instante tras pulsar `S2_Stop` con caja evacuándose hacia `S2_Salida` / parada completada.
3. `fase4_factoryio/capturas/03_emergencia_bloqueo.png` — Estado de emergencia o bloqueo en escena 3D (`H2_Roja` encendida, cinta detenida).
4. `fase4_factoryio/capturas/04_telemetria_web.png` — Navegador en `http://127.0.0.1:8080` mostrando el LCD 4x16, LEDs activos, latencia `< 50 ms` y log de eventos.
