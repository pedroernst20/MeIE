"""Suite de pruebas unitarias con pytest para la lógica FBD del Siemens LOGO! 24CE."""

from __future__ import annotations

import pytest

from simulador_logica_logo import LogoConveyorPLC, LogoOutputs


def _arrancar_cinta(plc: LogoConveyorPLC) -> LogoOutputs:
    """Ejecuta un pulso válido de Start (I1: 0 -> 1 -> 0) con seguridades OK."""
    plc.step(i1=False, i2=True, i3=True, i4=True, i6=False)
    plc.step(i1=True, i2=True, i3=True, i4=True, i6=False)
    return plc.step(i1=False, i2=True, i3=True, i4=True, i6=False)


def test_01_arranque_normal_y_autoenclavamiento() -> None:
    """Flanco positivo de I1 con I2=I3=I4=1 y S2=0 enclava Q1 y Q2 (baliza verde)."""
    plc = LogoConveyorPLC(dt=0.05)

    out_reposo = plc.step()
    assert out_reposo.q1 is False
    assert out_reposo.q2 is False
    assert out_reposo.q3 is False
    assert out_reposo.q4 is False
    assert out_reposo.estado == "PARADA"

    # Flanco ascendente de I1
    out_start = plc.step(i1=True)
    assert out_start.q1 is True
    assert out_start.q2 is True
    assert out_start.q3 is False
    assert out_start.estado == "MARCHA"

    # Al soltar I1, el RS sostiene Q1 = True
    for _ in range(10):
        out_hold = plc.step(i1=False)
        assert out_hold.q1 is True
        assert out_hold.q2 is True


def test_02_parada_normal_con_evacuacion_exacta_2s() -> None:
    """Al pulsar Stop (I2=0), Q1 permanece energizada exactamente 2.0 s para evacuar."""
    plc = LogoConveyorPLC(dt=0.05, t_off_evac_s=2.0)
    _arrancar_cinta(plc)

    # Se pulsa Stop (I2=0): paso 1 de 40 (t_evac = 0.05 s)
    out = plc.step(i2=False)
    assert out.q1 is True
    assert out.evacuando is True

    # Pasos 2..39 con I2 restaurado a reposo (I2=1): total 1.95 s < 2.00 s
    for step_idx in range(2, 40):
        out = plc.step(i2=True)
        assert out.q1 is True, f"Q1 se cortó antes de tiempo en paso {step_idx}"
        assert out.evacuando is True

    # Paso 40 (40 * 0.05 = 2.00 s): TOF vence y Q1 cae a False
    out_fin = plc.step(i2=True)
    assert out_fin.q1 is False
    assert out_fin.q2 is False
    assert out_fin.evacuando is False
    assert out_fin.estado == "PARADA"


def test_03_corte_instantaneo_por_emergencia_i3() -> None:
    """Emergencia (I3=0) corta Q1 en el mismo ciclo sin esperar los 2 s del TOF."""
    plc = LogoConveyorPLC(dt=0.05)
    _arrancar_cinta(plc)

    out_emerg = plc.step(i3=False)
    assert out_emerg.q1 is False
    assert out_emerg.q2 is False
    assert out_emerg.q3 is True
    assert out_emerg.q4 is True
    assert out_emerg.estado == "EMERGENCIA"


def test_04_corte_instantaneo_por_guardamotor_i4() -> None:
    """Disparo de guardamotor -QM1 (I4=0) corta Q1 instantáneamente y señaliza falla."""
    plc = LogoConveyorPLC(dt=0.05)
    _arrancar_cinta(plc)

    out_qm1 = plc.step(i4=False)
    assert out_qm1.q1 is False
    assert out_qm1.q2 is False
    assert out_qm1.q3 is True
    assert out_qm1.q4 is True
    assert out_qm1.estado == "FALLA QM1"


def test_05_corte_instantaneo_emergencia_durante_evacuacion_sin_reenganche() -> None:
    """Emergencia durante la evacuación de 2 s corta al instante y no reengancha si se suelta."""
    plc = LogoConveyorPLC(dt=0.05)
    _arrancar_cinta(plc)

    # Inicia evacuación (Stop)
    for _ in range(5):  # 0.25 s
        assert plc.step(i2=False).q1 is True

    # Golpe de emergencia a los 0.25 s de evacuación
    out_e = plc.step(i2=True, i3=False)
    assert out_e.q1 is False
    assert out_e.q3 is True

    # Se libera emergencia antes de que venzan los 2.0 s del TOF: Q1 NO debe volver
    for _ in range(40):
        out_after = plc.step(i2=True, i3=True)
        assert out_after.q1 is False


def test_06_inhibicion_rearranque_automatico_con_i1_mantenido() -> None:
    """Si I1 queda pegado/apretado al liberar I3 o rearmar I4, el motor NO arranca solo."""
    plc = LogoConveyorPLC(dt=0.05)
    _arrancar_cinta(plc)

    # Caso A: Emergencia I3=0 mientras operador mantiene I1=1
    plc.step(i1=True, i3=False)
    for _ in range(5):
        out = plc.step(i1=True, i3=False)
        assert out.q1 is False

    # Se libera I3=1 manteniendo I1=1 -> NO debe arrancar
    for _ in range(10):
        out = plc.step(i1=True, i3=True)
        assert out.q1 is False

    # Caso B: Disparo -QM1 (I4=0) con I1=1 y posterior rearme I4=1 con I1=1 -> NO arranca
    plc.step(i1=True, i4=False)
    for _ in range(10):
        out = plc.step(i1=True, i4=True)
        assert out.q1 is False

    # Rearme válido: soltar I1 (1 -> 0) y volver a pulsar I1 (0 -> 1)
    assert plc.step(i1=False, i3=True, i4=True).q1 is False
    out_rearme = plc.step(i1=True, i3=True, i4=True)
    assert out_rearme.q1 is True
    assert out_rearme.estado == "MARCHA"


def test_07_bloqueo_por_s2_5s_y_bocina_intermitente() -> None:
    """S2 ocupado >= 5 s dispara bloqueo, corta Q1, enciende Q3 y pulsa Q4 0.5 s ON / 0.5 s OFF."""
    plc = LogoConveyorPLC(dt=0.05, t_jam_s=5.0, horn_on_s=0.5, horn_off_s=0.5)
    _arrancar_cinta(plc)

    # Ocupación transitoria de S2 por 3.0 s (60 pasos) NO debe disparar bloqueo
    for _ in range(60):
        out = plc.step(i6=True)
        assert out.bloqueo is False
        assert out.q1 is True
    # Se despeja S2 -> TON se reinicia a 0
    assert plc.step(i6=False).bloqueo is False

    # Nueva ocupación continua por 4.95 s (99 pasos): aún no dispara
    for _ in range(99):
        out = plc.step(i6=True)
        assert out.bloqueo is False
        assert out.q1 is True

    # Paso 100 (5.00 s): dispara bloqueo
    out_jam = plc.step(i6=True)
    assert out_jam.bloqueo is True
    assert out_jam.q1 is False
    assert out_jam.q2 is False
    assert out_jam.q3 is True
    assert out_jam.q4 is True  # Primer paso de 0.5 s ON
    assert out_jam.estado == "BLOQUEO"

    # Verificar patrón exacto 0.5 s ON (10 pasos) / 0.5 s OFF (10 pasos) durante 2 ciclos
    # Ya corrimos el paso 1 de los primeros 10 pasos ON:
    q4_trace = [out_jam.q4]
    for _ in range(39):
        q4_trace.append(plc.step(i6=True).q4)

    assert q4_trace[0:10] == [True] * 10
    assert q4_trace[10:20] == [False] * 10
    assert q4_trace[20:30] == [True] * 10
    assert q4_trace[30:40] == [False] * 10


def test_08_despeje_y_rearme_manual_tras_bloqueo() -> None:
    """Tras bloqueo en S2, despejar S2 no arranca solo; requiere despeje + acción manual."""
    plc = LogoConveyorPLC(dt=0.05, t_jam_s=5.0)
    _arrancar_cinta(plc)

    # Provocar bloqueo (100 pasos con S2=1)
    for _ in range(100):
        plc.step(i6=True)
    assert plc.last_outputs is not None and plc.last_outputs.bloqueo is True

    # Intento de Start con S2 todavía obstruido -> sigue bloqueado
    out_aun_bloqueado = plc.step(i1=True, i6=True)
    assert out_aun_bloqueado.bloqueo is True
    assert out_aun_bloqueado.q1 is False
    plc.step(i1=False, i6=True)

    # Despejar S2 (I6=0) sin acción manual -> bloqueo permanece enclavado (no autoarranca)
    for _ in range(10):
        out_despejado = plc.step(i6=False)
        assert out_despejado.bloqueo is True
        assert out_despejado.q1 is False
        assert out_despejado.q3 is True

    # Rearme manual mediante nuevo flanco positivo de Start (I1: 0 -> 1)
    out_rearme = plc.step(i1=True, i6=False)
    assert out_rearme.bloqueo is False
    assert out_rearme.q1 is True
    assert out_rearme.q3 is False
    assert out_rearme.q4 is False
    assert out_rearme.estado == "MARCHA"

    # Verificar también la vía alternativa de reset por Stop (I2=0) tras un segundo bloqueo
    for _ in range(100):
        plc.step(i1=False, i6=True)
    assert plc.last_outputs.bloqueo is True
    # Despejar S2 y pulsar Stop (I2=0) -> limpia bloqueo, mantiene cinta detenida hasta nuevo Start
    out_reset_stop = plc.step(i2=False, i6=False)
    assert out_reset_stop.bloqueo is False
    assert out_reset_stop.q1 is False
    assert out_reset_stop.q3 is False
    assert out_reset_stop.estado == "PARADA"


def test_09_conteo_piezas_horas_y_telemetria_vm() -> None:
    """Verifica conteo por flanco en S1/S2, acumulación de horas, MessageText y mapa VM."""
    plc = LogoConveyorPLC(dt=0.05)

    # S2 con cinta parada NO debe contar piezas
    plc.step(i6=True)
    plc.step(i6=False)
    assert plc.last_outputs is not None
    assert plc.last_outputs.piezas_evacuadas == 0

    # Arrancar cinta (2 pasos con Q1=1: step Start y step release)
    _arrancar_cinta(plc)
    pasos_marcha = 2

    # Simular 3 piezas ingresando por S1 (I5) y 3 piezas saliendo por S2 (I6)
    for _ in range(3):
        plc.step(i5=True, i6=False)
        plc.step(i5=False, i6=True)
        pasos_marcha += 2
    plc.step(i5=False, i6=False)
    pasos_marcha += 1

    # Avanzar marcha adicional para completar exactamente 10.0 s totales con Q1=1 (200 pasos)
    restantes = 200 - pasos_marcha
    for _ in range(restantes):
        out = plc.step()

    assert out.piezas_ingresadas == 3
    assert out.piezas_evacuadas == 3
    assert out.segundos_funcionamiento == pytest.approx(10.0, abs=1e-9)
    assert out.horas_funcionamiento == pytest.approx(10.0 / 3600.0, abs=1e-9)
    assert "EST: MARCHA" in out.display_text
    assert "EV:0003 IN:0003" in out.display_text

    # Verificar tabla de mapeo VM (Opción A Factory I/O)
    assert out.vm_map["V1.0_NQ1_KM1"] is True
    assert out.vm_map["VW2_PiezasEvac"] == 3
    assert out.vm_map["VW4_PiezasIn"] == 3
    assert out.vm_map["VW10_CodigoEstado"] == 1
