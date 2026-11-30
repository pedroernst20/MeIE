"""Pruebas automáticas de integración Modbus TCP + HTTP Web para el PLC Virtual Fase 4."""

from __future__ import annotations

import json
from pathlib import Path
import socket
import struct
import sys
import time
import urllib.request

import pytest

FASE4_DIR = Path(__file__).resolve().parent
if str(FASE4_DIR) not in sys.path:
    sys.path.insert(0, str(FASE4_DIR))

from plc_virtual_factoryio import VirtualPLCRuntime  # noqa: E402


class SimpleModbusTCPClient:
    """Cliente Modbus TCP mínimo con sockets estándar para validar el servidor."""

    def __init__(self, host: str, port: int, timeout: float = 2.0) -> None:
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._tx = 0

    def close(self) -> None:
        self.sock.close()

    def _recv_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("Conexión cerrada por el servidor Modbus")
            buf.extend(chunk)
        return bytes(buf)

    def request(self, pdu: bytes, unit_id: int = 1) -> tuple[bytes, float]:
        self._tx = (self._tx + 1) & 0xFFFF
        mbap = struct.pack(">HHHB", self._tx, 0, 1 + len(pdu), unit_id)
        t0 = time.perf_counter()
        self.sock.sendall(mbap + pdu)
        hdr = self._recv_exact(7)
        rx_tx, proto, length, _ = struct.unpack(">HHHB", hdr)
        assert rx_tx == self._tx
        assert proto == 0
        resp_pdu = self._recv_exact(length - 1)
        rtt_ms = (time.perf_counter() - t0) * 1000.0
        return resp_pdu, rtt_ms

    def read_coils(self, start: int, qty: int) -> list[bool]:
        resp, _ = self.request(struct.pack(">BHH", 1, start, qty))
        assert resp[0] == 1
        data = resp[2:]
        return [bool((data[i // 8] >> (i % 8)) & 1) for i in range(qty)]

    def read_discrete_inputs(self, start: int, qty: int) -> list[bool]:
        resp, _ = self.request(struct.pack(">BHH", 2, start, qty))
        assert resp[0] == 2
        data = resp[2:]
        return [bool((data[i // 8] >> (i % 8)) & 1) for i in range(qty)]

    def read_holding_registers(self, start: int, qty: int) -> list[int]:
        resp, _ = self.request(struct.pack(">BHH", 3, start, qty))
        assert resp[0] == 3
        return list(struct.unpack(f">{qty}H", resp[2:]))

    def read_input_registers(self, start: int, qty: int) -> list[int]:
        resp, _ = self.request(struct.pack(">BHH", 4, start, qty))
        assert resp[0] == 4
        return list(struct.unpack(f">{qty}H", resp[2:]))

    def write_single_coil(self, addr: int, val: bool) -> None:
        raw_val = 0xFF00 if val else 0x0000
        resp, _ = self.request(struct.pack(">BHH", 5, addr, raw_val))
        assert resp[0] == 5

    def write_single_register(self, addr: int, val: int) -> None:
        resp, _ = self.request(struct.pack(">BHH", 6, addr, val))
        assert resp[0] == 6

    def write_multiple_coils(self, start: int, bits: list[bool]) -> None:
        qty = len(bits)
        byte_count = (qty + 7) // 8
        buf = bytearray(byte_count)
        for i, b in enumerate(bits):
            if b:
                buf[i // 8] |= 1 << (i % 8)
        pdu = struct.pack(">BHHB", 15, start, qty, byte_count) + bytes(buf)
        resp, _ = self.request(pdu)
        assert resp[0] == 15


def http_get_json(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2.0) as r:
        assert r.status == 200
        return json.loads(r.read().decode("utf-8"))


def http_post_json(port: int, path: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=2.0) as r:
        assert r.status == 200
        return json.loads(r.read().decode("utf-8"))


@pytest.fixture()
def plc_env():
    runtime = VirtualPLCRuntime(
        modbus_host="127.0.0.1",
        modbus_port=0,
        web_host="127.0.0.1",
        web_port=0,
        scan_dt=0.02,
    )
    runtime.start()
    client = SimpleModbusTCPClient("127.0.0.1", runtime.modbus_port)
    try:
        yield runtime, client
    finally:
        client.close()
        runtime.stop()


def wait_until(predicate, timeout_s: float = 2.5, step_s: float = 0.02) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(step_s)
    raise AssertionError("Tiempo de espera agotado para la condición esperada")


def test_initial_state_and_web_hmi(plc_env) -> None:
    runtime, client = plc_env
    q = client.read_discrete_inputs(0, 4)
    assert q == [False, False, False, False]

    st = http_get_json(runtime.web_port, "/api/status")
    assert st["estado"] == "PARADA"
    assert st["inputs"] == {
        "I1": False,
        "I2": True,
        "I3": True,
        "I4": True,
        "I5": False,
        "I6": False,
    }
    assert len(st["display_lines"]) == 4

    with urllib.request.urlopen(f"http://127.0.0.1:{runtime.web_port}/", timeout=2.0) as r:
        html = r.read().decode("utf-8")
        assert "Siemens LOGO! 24CE" in html


def test_start_and_normal_stop_evacuation_2s(plc_env) -> None:
    runtime, client = plc_env

    # Pulso Start (I1 = 1 y luego 0)
    client.write_single_coil(0, True)
    wait_until(lambda: client.read_discrete_inputs(0, 4)[:2] == [True, True])
    client.write_single_coil(0, False)
    time.sleep(0.1)
    # Espejo Coils 16..19 también refleja Q1..Q4
    assert client.read_coils(16, 4)[:2] == [True, True]

    # Stop normal (I2 = 0): debe mantener Q1 durante ~2.0 s de evacuación
    t_stop = time.monotonic()
    client.write_single_coil(1, False)
    time.sleep(1.2)
    assert client.read_discrete_inputs(0, 4)[0] is True  # sigue evacuando a 1.2 s
    st_evac = http_get_json(runtime.web_port, "/api/status")
    assert st_evac["evacuando"] is True

    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is False, timeout_s=2.0)
    elapsed = time.monotonic() - t_stop
    assert 1.85 <= elapsed <= 2.45
    client.write_single_coil(1, True)


def test_emergency_stop_instant_cutoff(plc_env) -> None:
    runtime, client = plc_env

    client.write_single_coil(0, True)
    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is True)
    client.write_single_coil(0, False)

    # Emergencia I3 = 0 (FC15 batch) -> corte inmediato sin esperar 2 s
    t0 = time.monotonic()
    client.write_multiple_coils(0, [False, True, False, True, False, False])
    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is False, timeout_s=0.3)
    assert (time.monotonic() - t0) < 0.3

    q = client.read_discrete_inputs(0, 4)
    assert q[0] is False and q[2] is True  # Q3 baliza roja ON
    regs = client.read_input_registers(0, 5)
    assert regs[4] == 4  # EMERGENCIA

    st = http_get_json(runtime.web_port, "/api/status")
    assert st["estado"] == "EMERGENCIA"


def test_qm1_fault_injection_via_http_and_modbus(plc_env) -> None:
    runtime, client = plc_env

    # Arrancar
    client.write_single_coil(0, True)
    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is True)
    client.write_single_coil(0, False)

    # Inyección de falla -QM1 vía HTTP POST
    res = http_post_json(runtime.web_port, "/api/qm1_fault", {"trip": True})
    assert res["estado"] == "FALLA QM1"
    assert res["outputs"]["Q1"] is False
    assert res["outputs"]["Q3"] is True
    assert client.read_discrete_inputs(0, 4)[0] is False

    # Rearme vía HTTP con I1 presionado: NO debe arrancar solo
    client.write_single_coil(0, True)
    time.sleep(0.08)
    http_post_json(runtime.web_port, "/api/qm1_fault", {"trip": False})
    time.sleep(0.1)
    assert client.read_discrete_inputs(0, 4)[0] is False

    # Soltar y volver a pulsar I1 -> ahora arranca
    client.write_single_coil(0, False)
    time.sleep(0.06)
    client.write_single_coil(0, True)
    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is True)
    client.write_single_coil(0, False)

    # Disparo vía Modbus Coil 3 (I4 = 0)
    client.write_single_coil(3, False)
    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is False, timeout_s=0.3)
    assert client.read_holding_registers(4, 1)[0] == 3  # FALLA QM1


def test_jam_detection_5s_and_telemetry_counters(plc_env) -> None:
    runtime, client = plc_env

    # Arrancar cinta
    client.write_single_coil(0, True)
    wait_until(lambda: client.read_discrete_inputs(0, 4)[0] is True)
    client.write_single_coil(0, False)

    # Contar 2 piezas ingresando (I5) y 1 evacuada (I6 corto)
    for _ in range(2):
        client.write_single_coil(4, True)
        time.sleep(0.06)
        client.write_single_coil(4, False)
        time.sleep(0.06)
    client.write_single_coil(5, True)
    time.sleep(0.06)
    client.write_single_coil(5, False)
    time.sleep(0.08)

    regs = client.read_holding_registers(0, 5)
    assert regs[0] == 1  # piezas_evacuadas
    assert regs[1] == 2  # piezas_ingresadas

    # Bloqueo continuo en S2 (I6 = 1 durante >= 5.0 s)
    client.write_single_coil(5, True)
    wait_until(lambda: client.read_holding_registers(4, 1)[0] == 2, timeout_s=6.0)
    q = client.read_discrete_inputs(0, 4)
    assert q[0] is False and q[2] is True  # Q1=0, Q3=1

    # Despejar S2 y resetear contadores por HTTP
    client.write_single_coil(5, False)
    st_rst = http_post_json(runtime.web_port, "/api/reset_counters", {})
    assert st_rst["telemetry"]["piezas_evacuadas"] == 0
    assert st_rst["telemetry"]["piezas_ingresadas"] == 0


def test_modbus_latency_under_50ms(plc_env) -> None:
    runtime, client = plc_env
    rtts: list[float] = []
    for i in range(50):
        _, rtt_write = client.request(
            struct.pack(">BHHBB", 15, 0, 6, 1, 0b00001110)
        )
        _, rtt_read_di = client.request(struct.pack(">BHH", 2, 0, 4))
        _, rtt_read_reg = client.request(struct.pack(">BHH", 4, 0, 5))
        rtts.extend((rtt_write, rtt_read_di, rtt_read_reg))

    assert max(rtts) < 50.0
    st = http_get_json(runtime.web_port, "/api/status")
    assert st["modbus"]["requests"] >= 150
    assert st["modbus"]["max_proc_latency_ms"] < 50.0
