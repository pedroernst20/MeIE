"""Simulador fiel de bloques FBD de Siemens LOGO! 24CE para la Fase 3.

Modela los bloques funcionales estándar de Siemens LOGO! Soft Comfort
(AND_Edge, RS con prioridad Reset, TOF, TON, AsyncPulseGenerator, UpCounter,
HoursCounter y MessageText) y ejecuta la lógica completa de control,
seguridad, detección de atascos y telemetría de la cinta transportadora.
"""

from __future__ import annotations

from dataclasses import dataclass, field


EPS = 1e-9


class AND_Edge:
    """Bloque AND (Edge) / &↑ de Siemens LOGO!.

    Emite True durante un único ciclo de escaneo cuando todas las entradas
    conectadas valen True y en el ciclo anterior la conjunción valía False
    (detección de flanco ascendente).
    """

    def __init__(self, block_id: str = "AND_Edge") -> None:
        self.block_id = block_id
        self._prev_and: bool = False
        self.q: bool = False

    def reset_state(self) -> None:
        self._prev_and = False
        self.q = False

    def evaluate(self, *inputs: bool) -> bool:
        if not inputs:
            current_and = False
        else:
            current_and = all(bool(x) for x in inputs)
        self.q = current_and and not self._prev_and
        self._prev_and = current_and
        return self.q


class RS:
    """Relé autoenclavador (Latching Relay RS) de Siemens LOGO!.

    Por defecto implementa prioridad al Reset (R dominante sobre S),
    acorde a los estándares de seguridad industrial.
    """

    def __init__(self, block_id: str = "RS", reset_priority: bool = True) -> None:
        self.block_id = block_id
        self.reset_priority = reset_priority
        self.q: bool = False

    def reset_state(self) -> None:
        self.q = False

    def evaluate(self, set_in: bool, reset_in: bool) -> bool:
        s = bool(set_in)
        r = bool(reset_in)
        if self.reset_priority:
            if r:
                self.q = False
            elif s:
                self.q = True
        else:
            if s:
                self.q = True
            elif r:
                self.q = False
        return self.q


class TON:
    """Temporizador con retardo a la conexión (On-Delay) de Siemens LOGO!."""

    def __init__(self, delay_s: float, block_id: str = "TON") -> None:
        if delay_s < 0:
            raise ValueError("delay_s debe ser >= 0")
        self.block_id = block_id
        self.delay_s = float(delay_s)
        self.elapsed_s: float = 0.0
        self.q: bool = False

    def reset_state(self) -> None:
        self.elapsed_s = 0.0
        self.q = False

    def evaluate(self, trg: bool, dt: float) -> bool:
        if trg:
            self.elapsed_s += dt
            self.q = (self.elapsed_s + EPS) >= self.delay_s
        else:
            self.elapsed_s = 0.0
            self.q = False
        return self.q


class TOF:
    """Temporizador con retardo a la desconexión (Off-Delay) de Siemens LOGO!.

    Mientras Trg = True, la salida Q vale True y el tiempo se mantiene en 0.
    Cuando Trg cae de True a False, Q permanece en True durante delay_s.
    """

    def __init__(self, delay_s: float, block_id: str = "TOF") -> None:
        if delay_s < 0:
            raise ValueError("delay_s debe ser >= 0")
        self.block_id = block_id
        self.delay_s = float(delay_s)
        self.elapsed_s: float = 0.0
        self._timing: bool = False
        self.q: bool = False

    def reset_state(self) -> None:
        self.elapsed_s = 0.0
        self._timing = False
        self.q = False

    def evaluate(self, trg: bool, dt: float) -> bool:
        if trg:
            self.elapsed_s = 0.0
            self._timing = False
            self.q = True
        elif self._timing or self.q:
            self._timing = True
            self.elapsed_s += dt
            if (self.elapsed_s + EPS) >= self.delay_s:
                self.q = False
                self._timing = False
            else:
                self.q = True
        else:
            self.elapsed_s = 0.0
            self._timing = False
            self.q = False
        return self.q


class AsyncPulseGenerator:
    """Generador de impulsos asincrónico de Siemens LOGO!.

    Cuando En pasa de 0 a 1 (con inv=False), inicia en estado alto (ON)
    durante th_s segundos y luego conmuta a bajo (OFF) durante tl_s segundos,
    repitiendo cíclicamente mientras En permanezca en 1.
    """

    def __init__(
        self,
        th_s: float,
        tl_s: float,
        inv: bool = False,
        block_id: str = "AsyncPulse",
    ) -> None:
        if th_s <= 0 or tl_s <= 0:
            raise ValueError("th_s y tl_s deben ser > 0")
        self.block_id = block_id
        self.th_s = float(th_s)
        self.tl_s = float(tl_s)
        self.inv = bool(inv)
        self._prev_en: bool = False
        self._phase_high: bool = not self.inv
        self._phase_elapsed_s: float = 0.0
        self.q: bool = False

    def reset_state(self) -> None:
        self._prev_en = False
        self._phase_high = not self.inv
        self._phase_elapsed_s = 0.0
        self.q = False

    def evaluate(self, en: bool, dt: float) -> bool:
        if not en:
            self._prev_en = False
            self._phase_high = not self.inv
            self._phase_elapsed_s = 0.0
            self.q = False
            return self.q

        if not self._prev_en:
            self._phase_high = not self.inv
            self._phase_elapsed_s = 0.0

        self._prev_en = True
        self.q = self._phase_high

        self._phase_elapsed_s += dt
        limit = self.th_s if self._phase_high else self.tl_s
        while (self._phase_elapsed_s + EPS) >= limit:
            self._phase_elapsed_s = max(0.0, self._phase_elapsed_s - limit)
            self._phase_high = not self._phase_high
            limit = self.th_s if self._phase_high else self.tl_s

        return self.q


class UpCounter:
    """Contador adelante/atrás (Up/Down Counter) de Siemens LOGO!."""

    def __init__(
        self,
        on_threshold: int = 999999,
        start_val: int = 0,
        block_id: str = "UpCounter",
    ) -> None:
        self.block_id = block_id
        self.on_threshold = int(on_threshold)
        self.start_val = int(start_val)
        self.count: int = int(start_val)
        self._prev_cnt: bool = False
        self.q: bool = self.count >= self.on_threshold

    def reset_state(self) -> None:
        self.count = self.start_val
        self._prev_cnt = False
        self.q = self.count >= self.on_threshold

    def evaluate(self, cnt: bool, dir_down: bool = False, reset: bool = False) -> int:
        if reset:
            self.count = self.start_val
        elif cnt and not self._prev_cnt:
            if dir_down:
                self.count = max(0, self.count - 1)
            else:
                self.count += 1
        self._prev_cnt = bool(cnt)
        self.q = self.count >= self.on_threshold
        return self.count


class HoursCounter:
    """Contador de horas de funcionamiento (Hours Counter) de Siemens LOGO!."""

    def __init__(
        self,
        maintenance_hours: int = 1000,
        block_id: str = "HoursCounter",
    ) -> None:
        self.block_id = block_id
        self.maintenance_hours = int(maintenance_hours)
        self.elapsed_seconds: float = 0.0
        self.q: bool = False

    def reset_state(self) -> None:
        self.elapsed_seconds = 0.0
        self.q = False

    @property
    def elapsed_hours(self) -> float:
        return self.elapsed_seconds / 3600.0

    @property
    def ot_hours(self) -> int:
        return int(self.elapsed_seconds // 3600)

    @property
    def mn_minutes(self) -> int:
        return int((self.elapsed_seconds % 3600) // 60)

    def evaluate(self, en: bool, dt: float, reset: bool = False) -> float:
        if reset:
            self.elapsed_seconds = 0.0
        elif en:
            self.elapsed_seconds += dt
        self.q = self.ot_hours >= self.maintenance_hours
        return self.elapsed_seconds


@dataclass
class MessageText:
    """Bloque de Texto de Aviso (Message Text) con prioridad en Siemens LOGO!."""

    block_id: str
    priority: int
    estado: str
    codigo_estado: int
    enable: bool = False

    def render(self, piezas_evac: int, piezas_in: int, ot_hours: int, mn_minutes: int) -> str:
        line1 = f"EST: {self.estado:<11}"[:16]
        line2 = f"EV:{piezas_evac:04d} IN:{piezas_in:04d} "[:16]
        line3 = f"HOR:{ot_hours:04d}h {mn_minutes:02d}m   "[:16]
        line4 = "LOGO! 24CE FBD  "[:16]
        return "\n".join((line1, line2, line3, line4))


@dataclass
class LogoInputs:
    """Entradas digitales del LOGO! 24CE (convención fail-safe en NC).

    - i1 (NA): Start (True al pulsar)
    - i2 (NC): Stop normal (True en reposo, False al pulsar)
    - i3 (NC): Parada de Emergencia (True normal/cerrado, False emergencia activa)
    - i4 (NC): Auxiliar Disparo Guardamotor -QM1 (True normal/cerrado, False disparado)
    - i5 (NA): Sensor Fotoeléctrico Entrada S1 (True pieza entrando)
    - i6 (NA): Sensor Final de Carrera Salida S2 (True pieza en descarga)
    - reset_contadores (opc.): Reset de contadores de piezas (NI7 / V0.6)
    """

    i1: bool = False
    i2: bool = True
    i3: bool = True
    i4: bool = True
    i5: bool = False
    i6: bool = False
    reset_contadores: bool = False


@dataclass
class LogoOutputs:
    """Salidas digitales, estados internos y telemetría del ciclo."""

    q1: bool
    q2: bool
    q3: bool
    q4: bool
    bloqueo: bool
    evacuando: bool
    piezas_evacuadas: int
    piezas_ingresadas: int
    horas_funcionamiento: float
    segundos_funcionamiento: float
    estado: str
    codigo_estado: int
    display_text: str
    vm_map: dict[str, int | bool] = field(default_factory=dict)


class LogoConveyorPLC:
    """Implementación completa del programa FBD (B001..B032) en LOGO! 24CE."""

    def __init__(
        self,
        dt: float = 0.05,
        t_off_evac_s: float = 2.0,
        t_jam_s: float = 5.0,
        horn_on_s: float = 0.5,
        horn_off_s: float = 0.5,
    ) -> None:
        if dt <= 0:
            raise ValueError("dt debe ser > 0")
        self.dt = float(dt)
        self.time_s: float = 0.0

        # Bloques FBD numerados fielmente (B001..B032)
        self.b002_edge_i1 = AND_Edge("B002")
        self.b006_ton_jam = TON(delay_s=t_jam_s, block_id="B006")
        self.b010_rs_bloqueo = RS(block_id="B010", reset_priority=True)
        self.b016_rs_marcha = RS(block_id="B016", reset_priority=True)
        self.b017_tof_evac = TOF(delay_s=t_off_evac_s, block_id="B017")
        self.b018_rs_evac_segura = RS(block_id="B018", reset_priority=True)
        self.b020_bocina = AsyncPulseGenerator(
            th_s=horn_on_s, tl_s=horn_off_s, inv=False, block_id="B020"
        )
        self.b021_edge_s2 = AND_Edge("B021")
        self.b023_cnt_evac = UpCounter(block_id="B023")
        self.b024_edge_s1 = AND_Edge("B024")
        self.b026_cnt_in = UpCounter(block_id="B026")
        self.b027_horometro = HoursCounter(maintenance_hours=1000, block_id="B027")

        # Mensajes de texto ordenados por prioridad (B028..B032)
        self.b028_msg_emergencia = MessageText("B028", 10, "EMERGENCIA", 4)
        self.b029_msg_qm1 = MessageText("B029", 9, "FALLA QM1", 3)
        self.b030_msg_bloqueo = MessageText("B030", 8, "BLOQUEO", 2)
        self.b031_msg_marcha = MessageText("B031", 2, "MARCHA", 1)
        self.b032_msg_parada = MessageText("B032", 1, "PARADA", 0)

        # Marca interna M1 (estado previo de Q1 para realimentación sin lazo algebraico)
        self.m1_marcha_activa: bool = False
        self.last_outputs: LogoOutputs | None = None

    def reset(self) -> None:
        """Reinicia todos los bloques y marcas internas del PLC."""
        self.time_s = 0.0
        self.m1_marcha_activa = False
        self.last_outputs = None
        for blk in (
            self.b002_edge_i1,
            self.b006_ton_jam,
            self.b010_rs_bloqueo,
            self.b016_rs_marcha,
            self.b017_tof_evac,
            self.b018_rs_evac_segura,
            self.b020_bocina,
            self.b021_edge_s2,
            self.b023_cnt_evac,
            self.b024_edge_s1,
            self.b026_cnt_in,
            self.b027_horometro,
        ):
            blk.reset_state()

    def _active_message(self) -> MessageText:
        candidates = [
            self.b028_msg_emergencia,
            self.b029_msg_qm1,
            self.b030_msg_bloqueo,
            self.b031_msg_marcha,
            self.b032_msg_parada,
        ]
        enabled = [m for m in candidates if m.enable]
        if not enabled:
            return self.b032_msg_parada
        return max(enabled, key=lambda m: m.priority)

    def step(
        self,
        inputs: LogoInputs | None = None,
        dt: float | None = None,
        *,
        i1: bool | None = None,
        i2: bool | None = None,
        i3: bool | None = None,
        i4: bool | None = None,
        i5: bool | None = None,
        i6: bool | None = None,
        reset_contadores: bool | None = None,
    ) -> LogoOutputs:
        """Ejecuta un ciclo de escaneo FBD completo de duración dt."""
        step_dt = self.dt if dt is None else float(dt)
        if step_dt <= 0:
            raise ValueError("dt debe ser > 0")

        inp = inputs if inputs is not None else LogoInputs()
        v_i1 = inp.i1 if i1 is None else bool(i1)
        v_i2 = inp.i2 if i2 is None else bool(i2)
        v_i3 = inp.i3 if i3 is None else bool(i3)
        v_i4 = inp.i4 if i4 is None else bool(i4)
        v_i5 = inp.i5 if i5 is None else bool(i5)
        v_i6 = inp.i6 if i6 is None else bool(i6)
        v_rst = inp.reset_contadores if reset_contadores is None else bool(reset_contadores)

        self.time_s += step_dt

        # B001: Seguridad eléctrica base (sin emergencia ni disparo -QM1)
        b001_seg_elec = v_i3 and v_i4

        # B002: Flanco ascendente exclusivamente sobre I1 (inhibe rearranque automático)
        b002_pulso_start = self.b002_edge_i1.evaluate(v_i1)

        # B003 / B004: Inversiones de S2 y Stop
        b003_s2_libre = not v_i6
        b004_stop_pulsado = not v_i2

        # B005 / B006: Detección de atasco (S2 ocupado >= 5.0 s con cinta activa M1)
        b005_cond_jam = self.m1_marcha_activa and v_i6
        b006_jam_disparo = self.b006_ton_jam.evaluate(b005_cond_jam, step_dt)

        # B007..B010: Enclavamiento de bloqueo y rearme manual (requiere S2 despejado)
        b007_rearme_start = b002_pulso_start and v_i2 and b001_seg_elec
        b008_accion_rearme = b004_stop_pulsado or b007_rearme_start
        b009_reset_bloqueo = b003_s2_libre and b008_accion_rearme
        b010_bloqueo = self.b010_rs_bloqueo.evaluate(b006_jam_disparo, b009_reset_bloqueo)

        # B011 / B012: Habilitación integral de seguridad
        b011_sin_bloqueo = not b010_bloqueo
        b012_seg_ok = b001_seg_elec and b011_sin_bloqueo

        # B013..B016: Arranque y biestable principal de marcha (RS con prioridad Reset)
        b013_set_marcha = b002_pulso_start and v_i2 and b012_seg_ok and b003_s2_libre
        b014_falla_o_bloqueo = not b012_seg_ok
        b015_reset_marcha = b004_stop_pulsado or b014_falla_o_bloqueo
        b016_marcha_rs = self.b016_rs_marcha.evaluate(b013_set_marcha, b015_reset_marcha)

        # B017 / B018 / B019: Evacuación TOF (2.0 s) + corte instantáneo ante falla/bloqueo
        b017_tof = self.b017_tof_evac.evaluate(b016_marcha_rs, step_dt)
        b018_evac_segura = self.b018_rs_evac_segura.evaluate(
            b016_marcha_rs, b014_falla_o_bloqueo
        )
        b019_comando_km1 = b017_tof and b018_evac_segura and b012_seg_ok

        # Salidas digitales Q1..Q4
        q1 = b019_comando_km1
        q2 = q1
        q3 = b014_falla_o_bloqueo
        q4 = self.b020_bocina.evaluate(b014_falla_o_bloqueo, step_dt)

        # Telemetría: contadores de piezas (S2 evacuadas y S1 ingresadas) y horómetro
        b021_flanco_s2 = self.b021_edge_s2.evaluate(v_i6)
        b022_pulso_evac = b021_flanco_s2 and self.m1_marcha_activa
        piezas_evac = self.b023_cnt_evac.evaluate(b022_pulso_evac, reset=v_rst)

        b024_flanco_s1 = self.b024_edge_s1.evaluate(v_i5)
        b025_pulso_in = b024_flanco_s1 and self.m1_marcha_activa
        piezas_in = self.b026_cnt_in.evaluate(b025_pulso_in, reset=v_rst)

        seg_hor = self.b027_horometro.evaluate(q1, step_dt)
        horas_hor = self.b027_horometro.elapsed_hours

        # Actualizar M1 al final del ciclo de escaneo (memoria de salida Q1)
        self.m1_marcha_activa = q1

        # B028..B032: Bloques Message Text con prioridad
        self.b028_msg_emergencia.enable = not v_i3
        self.b029_msg_qm1.enable = not v_i4
        self.b030_msg_bloqueo.enable = b010_bloqueo
        self.b031_msg_marcha.enable = q1
        self.b032_msg_parada.enable = not q1

        active_msg = self._active_message()
        display_text = active_msg.render(
            piezas_evac=piezas_evac,
            piezas_in=piezas_in,
            ot_hours=self.b027_horometro.ot_hours,
            mn_minutes=self.b027_horometro.mn_minutes,
        )

        vm_map: dict[str, int | bool] = {
            "V0.0_NI1_Start": v_i1,
            "V0.1_NI2_StopNC": v_i2,
            "V0.2_NI3_EStopNC": v_i3,
            "V0.3_NI4_QM1NC": v_i4,
            "V0.4_NI5_S1": v_i5,
            "V0.5_NI6_S2": v_i6,
            "V0.6_NI7_ResetCnt": v_rst,
            "V1.0_NQ1_KM1": q1,
            "V1.1_NQ2_Verde": q2,
            "V1.2_NQ3_Roja": q3,
            "V1.3_NQ4_Bocina": q4,
            "VW2_PiezasEvac": piezas_evac,
            "VW4_PiezasIn": piezas_in,
            "VW6_HorasOT": self.b027_horometro.ot_hours,
            "VW8_MinutosMN": self.b027_horometro.mn_minutes,
            "VW10_CodigoEstado": active_msg.codigo_estado,
        }

        evacuando = q1 and (not b016_marcha_rs)
        outputs = LogoOutputs(
            q1=q1,
            q2=q2,
            q3=q3,
            q4=q4,
            bloqueo=b010_bloqueo,
            evacuando=evacuando,
            piezas_evacuadas=piezas_evac,
            piezas_ingresadas=piezas_in,
            horas_funcionamiento=horas_hor,
            segundos_funcionamiento=seg_hor,
            estado=active_msg.estado,
            codigo_estado=active_msg.codigo_estado,
            display_text=display_text,
            vm_map=vm_map,
        )
        self.last_outputs = outputs
        return outputs
