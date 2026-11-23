# Guía Práctica de Armado y Simulación en CADe_SIMU (Fase 2 — Versión en Inglés)

Esta guía paso a paso permite armar y simular en **15 minutos** los circuitos normalizados de **potencia trifásica ($380\text{ V}_{\text{AC}}$)** y **mando en tensión de seguridad ($24\text{ V}_{\text{DC}}$)** correspondientes al accionamiento directo (DOL) de la cinta transportadora ($M_1 = 3{,}0\text{ kW}$, $I_n = 6{,}62\text{ A}$) bajo arquitectura de **2 componentes (IEC 60947-4-1 Coordinación Tipo 2)**.

> **Idioma de la interfaz:** Todos los nombres de barras y componentes están escritos **exactamente como aparecen en inglés** en tu versión de CADe_SIMU v3.0 (con la traducción en español entre paréntesis para referencia).

---

## 0. Controles Básicos de CADe_SIMU (Si nunca lo usaste)

Antes de empezar a dibujar, tené a mano estos 6 comandos básicos:

1. **Colocar un componente en la hoja:**
   - Hacé **1 clic** en la categoría de la barra superior (por ejemplo, **`Motors`**). Justo debajo se desplegarán los sub-íconos de esa categoría.
   - Hacé **1 clic** en el símbolo que necesitás (por ejemplo, **`Three-phase motor`**) y luego **1 clic** sobre la hoja blanca donde quieras ubicarlo.
   - Al terminar de ubicarlo, apretá **`Esc`** o **clic derecho** para soltar la herramienta y volver al cursor normal de flecha *(si no, cada clic seguirá pegando copias del componente)*.
2. **Cómo cambiar el nombre (`Name:`), color o bornes de un componente:**
   - Asegurate de estar con el cursor de flecha normal (apretá **`Esc`**).
   - Hacé **doble clic izquierdo** justo encima del componente en la hoja.
   - Se abrirá la ventana **`Edit`**:
     - **Nombre:** en el campo **`Name:`**, borrá el texto que viene por defecto (ej. `-Q`, `-KM`, `-S`) y escribí exactamente la etiqueta de nuestra tabla (ej. `QM1`, `KM1`, `S1`, `H1`).
     - **Números de bornes (opcional):** en la misma ventana podés editar `Connection 1:`, `Connection 2:`, etc. (por ejemplo `65` y `66` en el contacto auxiliar NC de `QM1`).
     - **Color de luces piloto (`Pilot signal`):** en esa misma ventana **`Edit`** marcá el color deseado (**Green** para `H1`, **Red** para `H2`).
   - Presioná **`OK`**.
3. **Mover, rotar o borrar un componente:**
   - **Mover:** con el cursor de flecha (`Esc`), clic sostenido sobre el símbolo y arrastrar.
   - **Rotar:** 1 clic para seleccionarlo y luego clic en los botones **`Turn right`** / **`Turn left`** (flechas curvas en la barra superior; muy útil para orientar el diodo `D1`).
   - **Borrar:** 1 clic sobre el símbolo o cable y presioná la tecla **`Supr` / `Delete`**.
4. **Cómo cablear correctamente (sin falsos contactos):**
   - Seleccioná el tipo de cable en **`Cables and Connections`**.
   - Hacé **clic sostenido** empezando **exactamente en la puntita del borne** del primer símbolo y soltá **exactamente en la puntita del borne** del segundo símbolo (nunca cruces el cable por arriba de un símbolo).
   - En cualquier derivación en **"T"** (un cable que sale de la mitad de otro), poné siempre el ícono de punto negro (**`Connection`** en `Cables and Connections`).
5. **Simular y volver a editar:**
   - **Simular:** clic en el botón verde **Play (`Simulation`)** de la barra superior. Mientras simula, podés hacer clic sobre `QM1`, `F1`, `S1`, `S2`, `S0` para accionarlos, pero **no podés mover ni editar componentes**.
   - **Volver a editar:** clic en el botón rojo **Stop (■)** al lado del Play verde.
6. **Zoom y cierre seguro en Linux:**
   - Usá las lupas **`+`** / **`-`** de la barra superior para acercar o alejar la hoja.
   - Para cerrar CADe_SIMU en Linux sin que quede colgado, cerrá primero la subventana interna del dibujo y después la ventana principal.

---

## 1. Inicio Rápido del Simulador y Configuración de Hoja (Minutos 0–2)

1. Abrir una terminal dentro de `software/cadesimu/` y ejecutar:
   ```bash
   ./abrir_cadesimu.sh
   ```
   *(Empaqueta **CADe_SIMU v3.0** sobre Linux mediante Wine).*
2. Cuando pida la clave de acceso, ingresar **`4962`** y presionar **`OK`**.
3. Configurar la hoja para visualizar ambos circuitos lado a lado sin compresión:
   - Ir a **`File` $\rightarrow$ `Configuration`** (o ícono de configuración en la barra superior).
   - Seleccionar formato **A3 Horizontal** (o **A4 Horizontal** si se prefiere) y verificar que la rejilla (**Grid**) esté activa para alinear bornes verticalmente.
4. Guardar inmediatamente el archivo en `fase2_cadesimu/` usando **`File` $\rightarrow$ `Save as...`** (por ejemplo, `fase2_cadesimu/potencia_mando_cinta.cad`).

---

## 2. Convenciones Críticas y Nota Técnica de Aparamenta

### 2.1 Regla de oro de CADe_SIMU para vinculación al simular
En CADe_SIMU, la vinculación física entre un órgano de potencia y su bobina o contacto auxiliar **depende exclusivamente de que ambos tengan exactamente el mismo texto en `Name:`** (respetando mayúsculas, minúsculas y sin espacios extra).
- **Recomendación práctica:** en la ventana **`Edit` $\rightarrow$ `Name:`**, escribí las etiquetas **sin guion inicial** (`QM1`, `KM1`, `F1`, `M1`, `S0`, `S1`, `S2`, `B1`, `B2`, `D1`, `H1`, `H2`, `H3`) para evitar que las cajas de texto pequeñas recorten caracteres. En el informe LaTeX se respeta la designación IEC 81346 con guion (`-QM1`, `-KM1`, etc.).

### 2.2 Designación `-QM1` y Nota Técnica `3RV2921-1M` vs. `3RV2901-1E`
- **Designación `-QM1` (IEC 81346):** Se renombra el guardamotor de `Q1` (usado provisoriamente en el anteproyecto) a **`-QM1`** para evitar colisión de identificadores con la salida digital **`Q1`** del PLC Siemens LOGO! 24CE.
- **Bloque señalizador de disparo (`3RV2921-1M` vs. `3RV2901-1E`):**
  - En el anteproyecto se citó el bloque auxiliar transversal `3RV2901-1E` (`1 NA + 1 NC`, bornes `13-14 / 21-22`), el cual conmuta tanto por maniobra manual de la perilla como por disparo.
  - En la ingeniería de detalle se especifica el **bloque señalizador de disparo `3RV2921-1M`** (montaje lateral izquierdo, bornes `57-58` NA / **`65-66` NC**), dedicado exclusivamente a indicar disparos por sobrecarga o cortocircuito hacia la entrada **`I4`** del LOGO! 24CE bajo lógica de **seguridad positiva (*fail-safe*)**: en reposo sin falla el contacto `65-66` está cerrado (`I4 = 1`); ante disparo por falla se abre (`I4 = 0`), cortando instantáneamente `Q1` y encendiendo la baliza roja `Q3`.
  - **Truco clave en CADe_SIMU v3.0:** para que el contacto auxiliar de mando abra/cierre automáticamente cuando hacés clic sobre el guardamotor **`Magnetothermic switch III`** (`Name: QM1`), usá **`NC contact`** (de la barra **`Auxiliary contacts, timed Contacts`**) y ponele exactamente **`Name: QM1`** (y si querés el aviso de baliza roja en Variante B, un **`NO contact`** con `Name: QM1`). *(Nota: no uses `NC Auxiliary heat relay` porque ese solo se vincula al bloque `Thermal Relay` y no al `Magnetothermic switch III`).*

---

## 3. Ubicación Exacta de Símbolos en la Barra de Herramientas (Nombres en Inglés)

Al pasar el mouse por encima de cada botón de la fila superior de CADe_SIMU v3.0 aparece su nombre en inglés (tooltip). La Tabla 1 lista exactamente qué barra abrir y qué ícono elegir:

| Barra Superior (Inglés)                                | Sub-ícono exacto en Inglés *(traducción)*                                                                                                              | Cant. | Escribir en `Name:`                | Bornes (`Connection`)  | Función en el Proyecto                                                                                                               |
| :----------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------- | :---: | :--------------------------------- | :--------------------- | :----------------------------------------------------------------------------------------------------------------------------------- |
| **`Power feedings`** *(Alimentaciones)*                | **`Power L1+L2+L3+PE`** *(Trifásica + PE)*                                                                                                             |   1   | `L1 L2 L3 PE`                      | —                      | Cabecera de fuerza motriz $3 \times 380\text{ V}_{\text{AC}} / 50\text{ Hz}$                                                         |
| **`Power feedings`**                                   | **`Power F+N`** *(o `Phase power` + `Power Neutro`)*                                                                                                   |   1   | `L`, `N`                           | —                      | Entrada $230\text{ V}_{\text{AC}}$ hacia fuente de comando                                                                           |
| **`Power feedings`**                                   | **`Power supply`** *(Fuente AC/DC)* o **`Positive power`** (`+`) + **`Negative power`** (`-`)                                                          | 1 c/u | `+24V`, `0V`                       | `+`, `-`               | Barras de mando en $24\text{ V}_{\text{DC}}$ (`LOGO!Power 6EP3332`)                                                                  |
| **`Automatic, Magnetothermic`** *(Automáticos)*        | **`Magnetothermic switch III`** *(Guardamotor 3P)*                                                                                                     |   1   | `QM1`                              | `1-2`, `3-4`, `5-6`    | Siemens `3RV2011-1HA10` ($5{,}5\text{–}8{,}0\text{ A}$, calibrado $6{,}6\text{ A}$)                                                  |
| **`Automatic, Magnetothermic`**                        | **`Automatic switch II`** *(o `Magnetothermic switch II`, 2P)*                                                                                         |   1   | `F1`                               | `1-2`, `3-4`           | PIA Siemens `5SY4202-7` ($2\text{ A}$ curva C) para comando                                                                          |
| **`Contactors, Switches`** *(Contactores)*             | **`Contactor III`** *(Contactor tripolar de potencia)*                                                                                                 |   1   | `KM1`                              | `1-2`, `3-4`, `5-6`    | Siemens `3RT2016-1BB41` ($9\text{ A}$ AC-3)                                                                                          |
| **`Motors`** *(Motores)*                               | **`Three-phase motor`** *(Motor trifásico con PE)*                                                                                                     |   1   | `M1`                               | `U1`, `V1`, `W1`, `PE` | Motor cinta $3{,}0\text{ kW}$, $380\text{ V}$, $50\text{ Hz}$, $4\text{ polos}$                                                      |
| **`Auxiliary contacts, timed Contacts`** *(Contactos)* | **`NC contact`** *(Contacto auxiliar NC)*                                                                                                              |   1   | `QM1`                              | `65`, `66`             | Auxiliar disparo `3RV2921-1M` hacia entrada `I4`                                                                                     |
| **`Auxiliary contacts, timed Contacts`**               | **`NO contact`** *(Contacto auxiliar NA — solo Variante B)*                                                                                            |   2   | `KM1` (retención) y `QM1` (alarma) | `13-14` / `57-58`      | Autorretención de marcha (`KM1`) y disparo de baliza roja (`QM1`)                                                                    |
| **`Drive button`** *(Accionamientos)*                  | **`Push button`** *(Pulsador NA)*                                                                                                                      |   1   | `S1`                               | `13`, `14`             | Pulsador Marcha Local (`Start`) $\rightarrow$ `I1`                                                                                   |
| **`Drive button`**                                     | **`NC button`** *(Pulsador NC)*                                                                                                                        |   1   | `S2`                               | `11`, `12`             | Pulsador Parada Local (`Stop`) $\rightarrow$ `I2`                                                                                    |
| **`Drive button`**                                     | **`NC button mushroom`** *(Pulsador seta emergencia NC)*                                                                                               |   1   | `S0`                               | `11`, `12`             | Parada de Emergencia golpe de puño $\rightarrow$ `I3` *(en Variante B podés usar `NO-NC button mushroom` para activar también `H2`)* |
| **`Detectors`** *(Detectores)*                         | **`NO Capacitive detector`** o **`NO Inductive detector`** *(PNP NA)*                                                                                  |   1   | `B1`                               | `+`, `-`, `NO`         | Sensor Fotoeléctrico Entrada (`S1`) $\rightarrow$ `I5`                                                                               |
| **`Drive button`**                                     | **`NO limit`** *(Final de carrera NA)*                                                                                                                 |   1   | `B2`                               | `13`, `14`             | Sensor Fin de Carrera Salida (`S2`) $\rightarrow$ `I6`                                                                               |
| **`Coils and Signals`** *(Bobinas y Señalizaciones)*   | **`Coil contactor, relay`** *(Bobina de contactor)*                                                                                                    |   1   | `KM1`                              | `A1`, `A2`             | Bobina $24\text{ V}_{\text{DC}}$ contactor principal $\leftarrow$ `Q1`                                                               |
| **`Power feedings`** *(o **`Power`**)*                 | **`Diode`** *(Diodo rectificador)*                                                                                                                     |   1   | `D1`                               | `K`, `A`               | Diodo volante `3RT2916-1DG00` en antiparalelo sobre `KM1`                                                                            |
| **`Coils and Signals`**                                | **`Pilot signal`** *(Piloto luminoso — doble clic $\rightarrow$ `Green`)*                                                                              |   1   | `H1`                               | `X1`, `X2`             | Baliza Verde Marcha $\leftarrow$ `Q2`                                                                                                |
| **`Coils and Signals`**                                | **`Pilot signal`** *(Piloto luminoso — doble clic $\rightarrow$ `Red`)*                                                                                |   1   | `H2`                               | `X1`, `X2`             | Baliza Roja Falla/Alarma $\leftarrow$ `Q3`                                                                                           |
| **`Coils and Signals`**                                | **`Buzzer`** o **`Horn`** *(Zumbador / Bocina)*                                                                                                        |   1   | `H3`                               | `X1`, `X2`             | Bocina Bloqueo de cinta $\leftarrow$ `Q4`                                                                                            |
| **`Cables and Connections`** *(Cables y Conexiones)*   | **`Vertical wire III`** / **`Phase wire`** / **`Neutral wire`** / **`Protection wire`** / **`Positive wire`** / **`Negative wire`** / **`Connection`** |   —   | —                                  | —                      | Trazado de fuerza y comando + punto negro en nodos en "T"                                                                            |

> **Atención sobre `Cables and Connections`:** En CADe_SIMU, dos cables que se cruzan o tocan en "T" **NO quedan unidos eléctricamente** a menos que exista un punto de conexión (**`Connection`**, ícono del punto negro) o que el cable termine exactamente en el borne de un componente.

---

## 4. Armado Paso a Paso (Minutos 2–13)

### Paso 1: Circuito de Fuerza Trifásica (lado izquierdo de la hoja, Minutos 2–6)
1. Ir a **`Power feedings`** e insertar **`Power L1+L2+L3+PE`** arriba a la izquierda.
2. Debajo, ir a **`Automatic, Magnetothermic`**, colocar **`Magnetothermic switch III`**, apretar `Esc`, hacer **doble clic** $\rightarrow$ en `Name:` escribir **`QM1`** $\rightarrow$ `OK`.
3. Debajo de `QM1`, ir a **`Contactors, Switches`**, colocar **`Contactor III`**, apretar `Esc`, **doble clic** $\rightarrow$ `Name:` **`KM1`** $\rightarrow$ `OK`.
4. Debajo de `KM1`, ir a **`Motors`**, colocar **`Three-phase motor`**, apretar `Esc`, **doble clic** $\rightarrow$ `Name:` **`M1`** $\rightarrow$ `OK`.
5. Ir a **`Cables and Connections`**:
   - Usar **`Vertical wire III`** (traza las 3 fases a la vez) o **`Phase wire`** (una por una) para unir:
     * `L1` $\rightarrow$ borne `1` de `QM1` $\rightarrow$ borne `2` de `QM1` $\rightarrow$ borne `1` de `KM1` $\rightarrow$ borne `2` de `KM1` $\rightarrow$ `U1` de `M1`.
     * `L2` $\rightarrow$ borne `3` de `QM1` $\rightarrow$ borne `4` de `QM1` $\rightarrow$ borne `3` de `KM1` $\rightarrow$ borne `4` de `KM1` $\rightarrow$ `V1` de `M1`.
     * `L3` $\rightarrow$ borne `5` de `QM1` $\rightarrow$ borne `6` de `QM1` $\rightarrow$ borne `5` de `KM1` $\rightarrow$ borne `6` de `KM1` $\rightarrow$ `W1` de `M1`.
   - Usar **`Protection wire`** (línea discontinua verde-amarilla) para unir directamente el borne `PE` superior con el borne `PE` de `M1`, rodeando por la izquierda sin atravesar `QM1` ni `KM1`.

### Paso 2: Alimentación del Circuito de Mando $24\text{ V}_{\text{DC}}$ (zona central, Minutos 6–8)
1. En **`Power feedings`**, colocar **`Power F+N`** (o `Phase power` + `Power Neutro`).
2. En **`Automatic, Magnetothermic`**, insertar **`Automatic switch II`** (o `Magnetothermic switch II`), **doble clic** $\rightarrow$ `Name:` **`F1`** $\rightarrow$ `OK`. Unir `L` al borne `1` con `Phase wire` y `N` al borne `3` con `Neutral wire`.
3. Debajo de `F1`, insertar **`Power supply`** (desde `Power feedings`, conectando `L` y `N` a los bornes `2` y `4` de `F1`) — o directamente colocar **`Positive power`** (`+24V`) y **`Negative power`** (`0V`) si preferís un plano más limpio. Trazar una línea horizontal superior con **`Positive wire`** (rojo, `+24V`) y una línea horizontal inferior con **`Negative wire`** (azul, `0V`).

### Paso 3: Circuito de Mando $24\text{ V}_{\text{DC}}$ (zona derecha, Minutos 8–12)

> **¿Cuál variante elegir?** Para tu **CADe_SIMU v3.0**, te recomiendo la **Variante B (Mando eléctrico equivalente)** porque **se simula en vivo en el acto** (haciendo clic en `S1`, `S2`, `S0` y `QM1` ves girar el motor y encender las luces sin tener que programar adentro de CADe_SIMU, ya que la programación real del PLC la hacés en **LOGO! Soft Comfort** en la Fase 3).

#### Variante B (Recomendada para CADe_SIMU v3.0) — Mando eléctrico directo 100% simulable
1. **Rama 1 (Cadena de Seguridad + Marcha/Parada de `KM1`):**
   - Desde la barra roja `+24V` en serie hacia abajo:
     1. **`NO-NC button mushroom`** (de `Drive button`, usando el lado NC `11-12` — **doble clic** $\rightarrow$ `Name: S0`).
     2. **`NC contact`** (de `Auxiliary contacts, timed Contacts` — **doble clic** $\rightarrow$ `Name: QM1`, opcional `Connection 1: 65`, `Connection 2: 66`).
     3. **`NC button`** (de `Drive button` — **doble clic** $\rightarrow$ `Name: S2`).
     4. **`Push button`** (de `Drive button` — **doble clic** $\rightarrow$ `Name: S1`).
     5. **`Coil contactor, relay`** (de `Coils and Signals` — **doble clic** $\rightarrow$ `Name: KM1`).
     6. Conectar `A2` de `KM1` a la barra azul `0V` con `Negative wire`.
   - **Autorretención:** al costado de `S1`, colocá un **`NO contact`** (`Auxiliary contacts, timed Contacts`), **doble clic** $\rightarrow$ `Name: KM1`, y conectalo en paralelo solo con `S1` poniendo puntos negros **`Connection`** arriba y abajo.
   - **Diodo volante `D1`:** colocá **`Diode`** en paralelo con la bobina `KM1` (usá `Turn right`/`Turn left` para que la **raya/cátodo apunte hacia `A1` arriba** y la base/ánodo hacia `A2` abajo; **doble clic** $\rightarrow$ `Name: D1`). *(¡Cuidado! Si queda al revés hace cortocircuito al activar `KM1`.)*
2. **Rama 2 (Piloto Verde de Marcha `H1`):**
   - En paralelo con la bobina `KM1` (entre `A1` y la barra `0V`, usando `Connection`), colocá un **`Pilot signal`** (`Coils and Signals`), **doble clic** $\rightarrow$ `Name: H1`, color **`Green`** $\rightarrow$ `OK`.
3. **Rama 3 (Piloto Rojo de Falla `H2`):**
   - Desde `+24V`, colocá un **`NO contact`** (`Name: QM1`) y, en paralelo con él, el lado NA (`13-14`) de la seta `S0` (si usaste `NO-NC button mushroom`). Uní sus salidas con un punto **`Connection`** hacia un **`Pilot signal`** (**doble clic** $\rightarrow$ `Name: H2`, color **`Red`**) y de ahí a `0V`.
   - Así, cuando se abre `S0` o disparás `QM1`, se corta `KM1`/`H1` y se enciende automáticamente la luz roja `H2`.
4. **Rama 4 (Opcional — Alarma de bloqueo `B2` / `H3`):**
   - Desde `+24V` $\rightarrow$ **`NO limit`** (`Drive button`, `Name: B2`) $\rightarrow$ **`Connection timer`** (`Coils and Signals`, `Name: KT1`, doble clic $\rightarrow$ tiempo `5 s`) $\rightarrow$ `0V`. Luego un **`NO contact with the connection timed`** (`Name: KT1`) comandando **`Buzzer`** o **`Horn`** (`Name: H3`) $\rightarrow$ `0V`.

#### Variante A (Opcional) — Con bloque gráfico de PLC (`CPU PLC` / `LOGO!`)
Si querés además dibujar la interfaz con los bornes `I1..I6` y `Q1..Q4` del PLC:
1. Insertá el módulo PLC desde la barra de **`I/O`** (`LOGO!` / `CPU PLC`) y conectá su alimentación (`L+` a `+24V`, `M` a `0V`).
2. Cableá desde `+24V` hacia cada entrada: `S1` (`Push button`) $\rightarrow$ `I1`; `S2` (`NC button`) $\rightarrow$ `I2`; `S0` (`NC button mushroom`) $\rightarrow$ `I3`; `QM1` (`NC contact`) $\rightarrow$ `I4`; `B1` (`NO Capacitive detector`) $\rightarrow$ `I5`; `B2` (`NO limit`) $\rightarrow$ `I6`.
3. Desde las salidas hacia `0V`: `Q1` $\rightarrow$ `KM1` (con `D1` en antiparalelo); `Q2` $\rightarrow$ `H1` (`Green`); `Q3` $\rightarrow$ `H2` (`Red`); `Q4` $\rightarrow$ `H3` (`Buzzer`/`Horn`).

---

## 5. Tabla de Etiquetas Exactas de Vinculación

Verificar línea por línea que cada etiqueta en CADe_SIMU coincida exactamente antes de presionar **Simular (botón Play verde)**:

| Elemento IEC 81346 | Etiqueta exacta en CADe_SIMU | Símbolo en Potencia | Símbolo en Mando / Auxiliar | Bornes principales / auxiliares |
| :--- | :--- | :--- | :--- | :--- |
| `-QM1` | `QM1` | Guardamotor 3P (`3RV2011-1HA10`) | Contacto NC disparo (`3RV2921-1M`) | `1/L1-2/T1`, `3/L2-4/T2`, `5/L3-6/T3` / `65-66` |
| `-KM1` | `KM1` | Contactor 3P (`3RT2016-1BB41`) | Bobina `KM1` (+ NA retención si aplica) | `1/L1-2/T1`, `3/L2-4/T2`, `5/L3-6/T3` / `A1-A2`, `13-14` |
| `-F1` | `F1` | — | PIA 2P (`5SY4202-7`, $2\text{ A}$ C) | `1-2`, `3-4` |
| `-M1` | `M1` | Motor Trifásico $3{,}0\text{ kW}$ | — | `U1`, `V1`, `W1`, `PE` |
| `-S0` | `S0` | — | Pulsador Seta Emergencia NC | `11-12` (y `23-24` opc.) |
| `-S1` | `S1` | — | Pulsador Marcha Local NA | `13-14` |
| `-S2` | `S2` | — | Pulsador Parada Local NC | `11-12` |
| `-B1` | `B1` | — | Sensor Fotoeléctrico Entrada NA | `+`, `-`, `NO` |
| `-B2` | `B2` | — | Fin de Carrera Salida NA | `13-14` |
| `-D1` | `D1` | — | Diodo volante (`3RT2916-1DG00`) | Cátodo (`K`) a `A1`, Ánodo (`A`) a `A2` |
| `-H1` | `H1` | — | Piloto Verde Marcha | `X1-X2` |
| `-H2` | `H2` | — | Piloto Rojo Falla / Alarma | `X1-X2` |
| `-H3` | `H3` | — | Bocina Acústica Bloqueo | `X1-X2` |

---

## 6. Checklist de 5 Ensayos en Simulación (Minutos 13–15)

Presionar el botón **Simulación (Play verde)** en la barra superior de CADe_SIMU y ejecutar en orden estricto los 5 ensayos:

- [ ] **Ensayo 1 — Arranque normal:**
  1. Cerrar manualmente **`F1`** (alimentación $24\text{ V}_{\text{DC}}$ activa) y cerrar **`QM1`** (clic sobre el guardamotor).
  2. Verificar que `S0`, `S2` y el contacto `QM1 (65-66)` estén cerrados.
  3. Pulsar brevemente **`S1`** (`Start`).
  4. **Resultado esperado:** se energiza la bobina **`KM1`**, cierran los contactos principales de potencia de `KM1`, las líneas hacia `M1` cambian de color indicando tensión, **`M1` gira** (flecha de giro visible) y se enciende el piloto verde **`H1`**.

- [ ] **Ensayo 2 — Parada normal:**
  1. Con `M1` en marcha, pulsar **`S2`** (`Stop`, NC).
  2. **Resultado esperado:** se interrumpe el lazo de retención/marcha, desenergizando `KM1`, apagando `H1` y deteniendo `M1` sin encender alarmas (`H2` permanece apagado). *(Nota: el retardo de evacuación de $2\text{ s}$ tras pulsar `S2` se valida en detalle en la Fase 3 sobre LOGO! Soft Comfort).*

- [ ] **Ensayo 3 — Parada de emergencia (`-S0`):**
  1. Poner el motor en marcha pulsando `S1`.
  2. Hacer clic sobre la seta de emergencia **`S0`** (queda enclavada abierta).
  3. **Resultado esperado:** corte **instantáneo** de `KM1` y detención inmediata de `M1`; se apaga `H1` y se enciende la baliza roja **`H2`**.

- [ ] **Ensayo 4 — Disparo manual de `-QM1` (simulación de sobrecarga / falla):**
  1. Liberar `S0` (clic nuevamente sobre la seta) y volver a arrancar el motor con `S1`.
  2. Con `M1` en marcha, hacer clic sobre el guardamotor **`QM1`** para simular un disparo térmico o magnético.
  3. **Resultado esperado:** se abren los contactos principales de potencia de `QM1` **y simultáneamente** se abre el contacto auxiliar `QM1 (65-66)` en mando (`I4 = 0`), desenergizando la bobina `KM1` (desconexión en el lado de mando y potencia) y encendiendo la baliza roja **`H2`**.

- [ ] **Ensayo 5 — Intento de rearranque con falla activa y prueba de no-rearranque automático:**
  1. Con **`QM1`** disparado (o **`S0`** enclavado), pulsar **`S1`** (`Start`).
  2. **Resultado esperado A:** `KM1` **no** debe energizarse y `M1` permanece detenido con `H2` encendido.
  3. Manteniendo presionado `S1` (con el botón del mouse sostenido en la simulación con LOGO!), rearmar `QM1` / liberar `S0`: en la lógica segura con detector de flanco (Variante A / Fase 3), **`M1` NO arranca automáticamente** hasta soltar y volver a presionar `S1` voluntariamente.

---

## 7. Capturas de Pantalla Obligatorias

Guardar exactamente las siguientes **4 capturas de pantalla** en la carpeta `fase2_cadesimu/capturas/` (en formato `.png`, recortando el área de trabajo completa donde se vean tanto potencia como mando):

1. **`fase2_cadesimu/capturas/01_reposo.png`**
   - **Estado a capturar:** Simulación activa (`Play`), `F1` y `QM1` cerrados, `S0` y `S2` en reposo (cerrados), `KM1` desenergizado, `M1` detenido, pilotos `H1` y `H2` apagados.
2. **`fase2_cadesimu/capturas/02_marcha.png`**
   - **Estado a capturar:** Tras pulsar `S1` (`Start`), bobina `KM1` energizada, contactos principales `KM1` cerrados, motor `M1` girando (flecha visible) y piloto verde `H1` encendido.
3. **`fase2_cadesimu/capturas/03_emergencia.png`**
   - **Estado a capturar:** Seta `S0` accionada (abierta), `KM1` desenergizado, motor `M1` detenido, piloto verde `H1` apagado y piloto rojo `H2` encendido.
4. **`fase2_cadesimu/capturas/04_disparo_qm1.png`**
   - **Estado a capturar:** `QM1` disparado (abierto en potencia y contacto auxiliar `65-66` abierto en mando), `KM1` desenergizado, `M1` detenido y piloto rojo `H2` encendido indicando falla del accionamiento.

*(Una vez guardados estos 4 archivos en `fase2_cadesimu/capturas/`, el capítulo `informe/chapters/02_esquemas_cadesimu.tex` los incorporará automáticamente al compilar el informe final).*
