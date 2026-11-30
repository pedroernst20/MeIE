#!/usr/bin/env python3
"""Controlador Virtual Siemens LOGO! 24CE + Servidor Modbus TCP y Telemetría Web.

Implementa la arquitectura Software-in-the-Loop (Opción A) de la Fase 4:
- Reutiliza directamente el motor FBD verificado `LogoConveyorPLC` (B001..B032)
  de `fase3_logo/simulador_logica_logo.py`.
- Expone un servidor Modbus TCP (FC01, FC02, FC03, FC04, FC05, FC06, FC15, FC16)
  compatible con el driver `Modbus TCP/IP Client` de Factory I/O (cero dependencias
  externas; solo librería estándar de Python 3).
- Expone un servidor HTTP de telemetría web en tiempo real (réplica LCD 4x16,
  LEDs I1..I6 / Q1..Q4, inyección de falla -QM1, registro de alarmas y latencia).
"""

from __future__ import annotations

import argparse
from collections import deque
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import socketserver
import struct
import sys
import threading
import time
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FASE3_DIR = PROJECT_ROOT / "fase3_logo"
if str(FASE3_DIR) not in sys.path:
    sys.path.insert(0, str(FASE3_DIR))

from simulador_logica_logo import LogoConveyorPLC, LogoInputs, LogoOutputs  # noqa: E402


# Códigos de excepción Modbus estándar
MB_ERR_ILLEGAL_FUNCTION = 0x01
MB_ERR_ILLEGAL_DATA_ADDRESS = 0x02
MB_ERR_ILLEGAL_DATA_VALUE = 0x03

COIL_COUNT = 32
DISCRETE_INPUT_COUNT = 16
REGISTER_COUNT = 32


class VirtualLogoController:
    """Núcleo thread-safe que sincroniza el PLC FBD, Modbus TCP y la HMI Web."""

    def __init__(
        self,
        scan_dt: float = 0.05,
        i4_bypass: bool = False,
    ) -> None:
        self.scan_dt = float(scan_dt)
        self.plc = LogoConveyorPLC(dt=self.scan_dt)
        self._lock = threading.RLock()

        # Memoria Modbus:
        # Coils 0..5: I1..I6 (escritos por Factory I/O o cliente Modbus)
        # Coil 6: reset_contadores (NI7 / V0.6)
        # Coils 16..19: espejo read-only de Q1..Q4 (opcional si Read Digital = Coils)
        self._coils: list[bool] = [False] * COIL_COUNT
        self._coils[1] = True  # I2 (Stop NC = 1 en reposo)
        self._coils[2] = True  # I3 (E-Stop NC = 1 en reposo)
        self._coils[3] = True  # I4 (-QM1 NC = 1 en reposo)

        # Discrete Inputs 0..3: Q1..Q4 (leídos por Factory I/O con FC02)
        self._discrete_inputs: list[bool] = [False] * DISCRETE_INPUT_COUNT

        # Holding/Input Registers:
        # 0: VW2 piezas_evacuadas
        # 1: VW4 piezas_ingresadas
        # 2: VW6 ot_hours
        # 3: VW8 mn_minutes
        # 4: VW10 codigo_estado
        # 5: segundos_funcionamiento (entero)
        # 6: latencia procesamiento Modbus (décimas de ms)
        self._holding_regs: list[int] = [0] * REGISTER_COUNT

        # Controles desde interfaz Web
        self.qm1_web_trip: bool = False
        self.i4_bypass: bool = bool(i4_bypass)
        self._web_reset_pulse: bool = False

        # Métricas de rendimiento y latencia real
        self.modbus_requests: int = 0
        self.last_modbus_proc_ms: float = 0.0
        self.max_modbus_proc_ms: float = 0.0
        self.last_modbus_poll_ms: float = 0.0
        self._last_modbus_rx_monotonic: float | None = None
        self.last_scan_dt_ms: float = self.scan_dt * 1000.0
        self.active_clients: int = 0

        # Registro cronológico de eventos y alarmas
        self.events: deque[dict[str, str]] = deque(maxlen=60)
        self._prev_estado: str | None = None
        self._prev_bloqueo: bool = False

        # Evaluación inicial para poblar salidas
        self.step_plc(dt=self.scan_dt)
        self._log_event("INFO", "Controlador virtual LOGO! 24CE iniciado (FBD B001..B032).")

    def _log_event(self, level: str, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.events.appendleft({"ts": ts, "level": level, "msg": message})

    def effective_inputs(self) -> LogoInputs:
        """Calcula las entradas efectivas combinando Modbus y controles web."""
        with self._lock:
            i1 = self._coils[0]
            i2 = self._coils[1]
            i3 = self._coils[2]
            modbus_i4 = True if self.i4_bypass else self._coils[3]
            i4 = False if self.qm1_web_trip else modbus_i4
            i5 = self._coils[4]
            i6 = self._coils[5]
            rst = self._coils[6] or self._web_reset_pulse
            return LogoInputs(
                i1=i1,
                i2=i2,
                i3=i3,
                i4=i4,
                i5=i5,
                i6=i6,
                reset_contadores=rst,
            )

    def step_plc(self, dt: float | None = None) -> LogoOutputs:
        """Ejecuta un ciclo de escaneo FBD y actualiza la imagen Modbus."""
        with self._lock:
            inp = self.effective_inputs()
            step_dt = self.scan_dt if dt is None else max(0.001, float(dt))
            self.last_scan_dt_ms = step_dt * 1000.0
            out = self.plc.step(inp, dt=step_dt)
            self._web_reset_pulse = False

            # Actualizar salidas digitales en Discrete Inputs (0..3) y espejo Coils (16..19)
            self._discrete_inputs[0] = out.q1
            self._discrete_inputs[1] = out.q2
            self._discrete_inputs[2] = out.q3
            self._discrete_inputs[3] = out.q4

            self._coils[16] = out.q1
            self._coils[17] = out.q2
            self._coils[18] = out.q3
            self._coils[19] = out.q4

            # Actualizar registros de telemetría VW2..VW10
            ot_h = int(out.vm_map.get("VW6_HorasOT", 0))
            mn_m = int(out.vm_map.get("VW8_MinutosMN", 0))
            self._holding_regs[0] = out.piezas_evacuadas & 0xFFFF
            self._holding_regs[1] = out.piezas_ingresadas & 0xFFFF
            self._holding_regs[2] = ot_h & 0xFFFF
            self._holding_regs[3] = mn_m & 0xFFFF
            self._holding_regs[4] = out.codigo_estado & 0xFFFF
            self._holding_regs[5] = int(out.segundos_funcionamiento) & 0xFFFF
            self._holding_regs[6] = int(round(self.last_modbus_proc_ms * 10.0)) & 0xFFFF

            if self._prev_estado is not None and out.estado != self._prev_estado:
                lvl = "ALARM" if out.codigo_estado in (2, 3, 4) else "INFO"
                self._log_event(lvl, f"Transición de estado -> {out.estado}")
            self._prev_estado = out.estado
            self._prev_bloqueo = out.bloqueo
            return out

    def set_qm1_web_trip(self, trip: bool) -> dict[str, Any]:
        with self._lock:
            self.qm1_web_trip = bool(trip)
            msg = (
                "Disparo manual -QM1 activado desde HMI Web (I4 = 0)."
                if self.qm1_web_trip
                else "Guardamotor -QM1 rearmado desde HMI Web."
            )
            self._log_event("WARN" if self.qm1_web_trip else "INFO", msg)
            self.step_plc(dt=self.scan_dt)
            return self.get_status_dict()

    def set_i4_bypass(self, bypass: bool) -> dict[str, Any]:
        with self._lock:
            self.i4_bypass = bool(bypass)
            self._log_event(
                "INFO",
                f"Bypass entrada Modbus I4 {'ACTIVADO' if self.i4_bypass else 'DESACTIVADO'}.",
            )
            self.step_plc(dt=self.scan_dt)
            return self.get_status_dict()

    def trigger_reset_counters(self) -> dict[str, Any]:
        with self._lock:
            self._web_reset_pulse = True
            self._log_event("INFO", "Contadores de piezas reseteados desde HMI Web.")
            self.step_plc(dt=self.scan_dt)
            return self.get_status_dict()

    def get_status_dict(self) -> dict[str, Any]:
        with self._lock:
            out = self.plc.last_outputs or self.step_plc(dt=self.scan_dt)
            inp = self.effective_inputs()
            return {
                "timestamp": datetime.now().isoformat(timespec="milliseconds"),
                "estado": out.estado,
                "codigo_estado": out.codigo_estado,
                "evacuando": out.evacuando,
                "bloqueo": out.bloqueo,
                "display_lines": out.display_text.split("\n"),
                "inputs": {
                    "I1": inp.i1,
                    "I2": inp.i2,
                    "I3": inp.i3,
                    "I4": inp.i4,
                    "I5": inp.i5,
                    "I6": inp.i6,
                },
                "outputs": {
                    "Q1": out.q1,
                    "Q2": out.q2,
                    "Q3": out.q3,
                    "Q4": out.q4,
                },
                "telemetry": {
                    "piezas_evacuadas": out.piezas_evacuadas,
                    "piezas_ingresadas": out.piezas_ingresadas,
                    "horas_funcionamiento": round(out.horas_funcionamiento, 4),
                    "segundos_funcionamiento": round(out.segundos_funcionamiento, 2),
                    "ot_hours": int(out.vm_map.get("VW6_HorasOT", 0)),
                    "mn_minutes": int(out.vm_map.get("VW8_MinutosMN", 0)),
                },
                "controls": {
                    "qm1_web_trip": self.qm1_web_trip,
                    "i4_bypass": self.i4_bypass,
                },
                "modbus": {
                    "requests": self.modbus_requests,
                    "active_clients": self.active_clients,
                    "proc_latency_ms": round(self.last_modbus_proc_ms, 3),
                    "max_proc_latency_ms": round(self.max_modbus_proc_ms, 3),
                    "poll_interval_ms": round(self.last_modbus_poll_ms, 2),
                    "scan_dt_ms": round(self.last_scan_dt_ms, 2),
                },
                "events": list(self.events),
            }

    # ------------------------------------------------------------------
    # Procesamiento de PDU Modbus TCP (FC01..FC06, FC15, FC16)
    # ------------------------------------------------------------------
    @staticmethod
    def _pack_bits(bits: list[bool]) -> bytes:
        byte_count = (len(bits) + 7) // 8
        out = bytearray(byte_count)
        for idx, val in enumerate(bits):
            if val:
                out[idx // 8] |= 1 << (idx % 8)
        return bytes(out)

    @staticmethod
    def _exception_pdu(fc: int, code: int) -> bytes:
        return struct.pack(">BB", fc | 0x80, code)

    def handle_modbus_pdu(self, pdu: bytes) -> bytes:
        """Atiende una PDU Modbus y retorna la PDU de respuesta."""
        if not pdu:
            return self._exception_pdu(0x00, MB_ERR_ILLEGAL_FUNCTION)

        t_start = time.perf_counter()
        now_mono = time.monotonic()
        fc = pdu[0]

        with self._lock:
            if self._last_modbus_rx_monotonic is not None:
                self.last_modbus_poll_ms = (now_mono - self._last_modbus_rx_monotonic) * 1000.0
            self._last_modbus_rx_monotonic = now_mono
            self.modbus_requests += 1

            resp = self._dispatch_fc(fc, pdu[1:])

            proc_ms = (time.perf_counter() - t_start) * 1000.0
            self.last_modbus_proc_ms = proc_ms
            if proc_ms > self.max_modbus_proc_ms:
                self.max_modbus_proc_ms = proc_ms
            return resp

    def _dispatch_fc(self, fc: int, payload: bytes) -> bytes:
        # FC01 Read Coils / FC02 Read Discrete Inputs
        if fc in (1, 2):
            if len(payload) != 4:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            start, qty = struct.unpack(">HH", payload)
            table = self._coils if fc == 1 else self._discrete_inputs
            if qty < 1 or qty > 2000 or start + qty > len(table):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_ADDRESS)
            packed = self._pack_bits(table[start : start + qty])
            return struct.pack(">BB", fc, len(packed)) + packed

        # FC03 Read Holding Registers / FC04 Read Input Registers
        if fc in (3, 4):
            if len(payload) != 4:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            start, qty = struct.unpack(">HH", payload)
            if qty < 1 or qty > 125 or start + qty > len(self._holding_regs):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_ADDRESS)
            regs = self._holding_regs[start : start + qty]
            return struct.pack(">BB", fc, qty * 2) + struct.pack(f">{qty}H", *regs)

        # FC05 Write Single Coil
        if fc == 5:
            if len(payload) != 4:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            addr, val = struct.unpack(">HH", payload)
            if val not in (0x0000, 0xFF00):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            if addr >= len(self._coils):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_ADDRESS)
            if addr < 16:  # 16..19 son espejo read-only de Q1..Q4
                self._coils[addr] = val == 0xFF00
            return struct.pack(">BHH", fc, addr, val)

        # FC06 Write Single Register
        if fc == 6:
            if len(payload) != 4:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            addr, val = struct.unpack(">HH", payload)
            if addr >= len(self._holding_regs):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_ADDRESS)
            self._apply_register_write(addr, val)
            return struct.pack(">BHH", fc, addr, val)

        # FC15 Write Multiple Coils
        if fc == 15:
            if len(payload) < 5:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            start, qty, byte_count = struct.unpack(">HHB", payload[:5])
            expected_bytes = (qty + 7) // 8
            if qty < 1 or byte_count != expected_bytes or len(payload) != 5 + byte_count:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            if start + qty > len(self._coils):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_ADDRESS)
            data = payload[5:]
            for idx in range(qty):
                addr = start + idx
                if addr < 16:
                    bit = bool((data[idx // 8] >> (idx % 8)) & 1)
                    self._coils[addr] = bit
            return struct.pack(">BHH", fc, start, qty)

        # FC16 Write Multiple Registers
        if fc == 16:
            if len(payload) < 5:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            start, qty, byte_count = struct.unpack(">HHB", payload[:5])
            if qty < 1 or qty > 123 or byte_count != qty * 2 or len(payload) != 5 + byte_count:
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_VALUE)
            if start + qty > len(self._holding_regs):
                return self._exception_pdu(fc, MB_ERR_ILLEGAL_DATA_ADDRESS)
            vals = struct.unpack(f">{qty}H", payload[5:])
            for idx, val in enumerate(vals):
                self._apply_register_write(start + idx, val)
            return struct.pack(">BHH", fc, start, qty)

        return self._exception_pdu(fc, MB_ERR_ILLEGAL_FUNCTION)

    def _apply_register_write(self, addr: int, val: int) -> None:
        if addr == 10 and val != 0:
            self._web_reset_pulse = True
            self._log_event("INFO", "Reset de contadores vía Holding Register 10.")
        elif addr == 11:
            self.qm1_web_trip = bool(val)
        elif addr >= 10:
            self._holding_regs[addr] = val & 0xFFFF


# ======================================================================
# Servidor Modbus TCP (ThreadingTCPServer)
# ======================================================================
class _ModbusTCPHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        ctrl: VirtualLogoController = self.server.controller  # type: ignore[attr-defined]
        self.request.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with ctrl._lock:
            ctrl.active_clients += 1
            ctrl._log_event("INFO", f"Cliente Modbus conectado: {self.client_address[0]}")

        buf = bytearray()
        try:
            while not self.server.stop_event.is_set():  # type: ignore[attr-defined]
                self.request.settimeout(0.5)
                try:
                    chunk = self.request.recv(4096)
                except socket.timeout:
                    continue
                if not chunk:
                    break
                buf.extend(chunk)

                while len(buf) >= 7:
                    tx_id, proto_id, length, unit_id = struct.unpack(">HHHB", buf[:7])
                    if proto_id != 0 or length < 2 or length > 260:
                        buf.clear()
                        break
                    total_len = 6 + length
                    if len(buf) < total_len:
                        break
                    pdu = bytes(buf[7:total_len])
                    del buf[:total_len]

                    resp_pdu = ctrl.handle_modbus_pdu(pdu)
                    mbap = struct.pack(">HHHB", tx_id, 0, 1 + len(resp_pdu), unit_id)
                    self.request.sendall(mbap + resp_pdu)
        except OSError:
            pass
        finally:
            with ctrl._lock:
                ctrl.active_clients = max(0, ctrl.active_clients - 1)
                ctrl._log_event("INFO", f"Cliente Modbus desconectado: {self.client_address[0]}")


class ModbusTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], controller: VirtualLogoController) -> None:
        self.controller = controller
        self.stop_event = threading.Event()
        super().__init__(server_address, _ModbusTCPHandler)


# ======================================================================
# Interfaz Web HTTP (Telemetría LOGO! + Inyección de Falla -QM1)
# ======================================================================
HMI_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Telemetría Siemens LOGO! 24CE — Factory I/O</title>
<style>
  :root {
    --bg: #0f172a; --card: #1e293b; --border: #334155;
    --text: #e2e8f0; --muted: #94a3b8;
    --green: #22c55e; --red: #ef4444; --amber: #f59e0b; --blue: #38bdf8;
  }
  * { box-sizing: border-box; font-family: system-ui, -apple-system, Segoe UI, sans-serif; }
  body { margin: 0; padding: 18px; background: var(--bg); color: var(--text); }
  header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; margin-bottom: 16px; border-bottom: 1px solid var(--border); padding-bottom: 12px; }
  h1 { font-size: 1.25rem; margin: 0; color: var(--blue); }
  .badge { padding: 6px 12px; border-radius: 999px; font-weight: 700; font-size: 0.85rem; }
  .st-0 { background: #334155; color: #f8fafc; }
  .st-1 { background: #14532d; color: #86efac; border: 1px solid var(--green); }
  .st-2, .st-3, .st-4 { background: #7f1d1d; color: #fecaca; border: 1px solid var(--red); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
  .card h2 { font-size: 0.95rem; margin: 0 0 10px 0; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }
  .lcd {
    background: #1a2e05; color: #a3e635; border: 3px solid #4d7c0f;
    border-radius: 6px; padding: 12px; font-family: 'Courier New', monospace;
    font-size: 1.05rem; line-height: 1.45; white-space: pre; letter-spacing: 0.08em;
    box-shadow: inset 0 0 12px rgba(0,0,0,0.6);
  }
  .io-list { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .led-row { display: flex; align-items: center; gap: 8px; font-size: 0.85rem; background: #0f172a; padding: 6px 8px; border-radius: 6px; }
  .led { width: 12px; height: 12px; border-radius: 50%; background: #475569; flex-shrink: 0; }
  .led.on-green { background: var(--green); box-shadow: 0 0 8px var(--green); }
  .led.on-red { background: var(--red); box-shadow: 0 0 8px var(--red); }
  .led.on-amber { background: var(--amber); box-shadow: 0 0 8px var(--amber); }
  .controls { display: flex; flex-direction: column; gap: 8px; }
  button {
    cursor: pointer; border: none; border-radius: 6px; padding: 10px 12px;
    font-weight: 600; font-size: 0.9rem; transition: opacity 0.15s;
  }
  button:hover { opacity: 0.9; }
  .btn-trip { background: var(--red); color: white; }
  .btn-ok { background: var(--green); color: #052e16; }
  .btn-sec { background: #334155; color: var(--text); }
  .metrics { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
  .metric { background: #0f172a; padding: 8px 10px; border-radius: 6px; }
  .metric .k { font-size: 0.72rem; color: var(--muted); }
  .metric .v { font-size: 1.05rem; font-weight: 700; color: var(--blue); }
  .log { max-height: 210px; overflow-y: auto; font-family: monospace; font-size: 0.78rem; background: #0f172a; padding: 8px; border-radius: 6px; }
  .log div { padding: 2px 0; border-bottom: 1px solid #1e293b; }
  .ALARM { color: #fca5a5; } .WARN { color: #fcd34d; } .INFO { color: #cbd5e1; }
</style>
</head>
<body>
<header>
  <div>
    <h1>Siemens LOGO! 24CE — Co-Simulación Virtual Factory I/O (Opción A)</h1>
    <small style="color:var(--muted)">Motor 3.0 kW / 380 V · FBD B001..B032 · Modbus TCP/IP + Telemetría HTTP</small>
  </div>
  <span id="statusBadge" class="badge st-0">PARADA</span>
</header>

<div class="grid">
  <div class="card">
    <h2>Display LCD LOGO! (4x16)</h2>
    <div id="lcd" class="lcd">Cargando...</div>
    <div class="metrics" style="margin-top:10px;">
      <div class="metric"><div class="k">Latencia Modbus (proc.)</div><div id="mProc" class="v">0.00 ms</div></div>
      <div class="metric"><div class="k">Intervalo Polling</div><div id="mPoll" class="v">0.0 ms</div></div>
      <div class="metric"><div class="k">Clientes / Peticiones</div><div id="mReq" class="v">0 / 0</div></div>
      <div class="metric"><div class="k">Ciclo Scan PLC</div><div id="mScan" class="v">50.0 ms</div></div>
    </div>
  </div>

  <div class="card">
    <h2>Entradas Digitales (I1..I6)</h2>
    <div id="inputsBox" class="io-list"></div>
    <h2 style="margin-top:14px;">Salidas Digitales (Q1..Q4)</h2>
    <div id="outputsBox" class="io-list"></div>
  </div>

  <div class="card">
    <h2>Inyección de Fallas y Control HMI</h2>
    <div class="controls">
      <button id="btnQm1" class="btn-trip" onclick="toggleQm1()">Disparar Guardamotor -QM1 (I4 = 0)</button>
      <button id="btnBypass" class="btn-sec" onclick="toggleBypass()">Bypass Modbus I4: OFF</button>
      <button class="btn-sec" onclick="resetCounters()">Resetear Contadores de Piezas</button>
    </div>
    <h2 style="margin-top:14px;">Registro Cronológico de Eventos</h2>
    <div id="logBox" class="log"></div>
  </div>
</div>

<script>
const IN_LABELS = {
  I1: "-S1 Start (NA)", I2: "-S2 Stop (NC)", I3: "-S0 E-Stop (NC)",
  I4: "-QM1 Disp. (NC)", I5: "-B1 Entr. S1 (NA)", I6: "-B2 Sal. S2 (NA)"
};
const OUT_LABELS = {
  Q1: "-KM1 Motor Cinta", Q2: "-H1 Baliza Verde",
  Q3: "-H2 Baliza Roja", Q4: "-H3 Bocina Atasco"
};
let state = {};

async function postJson(url, body) {
  await fetch(url, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body || {}) });
  await refresh();
}
function toggleQm1() { postJson('/api/qm1_fault', { trip: !(state.controls && state.controls.qm1_web_trip) }); }
function toggleBypass() { postJson('/api/i4_bypass', { bypass: !(state.controls && state.controls.i4_bypass) }); }
function resetCounters() { postJson('/api/reset_counters', {}); }

async function refresh() {
  try {
    const r = await fetch('/api/status');
    state = await r.json();
    const badge = document.getElementById('statusBadge');
    badge.textContent = state.evacuando ? 'EVACUANDO (2s)' : state.estado;
    badge.className = 'badge st-' + state.codigo_estado;

    document.getElementById('lcd').textContent = state.display_lines.join('\\n');
    document.getElementById('mProc').textContent = state.modbus.proc_latency_ms.toFixed(2) + ' ms (máx ' + state.modbus.max_proc_latency_ms.toFixed(2) + ')';
    document.getElementById('mPoll').textContent = state.modbus.poll_interval_ms.toFixed(1) + ' ms';
    document.getElementById('mReq').textContent = state.modbus.active_clients + ' / ' + state.modbus.requests;
    document.getElementById('mScan').textContent = state.modbus.scan_dt_ms.toFixed(1) + ' ms';

    let inHtml = '';
    for (const [k, v] of Object.entries(state.inputs)) {
      const cls = v ? ((k === 'I2' || k === 'I3' || k === 'I4') ? 'on-green' : 'on-amber') : ((k === 'I3' || k === 'I4') ? 'on-red' : '');
      inHtml += `<div class="led-row"><span class="led ${cls}"></span><span><b>${k}</b> ${IN_LABELS[k]}</span></div>`;
    }
    document.getElementById('inputsBox').innerHTML = inHtml;

    let outHtml = '';
    for (const [k, v] of Object.entries(state.outputs)) {
      const cls = v ? (k === 'Q3' ? 'on-red' : (k === 'Q4' ? 'on-amber' : 'on-green')) : '';
      outHtml += `<div class="led-row"><span class="led ${cls}"></span><span><b>${k}</b> ${OUT_LABELS[k]}</span></div>`;
    }
    document.getElementById('outputsBox').innerHTML = outHtml;

    const btnQ = document.getElementById('btnQm1');
    if (state.controls.qm1_web_trip) {
      btnQ.textContent = 'Rearmar Guardamotor -QM1 (Restaurar I4)';
      btnQ.className = 'btn-ok';
    } else {
      btnQ.textContent = 'Disparar Guardamotor -QM1 (Inyectar I4 = 0)';
      btnQ.className = 'btn-trip';
    }
    document.getElementById('btnBypass').textContent = 'Bypass Modbus I4 (si sin switch 3D): ' + (state.controls.i4_bypass ? 'ON' : 'OFF');

    document.getElementById('logBox').innerHTML = state.events.map(e => `<div class="${e.level}">[${e.ts}] ${e.msg}</div>`).join('');
  } catch (e) {}
}
refresh();
setInterval(refresh, 200);
</script>
</body>
</html>
"""


class _WebHMIHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return  # Silenciar logs HTTP por cada polling de 200 ms

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}

    def do_GET(self) -> None:
        ctrl: VirtualLogoController = self.server.controller  # type: ignore[attr-defined]
        if self.path == "/" or self.path.startswith("/index.html"):
            body = HMI_HTML.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith("/api/status"):
            self._send_json(ctrl.get_status_dict())
        else:
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        ctrl: VirtualLogoController = self.server.controller  # type: ignore[attr-defined]
        body = self._read_json_body()
        if self.path == "/api/qm1_fault":
            trip = body["trip"] if "trip" in body else (not ctrl.qm1_web_trip)
            self._send_json(ctrl.set_qm1_web_trip(bool(trip)))
        elif self.path == "/api/i4_bypass":
            bypass = body["bypass"] if "bypass" in body else (not ctrl.i4_bypass)
            self._send_json(ctrl.set_i4_bypass(bool(bypass)))
        elif self.path == "/api/reset_counters":
            self._send_json(ctrl.trigger_reset_counters())
        else:
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)


class WebTelemetryServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], controller: VirtualLogoController) -> None:
        self.controller = controller
        super().__init__(server_address, _WebHMIHandler)


# ======================================================================
# Orquestador de ejecución en segundo plano (usable desde CLI y pytest)
# ======================================================================
class VirtualPLCRuntime:
    """Ejecuta el lazo de escaneo PLC, Modbus TCP y Web HMI concurrentemente."""

    def __init__(
        self,
        modbus_host: str = "0.0.0.0",
        modbus_port: int = 502,
        web_host: str = "127.0.0.1",
        web_port: int = 8080,
        scan_dt: float = 0.05,
        i4_bypass: bool = False,
    ) -> None:
        self.controller = VirtualLogoController(scan_dt=scan_dt, i4_bypass=i4_bypass)
        self.modbus_server = ModbusTCPServer((modbus_host, modbus_port), self.controller)
        self.web_server = WebTelemetryServer((web_host, web_port), self.controller)
        self._stop_event = threading.Event()
        self._threads: list[threading.Thread] = []

    @property
    def modbus_port(self) -> int:
        return int(self.modbus_server.server_address[1])

    @property
    def web_port(self) -> int:
        return int(self.web_server.server_address[1])

    def _scan_loop(self) -> None:
        last_t = time.monotonic()
        while not self._stop_event.wait(self.controller.scan_dt):
            now_t = time.monotonic()
            dt = max(0.005, min(0.25, now_t - last_t))
            last_t = now_t
            self.controller.step_plc(dt=dt)

    def start(self) -> None:
        t_scan = threading.Thread(target=self._scan_loop, name="plc-scan", daemon=True)
        t_mb = threading.Thread(
            target=self.modbus_server.serve_forever, name="modbus-tcp", daemon=True
        )
        t_web = threading.Thread(
            target=self.web_server.serve_forever, name="web-hmi", daemon=True
        )
        self._threads = [t_scan, t_mb, t_web]
        for t in self._threads:
            t.start()

    def stop(self) -> None:
        self._stop_event.set()
        self.modbus_server.stop_event.set()
        self.modbus_server.shutdown()
        self.modbus_server.server_close()
        self.web_server.shutdown()
        self.web_server.server_close()
        for t in self._threads:
            t.join(timeout=2.0)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PLC Virtual Siemens LOGO! 24CE (Modbus TCP + Telemetría Web para Factory I/O)"
    )
    parser.add_argument("--modbus-host", default="0.0.0.0", help="IP escucha Modbus TCP (default 0.0.0.0)")
    parser.add_argument("--modbus-port", type=int, default=502, help="Puerto Modbus TCP (default 502)")
    parser.add_argument("--web-host", default="127.0.0.1", help="IP escucha HTTP Web (default 127.0.0.1)")
    parser.add_argument("--web-port", type=int, default=8080, help="Puerto HTTP Web (default 8080)")
    parser.add_argument("--scan-dt", type=float, default=0.05, help="Periodo de escaneo FBD en s (default 0.05)")
    parser.add_argument(
        "--i4-bypass",
        action="store_true",
        help="Mantiene I4=1 desde Modbus (útil si no hay interruptor físico para -QM1 en Factory I/O)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        runtime = VirtualPLCRuntime(
            modbus_host=args.modbus_host,
            modbus_port=args.modbus_port,
            web_host=args.web_host,
            web_port=args.web_port,
            scan_dt=args.scan_dt,
            i4_bypass=args.i4_bypass,
        )
    except PermissionError:
        print(
            f"[ERROR] Sin permisos para abrir puerto Modbus {args.modbus_port}. "
            "En Linux ejecutá con `--modbus-port 5020` (o en Windows como usuario estándar puerto 502).",
            file=sys.stderr,
        )
        return 1

    runtime.start()
    print(f"[LOGO! Virtual] Modbus TCP escuchando en {args.modbus_host}:{runtime.modbus_port}")
    print(f"[LOGO! Virtual] Telemetría Web disponible en http://{args.web_host}:{runtime.web_port}")
    print("Presioná Ctrl+C para detener.")
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nDeteniendo controlador virtual...")
    finally:
        runtime.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
