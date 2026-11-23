# Guía Práctica de Armado y Simulación en CADe_SIMU (Fase 2)

Esta guía paso a paso permite armar y simular en **15 minutos** los circuitos normalizados de **potencia trifásica ($380\text{ V}_{\text{AC}}$)** y **mando en tensión de seguridad ($24\text{ V}_{\text{DC}}$)** correspondientes al accionamiento directo (DOL) de la cinta transportadora ($M_1 = 3{,}0\text{ kW}$, $I_n = 6{,}62\text{ A}$) bajo arquitectura de **2 componentes (IEC 60947-4-1 Coordinación Tipo 2)**.

---

## 1. Inicio Rápido del Simulador y Configuración de Hoja (Minutos 0–2)

1. Abrir una terminal en la raíz del proyecto y ejecutar el AppImage incluido en el repositorio:
   ```bash
   chmod +x software/cadesimu/CADe_SIMU-x86_64-Versao_1.2.0.AppImage
   ./software/cadesimu/CADe_SIMU-x86_64-Versao_1.2.0.AppImage
   ```
   *(Empaqueta **CADe_SIMU v3.0** sobre Linux mediante Wine).*
2. Cuando el programa solicite la clave de acceso, ingresar: **`4962`** y presionar **OK**.
3. Configurar la hoja para visualizar ambos circuitos lado a lado sin compresión:
   - Ir a **Archivo $\rightarrow$ Configuración** (o clic en el ícono de engranaje/formato).
   - Seleccionar **Formato A3 Horizontal** (o **A4 Horizontal** si se prefiere exportar en menor escala).
   - Verificar que la **Rejilla (Grid)** esté activada para alinear bornes verticalmente.
4. Guardar inmediatamente el archivo fuente en `fase2_cadesimu/` (por ejemplo, `fase2_cadesimu/potencia_mando_cinta.cad`).

---

## 2. Convenciones Críticas y Nota Técnica de Aparamenta

### 2.1 Regla de oro de CADe_SIMU para vinculación al simular
En CADe_SIMU, la vinculación física entre un órgano de potencia y su bobina o contacto auxiliar **depende exclusivamente de que ambos tengan exactamente la misma etiqueta alfanumérica** (respetando mayúsculas, minúsculas y sin espacios extra).
- **Recomendación práctica:** dentro de las propiedades de cada símbolo en CADe_SIMU, escribir las etiquetas **sin guion inicial** (`QM1`, `KM1`, `F1`, `M1`, `S0`, `S1`, `S2`, `B1`, `B2`, `H1`, `H2`, `H3`) para evitar que las cajas de texto pequeñas recorten caracteres. En la documentación técnica y los planos LaTeX se respeta la designación IEC 81346 con guion (`-QM1`, `-KM1`, etc.).

### 2.2 Designación `-QM1` y Nota Técnica `3RV2921-1M` vs. `3RV2901-1E`
- **Designación `-QM1` (IEC 81346):** Se renombra el guardamotor de `Q1` (usado provisoriamente en el anteproyecto) a **`-QM1`** para evitar colisión de identificadores con la salida digital **`Q1`** del PLC Siemens LOGO! 24CE.
- **Bloque señalizador de disparo (`3RV2921-1M` vs. `3RV2901-1E`):**
  - En el anteproyecto se citó el bloque auxiliar transversal `3RV2901-1E` (`1 NA + 1 NC`, bornes `13-14 / 21-22`), el cual conmuta tanto por maniobra manual de la perilla como por disparo.
  - En la ingeniería de detalle se especifica el **bloque señalizador de disparo `3RV2921-1M`** (montaje lateral izquierdo, bornes `57-58` NA / **`65-66` NC**), dedicado exclusivamente a indicar disparos por sobrecarga o cortocircuito hacia la entrada **`I4`** del LOGO! 24CE bajo lógica de **seguridad positiva (*fail-safe*)**: en reposo sin falla el contacto `65-66` está cerrado (`I4 = 1`); ante disparo por falla se abre (`I4 = 0`), cortando instantáneamente `Q1` y encendiendo la baliza roja `Q3`.
  - **En CADe_SIMU:** utilizar el símbolo de **contacto NC de disyuntor/térmico** (barra *Contactos*) y asignarle exactamente la etiqueta **`QM1`**. Al hacer clic sobre el guardamotor `QM1` en simulación, este contacto abrirá automáticamente el circuito de mando.

---

## 3. Ubicación Exacta de Símbolos en la Barra de Herramientas

La barra superior de CADe_SIMU v3.0 agrupa los componentes en menús desplegables horizontales. La Tabla 1 detalla la ubicación exacta de cada componente necesario.

| Barra de Herramientas | Sub-ícono / Símbolo exacto | Cant. | Etiqueta CADe_SIMU | Bornes | Función en el Proyecto |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **Alimentaciones** | Alimentación trifásica + PE (`L1-L2-L3-PE`) | 1 | `L1 L2 L3 PE` | — | Cabecera de fuerza motriz $3 \times 380\text{ V}_{\text{AC}} / 50\text{ Hz}$ |
| **Alimentaciones** | Alimentación Fase (`L`) y Neutro (`N`) | 1 c/u | `L`, `N` | — | Alimentación $230\text{ V}_{\text{AC}}$ hacia fuente de comando |
| **Alimentaciones** | Alimentación `+` y `-` (CC) *(o Fuente AC/DC)* | 1 c/u | `+24V`, `0V` | `+`, `-` | Barras de mando en $24\text{ V}_{\text{DC}}$ (`LOGO!Power 6EP3332`) |
| **Automáticos / Disyuntores** | **Guardamotor** *(disyuntor magnetotérmico tripolar)* | 1 | `QM1` | `1/L1-2/T1`, `3/L2-4/T2`, `5/L3-6/T3` | Siemens `3RV2011-1HA10` ($5{,}5\text{–}8{,}0\text{ A}$, ajustado a $6{,}6\text{ A}$) |
| **Automáticos / Disyuntores** | Disyuntor bipolar (2P) | 1 | `F1` | `1-2`, `3-4` | PIA Siemens `5SY4202-7` ($2\text{ A}$ curva C) para comando |
| **Contactores** | Contactor tripolar (3 NA de potencia) | 1 | `KM1` | `1/L1-2/T1`, `3/L2-4/T2`, `5/L3-6/T3` | Siemens `3RT2016-1BB41` ($9\text{ A}$ AC-3) |
| **Motores** | Motor trifásico (`M 3~` con borne PE) | 1 | `M1` | `U1`, `V1`, `W1`, `PE` | Motor cinta $3{,}0\text{ kW}$, $380\text{ V}$, $50\text{ Hz}$, $4\text{ polos}$ |
| **Contactos** | Contacto NC de Disyuntor / Térmico | 1 | `QM1` | `65-66` | Bloque disparo `3RV2921-1M` hacia entrada `I4` |
| **Contactos** | Contacto auxiliar NA *(solo opción mando cableado)* | 1 | `KM1` | `13-14` | Autorretención de marcha si no se usa bloque LOGO! |
| **Accionamientos** | Pulsador NA | 1 | `S1` | `13-14` | Pulsador Marcha Local (`Start`) $\rightarrow$ `I1` |
| **Accionamientos** | Pulsador NC | 1 | `S2` | `11-12` | Pulsador Parada Local (`Stop`) $\rightarrow$ `I2` |
| **Accionamientos** | Pulsador Seta (Emergencia) NC | 1 | `S0` | `11-12` | Parada de Emergencia golpe de puño $\rightarrow$ `I3` |
| **Detectores** *(o Accionamientos)* | Sensor fotoeléctrico / Detector PNP NA | 1 | `B1` | `+`, `-`, `NO` | Sensor Fotoeléctrico Entrada (`S1`) $\rightarrow$ `I5` |
| **Accionamientos** *(o Detectores)* | Final de carrera NA | 1 | `B2` | `13-14` | Sensor Fin de Carrera Salida (`S2`) $\rightarrow$ `I6` |
| **Bobinas y Señalizaciones** | Bobina de Contactor | 1 | `KM1` | `A1-A2` | Bobina $24\text{ V}_{\text{DC}}$ contactor principal $\leftarrow$ `Q1` |
| **Electrónica** *(o Potencia)* | Diodo rectificador (supresor en antiparalelo) | 1 | `D1` | `K-A` | Diodo volante `3RT2916-1DG00` en paralelo a `KM1` (`K` en `A1`) |
| **Bobinas y Señalizaciones** | Piloto luminoso (color Verde) | 1 | `H1` | `X1-X2` | Baliza Verde Marcha $\leftarrow$ `Q2` |
| **Bobinas y Señalizaciones** | Piloto luminoso (color Rojo) | 1 | `H2` | `X1-X2` | Baliza Roja Falla/Alarma $\leftarrow$ `Q3` |
| **Bobinas y Señalizaciones** | Zumbador / Bocina acústica | 1 | `H3` | `X1-X2` | Bocina Bloqueo de cinta $\leftarrow$ `Q4` |
| **Cables y Conexiones** | Cable 3 fases / Fase / Neutro / PE / `+` / `-` / **Punto de conexión** | — | — | — | Trazado de fuerza y comando + nodos en "T" |

> **Atención sobre Cables y Conexiones:** En CADe_SIMU, dos cables que se cruzan o tocan en "T" **NO quedan unidos eléctricamente** a menos que exista un **Punto de conexión** (ícono del punto negro en la barra *Cables y Conexiones*) o que el cable termine exactamente en el pin de un componente. Verificá siempre colocar el punto de conexión en cada derivación.

---

## 4. Armado Paso a Paso (Minutos 2–13)

### Paso 1: Circuito de Fuerza Trifásica (lado izquierdo de la hoja, Minutos 2–6)
1. Ir a **Alimentaciones** e insertar la barra vertical u horizontal **`L1-L2-L3-PE`** arriba a la izquierda.
2. Debajo, desde **Automáticos / Disyuntores**, colocar el **Guardamotor** y editar su nombre a **`QM1`**.
3. Debajo de `QM1`, desde **Contactores**, colocar el **Contactor tripolar** y editar su nombre a **`KM1`**.
4. Debajo de `KM1`, desde **Motores**, colocar el **Motor trifásico** y editar su nombre a **`M1`**.
5. Ir a **Cables y Conexiones**:
   - Usar **Cable 3 fases** (o cable fase individual negro/marrón/gris) para unir:
     * `L1` $\rightarrow$ `1/L1` de `QM1` $\rightarrow$ `2/T1` de `QM1` $\rightarrow$ `1/L1` de `KM1` $\rightarrow$ `2/T1` de `KM1` $\rightarrow$ `U1` de `M1`.
     * `L2` $\rightarrow$ `3/L2` de `QM1` $\rightarrow$ `4/T2` de `QM1` $\rightarrow$ `3/L2` de `KM1` $\rightarrow$ `4/T2` de `KM1` $\rightarrow$ `V1` de `M1`.
     * `L3` $\rightarrow$ `5/L3` de `QM1` $\rightarrow$ `6/T3` de `QM1` $\rightarrow$ `5/L3` de `KM1` $\rightarrow$ `6/T3` de `KM1` $\rightarrow$ `W1` de `M1`.
   - Usar **Cable de protección (PE)** (línea discontinua verde-amarilla) para unir directamente el borne `PE` superior con el borne de carcasa `PE` de `M1`, rodeando por la izquierda sin atravesar `QM1` ni `KM1`.

### Paso 2: Alimentación del Circuito de Mando $24\text{ V}_{\text{DC}}$ (zona central, Minutos 6–8)
1. Colocar una derivación de fase `L` (tomada aguas arriba de `QM1` o desde alimentador `L-N` auxiliar) y neutro `N`.
2. Desde **Automáticos / Disyuntores**, insertar el **Disyuntor bipolar (2P)** y nombrarlo **`F1`**. Conectar `L` al borne `1` y `N` al borne `3`.
3. Debajo de `F1`, insertar el bloque **Fuente de alimentación CC** (o las bornas `+` y `-` de **Alimentaciones** etiquetadas `+24V` y `0V` si se omite el rectificador en v3.0 para simplificar la simulación). Trazar una barra horizontal superior para **`+24V`** (cable rojo positivo) y una barra horizontal inferior para **`0V`** (cable azul negativo).

### Paso 3: Circuito de Mando $24\text{ V}_{\text{DC}}$ (zona derecha, Minutos 8–12)

Según la versión exacta del menú disponible en tu instalación de CADe_SIMU, elegí la **Variante A** (con bloque físico `LOGO!` si tu barra incluye *Lógica / I-O*) o la **Variante B** (mando eléctrico equivalente con relés en CADe_SIMU v3.0 para simulación eléctrica directa de potencia + falla):

#### Variante A — Con módulo `LOGO!` (si está en barra *Lógica / Entrada-Salida*)
1. Insertar el módulo **`LOGO!`** en el centro-derecha.
2. Alimentar el módulo conectando `P1` (`L+`) a la barra `+24V` y `P2` (`M`) a la barra `0V`.
3. Cablear las **6 entradas digitales** desde `+24V` pasando por cada elemento hacia el borne correspondiente del PLC:
   - `I1`: `+24V` $\rightarrow$ Pulsador NA **`S1`** (`13-14`) $\rightarrow$ borne `I1`.
   - `I2`: `+24V` $\rightarrow$ Pulsador NC **`S2`** (`11-12`) $\rightarrow$ borne `I2`.
   - `I3`: `+24V` $\rightarrow$ Seta Emergencia NC **`S0`** (`11-12`) $\rightarrow$ borne `I3`.
   - `I4`: `+24V` $\rightarrow$ Contacto NC disyuntor **`QM1`** (`65-66`) $\rightarrow$ borne `I4`.
   - `I5`: Alimentar **`B1`** con `+24V`/`0V` y conectar su salida NA a `I5`.
   - `I6`: `+24V` $\rightarrow$ Final de carrera NA **`B2`** (`13-14`) $\rightarrow$ borne `I6`.
4. Cablear las **4 salidas digitales** (bornes `Q1..Q4` al estilo transistor sourcing `+24V` $\rightarrow$ carga $\rightarrow$ `0V`, o mediante bornes `1-2` de relé interno si el símbolo en CADe_SIMU modela salida libre de potencial conectando el común `1` a `+24V`):
   - `Q1` $\rightarrow$ borne `A1` de bobina **`KM1`**; borne `A2` de `KM1` $\rightarrow$ `0V`.
   - Colocar el **diodo `D1`** (`3RT2916-1DG00`) en **antiparalelo** sobre `KM1`: **Cátodo (raya) hacia `A1` (`+24V`)**, **Ánodo hacia `A2` (`0V`)**. *(¡Cuidado! Si se conecta invertido generará cortocircuito al activar `Q1`.)*
   - `Q2` $\rightarrow$ Piloto Verde **`H1`** (`X1-X2`) $\rightarrow$ `0V`.
   - `Q3` $\rightarrow$ Piloto Rojo **`H2`** (`X1-X2`) $\rightarrow$ `0V`.
   - `Q4` $\rightarrow$ Bocina **`H3`** (`X1-X2`) $\rightarrow$ `0V`.

#### Variante B — Mando eléctrico equivalente en CADe_SIMU v3.0 (100% simulable sin programar PLC interno)
Si tu versión de CADe_SIMU v3.0 se utiliza para validar exclusivamente el circuito eléctrico cableado de seguridad y marcha/parada de emergencia:
1. **Rama 1 (Cadena de Seguridad + Marcha/Parada de `KM1`):**
   - Desde `+24V` en serie: **`S0`** (Seta NC `11-12`) $\rightarrow$ **`QM1`** (Contacto NC disyuntor `65-66`) $\rightarrow$ **`S2`** (Pulsador NC `11-12`) $\rightarrow$ **`S1`** (Pulsador NA `13-14`) $\rightarrow$ Bobina **`KM1`** (`A1-A2`) $\rightarrow$ `0V`.
   - En paralelo exclusivo con **`S1`** (`13-14`), conectar un contacto auxiliar NA de **`KM1`** (`13-14`) con **Puntos de conexión** arriba y abajo para la autorretención.
   - En paralelo con la bobina **`KM1`** (`A1-A2`), colocar el diodo volante **`D1`** (cátodo en `A1`, ánodo en `A2`).
2. **Rama 2 (Piloto Verde de Marcha `H1`):**
   - En paralelo con la bobina `KM1` (o comandado por un contacto auxiliar NA de `KM1`), conectar **`H1`** (verde) entre `A1` y `0V`.
3. **Rama 3 (Piloto Rojo de Falla `H2`):**
   - Desde `+24V` conectar en paralelo dos ramas de disparo: un contacto NA auxiliar de **`QM1`** (`57-58`) y/o un contacto auxiliar NA de **`S0`** (`23-24`), alimentando a **`H2`** (rojo) $\rightarrow$ `0V` (de modo que ante emergencia o disparo de `QM1` se encienda `H2`).
4. **Rama 4 (Simulación de bloqueo en descarga `B2` / `H3`):**
   - Si se desea probar la alarma de atasco en el mismo plano eléctrico, conectar un contacto NA del final de carrera **`B2`** en serie con un **Temporizador a la conexión (`TON` = 5 s, etiqueta `KT1`)** y su contacto NA comandando la bocina **`H3`** $\rightarrow$ `0V`.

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
