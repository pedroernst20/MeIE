#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Memoria de Cálculo Eléctrico y Coordinación de Protecciones (Fase 1)
TP Final - Máquinas e Instalaciones Eléctricas (UTN FRC - 4R2)

Calcula y verifica:
1. Parámetros nominales y de arranque del motor asincrónico trifásico (3.0 kW, 380 V).
2. Dimensionamiento y verificación del alimentador Cu/PVC 2.5 mm^2 bajo AEA 90364-7-771:
   - Factores de corrección por temperatura (35 °C / 40 °C) y agrupamiento
   - Criterio térmico Ib <= Ir <= Iz e I2 <= 1.45 * Iz
   - Caída de tensión en régimen permanente y durante el arranque (L = 25 m)
   - Verificación térmica al cortocircuito (I^2 * t <= k^2 * S^2, k = 115)
3. Selección y coordinación Tipo 2 (IEC 60947-4-1) de aparamenta Siemens SIRIUS:
   - Guardamotor -QM1 (3RV2011-1HA10, 5.5-8.0 A, Ir = 6.62 A, Irm = 104 A, Clase 10)
   - Bloque señalizador de disparo 3RV2921-1M (57-58 / 65-66)
   - Contactor -KM1 (3RT2016-1BB41, 9 A AC-3, bobina 24 V DC + diodo 3RT2916-1DG00)
   - Fuente 6EP3332, PIA comando 5SY4202-7 y PLC LOGO! 24CE (6ED1052-1CC08-0BA2)
4. Generación de CSVs en fase1_calculos/datos/ y gráfico en fase1_calculos/figuras/.
"""

from pathlib import Path
import csv
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    datos_dir = base_dir / "datos"
    figuras_dir = base_dir / "figuras"
    datos_dir.mkdir(parents=True, exist_ok=True)
    figuras_dir.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # 1. DATOS DEL MOTOR ASINCRÓNICO TRIFÁSICO (JAULA DE ARDILLA)
    # =========================================================================
    P_n_W = 3000.0          # Potencia mecánica útil en el eje [W] (3.0 kW / 4.0 HP)
    P_n_HP = P_n_W / 745.7  # Equivalencia mecánica [HP]
    U_n = 380.0             # Tensión nominal de línea [V] (conexión Y)
    f_n = 50.0              # Frecuencia de red [Hz]
    polos = 4               # Número de polos
    n_s = 120.0 * f_n / polos  # Velocidad síncrona [rpm]
    cos_phi = 0.82          # Factor de potencia nominal
    eta = 0.84              # Rendimiento nominal
    k_arranque = 6.5        # Relación Ia / In (arranque directo DOL)
    cos_phi_arr = 0.40      # Factor de potencia típico durante el arranque

    P_abs_W = P_n_W / eta
    S_n_VA = P_abs_W / cos_phi
    sin_phi = math.sqrt(1.0 - cos_phi ** 2)
    Q_n_var = S_n_VA * sin_phi
    I_n = P_n_W / (math.sqrt(3.0) * U_n * cos_phi * eta)
    I_a = k_arranque * I_n
    T_s_est = 9550.0 * (P_n_W / 1000.0) / n_s  # Par de referencia a velocidad síncrona [N.m]

    # =========================================================================
    # 2. DIMENSIONAMIENTO DEL ALIMENTADOR (AEA 90364-7-771, IRAM NM 247-3)
    # =========================================================================
    S_cond = 2.5            # Sección nominal Cu flexible [mm^2]
    L_m = 25.0              # Longitud del alimentador [m]
    # Corriente admisible base AEA 90364-7-771 Tabla 771.16.I (Cu/PVC 70 °C,
    # método B1 en cañería, 3 conductores cargados, T_ref = 40 °C):
    I_z0_aea_40C = 18.0     # [A]
    # Equivalente referencia IEC 60364-5-52 (T_ref = 30 °C, B1, 3 cond.):
    I_z0_iec_30C = 21.0     # [A]

    # Factores de corrección por temperatura respecto a base AEA (40 °C):
    k_T_35C_aea = 1.08      # T_amb = 35 °C (ref. 40 °C AEA)
    k_T_40C_aea = 1.00      # T_amb = 40 °C (ref. 40 °C AEA)
    k_T_45C_aea = 0.91      # T_amb = 45 °C (ref. 40 °C AEA)
    # Factor de corrección por temperatura respecto a base IEC (30 °C):
    k_T_35C_iec = 0.94      # T_amb = 35 °C (ref. 30 °C IEC)
    k_T_40C_iec = 0.87      # T_amb = 40 °C (ref. 30 °C IEC)

    # Factor de agrupamiento (AEA 90364-7-771 Tabla 771.16.IIa, 2 circuitos trifásicos en caño):
    k_agrup_1 = 1.00        # 1 circuito independiente
    k_agrup_2 = 0.80        # 2 circuitos agrupados en un mismo conducto

    # Caso de diseño adoptado (AEA 40 °C, 2 circuitos agrupados en conducto):
    I_z_35C_2c = I_z0_aea_40C * k_T_35C_aea * k_agrup_2
    I_z_40C_2c = I_z0_aea_40C * k_T_40C_aea * k_agrup_2
    I_z_45C_2c = I_z0_aea_40C * k_T_45C_aea * k_agrup_2
    I_z_iec_40C_2c = I_z0_iec_30C * k_T_40C_iec * k_agrup_2

    I_z = I_z_40C_2c        # Valor de diseño adoptado [A]

    # Calibración del guardamotor -QM1 (3RV2011-1HA10, rango 5.5 - 8.0 A)
    I_r = round(I_n, 2)     # 6.62 A
    I_b = I_n
    I_2_disp = 1.20 * I_r   # Corriente convencional de disparo térmico (IEC 60947-4-1)
    I_z_145 = 1.45 * I_z    # Límite normativo 1.45 * Iz (AEA 90364-4-43)

    criterio_termico_1 = (I_b <= I_r <= I_z)
    criterio_termico_2 = (I_2_disp <= I_z_145)

    # Caída de tensión (L = 25 m, cobre a temperatura máxima de servicio 70 °C)
    # Resistividad Cu a 20 °C: 0.01724 ohm.mm^2/m; a 70 °C (alpha=0.00393/K): 0.02063
    # Con valor conservador reglamentario de proyecto (rho_70 = 0.0222 ohm.mm^2/m,
    # considerando tolerancia de cable flexible clase 5 e impedancia de conducto):
    rho_20 = 0.01724
    alpha_cu = 0.00393
    rho_70_teo = rho_20 * (1.0 + alpha_cu * (70.0 - 20.0))  # 0.02063 ohm.mm^2/m
    rho_70_aea = 0.0222     # [ohm.mm^2/m] valor conservador (R = 8.88 ohm/km)
    R_km = (rho_70_aea / S_cond) * 1000.0   # [ohm/km] = 8.88 ohm/km
    X_km = 0.08                             # [ohm/km] reactancia típica en cañería
    L_km = L_m / 1000.0

    # Régimen nominal (cos_phi = 0.82)
    sin_phi_arr = math.sqrt(1.0 - cos_phi_arr ** 2)
    dU_reg_V = math.sqrt(3.0) * I_n * L_km * (R_km * cos_phi + X_km * sin_phi)
    dU_reg_pct = 100.0 * dU_reg_V / U_n

    # Arranque directo (Ia = 6.5 * In, cos_phi_arr = 0.40 y cota resistiva cos_phi = 0.82)
    dU_arr_V = math.sqrt(3.0) * I_a * L_km * (R_km * cos_phi_arr + X_km * sin_phi_arr)
    dU_arr_pct = 100.0 * dU_arr_V / U_n
    dU_arr_max_V = math.sqrt(3.0) * I_a * L_km * (R_km * cos_phi + X_km * sin_phi)
    dU_arr_max_pct = 100.0 * dU_arr_max_V / U_n

    # Verificación al cortocircuito (I^2 * t <= k^2 * S^2)
    k_cu_pvc = 115.0        # [A.s^(1/2)/mm^2] para Cu / PVC <= 300 mm^2 (AEA 90364)
    E_adm_A2s = (k_cu_pvc ** 2) * (S_cond ** 2)  # 82656.25 A^2.s
    t_mag_s = 0.010         # Tiempo típico de despeje magnético (10 ms)
    I_cc_max_10ms = math.sqrt(E_adm_A2s / t_mag_s)  # 2875 A sin limitación
    I_cc_ref = 2500.0       # Corriente de cortocircuito de verificación sin limitación [A]
    E_cc_ref_A2s = (I_cc_ref ** 2) * t_mag_s
    t_adm_ref_ms = 1000.0 * E_adm_A2s / (I_cc_ref ** 2)

    # =========================================================================
    # 3. APARAMENTA SIEMENS SIRIUS Y COMANDO 24 V DC
    # =========================================================================
    # Guardamotor -QM1: Siemens SIRIUS 3RV2011-1HA10
    I_rm = 13.0 * 8.0       # 104.0 A (disparo magnético fijo a 13 x Iu_max = 13 x 8 A)
    M_rm = I_rm / I_r       # Múltiplo respecto a Ir = 6.62 A (~15.71)
    I_cu_kA = 100.0         # Poder de corte último a 400 V [kA]
    margen_arr_mag = I_rm / I_a  # Relación Irm / Ia

    # Contactor -KM1: Siemens SIRIUS 3RT2016-1BB41
    I_km1_ac3 = 9.0         # [A] a 400 V AC-3
    P_bobina_W = 4.0        # [W] potencia bobina 24 V DC
    U_cmd_DC = 24.0         # [V]
    I_bobina_A = P_bobina_W / U_cmd_DC  # 0.167 A
    I_do_logo_max = 0.30    # [A] salida a transistor LOGO! 24CE

    # Fuente LOGO!Power 6EP3332 (230 VAC / 24 VDC, 2.5 A) y PIA 5SY4202-7 (2 A C)
    I_fuente_DC = 2.5       # [A]
    P_fuente_DC = U_cmd_DC * I_fuente_DC  # 60 W
    I_carga_DC_est = I_bobina_A + 0.18 + 0.15 + 0.10  # Bobina + LOGO! + balizas + sensores

    # =========================================================================
    # 4. CURVA TIEMPO-CORRIENTE CLASE 10 DEL GUARDAMOTOR -QM1 (3RV2011-1HA10)
    # =========================================================================
    # Modelo térmico de primer orden calibrado a IEC 60947-4-1 Clase 10:
    #   - M <= 1.05: no dispara (t >= 7200 s)
    #   - M = 1.20: dispara en t < 7200 s
    #   - M = 1.50: dispara en t < 240 s (4 min, Clase 10)
    #   - M = 7.20: dispara entre 4 s y 10 s desde estado frío
    #   - M >= M_rm (I >= 104 A): disparo magnético instantáneo <= 10 ms
    tau_th = 280.0          # Constante de tiempo térmica equivalente [s]
    M_th = 1.125            # Umbral asintótico de disparo térmico (entre 1.05 y 1.20)

    def tiempo_termico_frio(m: float) -> float:
        if m <= M_th:
            return float("nan")
        return tau_th * math.log((m ** 2) / (m ** 2 - M_th ** 2))

    def tiempo_termico_caliente(m: float) -> float:
        if m <= M_th:
            return float("nan")
        return tau_th * math.log((m ** 2 - 1.0) / (m ** 2 - M_th ** 2))

    # Puntos desde M = 1.05 hasta M = 20.0 (incluyendo hitos exactos)
    multiplos_base = np.concatenate([
        np.array([1.05, 1.10, 1.125]),
        np.geomspace(1.14, 1.49, 15),
        np.array([1.20, 1.50]),
        np.geomspace(1.55, 6.45, 25),
        np.array([k_arranque, 7.20]),
        np.geomspace(7.30, M_rm - 0.02, 20),
        np.array([M_rm - 0.001, M_rm, M_rm + 0.001]),
        np.linspace(M_rm + 0.3, 20.0, 12),
    ])
    multiplos = np.unique(np.round(multiplos_base, 4))

    csv_curva_path = datos_dir / "curva_qm1_clase10.csv"
    filas_curva = []
    for m in multiplos:
        i_val = m * I_r
        if m < M_rm:
            tf = tiempo_termico_frio(m)
            tc = tiempo_termico_caliente(m)
            tm = float("nan")
            zona = "sin_disparo" if m <= M_th else "termica"
        else:
            tf = float("nan")
            tc = float("nan")
            tm = t_mag_s
            zona = "magnetica"
        filas_curva.append((m, i_val, tf, tc, tm, zona))

    with open(csv_curva_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "multiplo_I_Ir", "corriente_A", "t_fria_s",
            "t_caliente_s", "t_magnetico_s", "zona"
        ])
        for m, i_val, tf, tc, tm, zona in filas_curva:
            writer.writerow([
                f"{m:.4f}",
                f"{i_val:.4f}",
                "nan" if math.isnan(tf) else f"{tf:.4f}",
                "nan" if math.isnan(tc) else f"{tc:.4f}",
                "nan" if math.isnan(tm) else f"{tm:.4f}",
                zona,
            ])

    # CSV específico de la envolvente combinada (térmica + escalón magnético) para pgfplots
    csv_env_path = datos_dir / "curva_qm1_envolvente.csv"
    with open(csv_env_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["multiplo_I_Ir", "corriente_A", "t_fria_env_s", "t_caliente_env_s"])
        for m, i_val, tf, tc, tm, zona in filas_curva:
            if m <= M_th:
                continue
            if m < M_rm:
                writer.writerow([f"{m:.4f}", f"{i_val:.4f}", f"{tf:.4f}", f"{tc:.4f}"])
            elif abs(m - M_rm) < 0.002:
                # Punto exacto del escalón vertical en Irm = 104 A
                if m < M_rm:
                    writer.writerow([f"{m:.4f}", f"{i_val:.4f}", f"{tf:.4f}", f"{tc:.4f}"])
                else:
                    writer.writerow([f"{m:.4f}", f"{i_val:.4f}", f"{t_mag_s:.4f}", f"{t_mag_s:.4f}"])
            else:
                writer.writerow([f"{m:.4f}", f"{i_val:.4f}", f"{t_mag_s:.4f}", f"{t_mag_s:.4f}"])

    # CSV de puntos clave solicitados (In, 1.2*In, 1.5*In, Ia=43 A, 7.2*Ir, Irm=104 A)
    puntos_clave = [
        ("In_nominal", 1.00, I_r, float("nan"), float("nan"), "Servicio nominal permanente"),
        ("1.05_Ir_no_disparo", 1.05, 1.05 * I_r, float("nan"), float("nan"), "Límite convencional de no disparo (>2 h)"),
        ("1.20_In_sobrecarga", 1.20, 1.20 * I_r, tiempo_termico_frio(1.20), tiempo_termico_caliente(1.20), "Disparo térmico garantizado < 2 h"),
        ("1.50_Ir_clase10", 1.50, 1.50 * I_r, tiempo_termico_frio(1.50), tiempo_termico_caliente(1.50), "Verificación Clase 10 (< 240 s)"),
        ("Ia_arranque_DOL", k_arranque, I_a, tiempo_termico_frio(k_arranque), tiempo_termico_caliente(k_arranque), "Arranque directo (6.5 * In = 43.0 A)"),
        ("7.20_Ir_clase10", 7.20, 7.20 * I_r, tiempo_termico_frio(7.20), tiempo_termico_caliente(7.20), "Banda normativa Clase 10 (4 - 10 s)"),
        ("Irm_disparo_magnetico", M_rm, I_rm, t_mag_s, t_mag_s, "Umbral disparo magnético fijo (13 * 8 A)"),
    ]
    csv_puntos_path = datos_dir / "puntos_clave_qm1.csv"
    with open(csv_puntos_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["etiqueta", "multiplo_I_Ir", "corriente_A", "t_fria_s", "t_caliente_s", "descripcion"])
        for etiq, m, i_val, tf, tc, desc in puntos_clave:
            writer.writerow([
                etiq,
                f"{m:.4f}",
                f"{i_val:.4f}",
                "nan" if math.isnan(tf) else f"{tf:.4f}",
                "nan" if math.isnan(tc) else f"{tc:.4f}",
                desc,
            ])

    # CSV resumen general de parámetros calculados
    csv_resumen_path = datos_dir / "resumen_calculo_fase1.csv"
    resumen_rows = [
        ("Motor", "Pn", f"{P_n_W/1000.0:.2f}", "kW", "Potencia mecánica nominal"),
        ("Motor", "Pn_HP", f"{P_n_HP:.2f}", "HP", "Equivalencia mecánica"),
        ("Motor", "Un", f"{U_n:.1f}", "V", "Tensión nominal trifásica (Y)"),
        ("Motor", "n_s", f"{n_s:.0f}", "rpm", "Velocidad síncrona (4 polos, 50 Hz)"),
        ("Motor", "P_abs", f"{P_abs_W:.2f}", "W", "Potencia eléctrica absorbida"),
        ("Motor", "S_n", f"{S_n_VA:.2f}", "VA", "Potencia aparente nominal"),
        ("Motor", "Q_n", f"{Q_n_var:.2f}", "var", "Potencia reactiva nominal"),
        ("Motor", "In", f"{I_n:.2f}", "A", "Corriente nominal de línea"),
        ("Motor", "Ia", f"{I_a:.2f}", "A", "Corriente de arranque directo (6.5 * In)"),
        ("Alimentador", "Seccion_S", f"{S_cond:.1f}", "mm2", "Cu flexible IRAM NM 247-3 PVC 70 C"),
        ("Alimentador", "Iz0_AEA_40C", f"{I_z0_aea_40C:.2f}", "A", "Corriente admisible base B1 40 C"),
        ("Alimentador", "Iz_40C_2circ", f"{I_z_40C_2c:.2f}", "A", "Corriente admisible corregida (kT=1.00, ka=0.80)"),
        ("Alimentador", "Iz_35C_2circ", f"{I_z_35C_2c:.2f}", "A", "Corriente admisible a 35 C (kT=1.08, ka=0.80)"),
        ("Alimentador", "dU_regimen_V", f"{dU_reg_V:.3f}", "V", "Caída de tensión en régimen (L=25 m)"),
        ("Alimentador", "dU_regimen_pct", f"{dU_reg_pct:.3f}", "%", "Caída de tensión porcentual en régimen"),
        ("Alimentador", "dU_arranque_V", f"{dU_arr_V:.3f}", "V", "Caída de tensión en arranque (cos_phi_a=0.40)"),
        ("Alimentador", "dU_arranque_pct", f"{dU_arr_pct:.3f}", "%", "Caída de tensión porcentual en arranque"),
        ("Alimentador", "k2S2", f"{E_adm_A2s:.2f}", "A2s", "Energía térmica admisible al cortocircuito"),
        ("Guardamotor", "Ir", f"{I_r:.2f}", "A", "Calibración térmica 3RV2011-1HA10"),
        ("Guardamotor", "Irm", f"{I_rm:.2f}", "A", "Disparo magnético fijo (13 * 8 A)"),
        ("Guardamotor", "Margen_Irm_Ia", f"{margen_arr_mag:.2f}", "-", "Relación Irm / Ia"),
        ("Comando", "I_bobina_KM1", f"{I_bobina_A:.3f}", "A", "Consumo bobina 3RT2016-1BB41 (4 W / 24 VDC)"),
    ]
    with open(csv_resumen_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["subsistema", "parametro", "valor", "unidad", "observacion"])
        writer.writerows(resumen_rows)

    # =========================================================================
    # 5. GRÁFICO DE VERIFICACIÓN MATPLOTLIB
    # =========================================================================
    fig, ax = plt.subplots(figsize=(8.2, 5.4), dpi=200)

    m_plot = np.array([r[0] for r in filas_curva if not math.isnan(r[2])])
    i_plot = m_plot * I_r
    tf_plot = np.array([r[2] for r in filas_curva if not math.isnan(r[2])])
    tc_plot = np.array([r[3] for r in filas_curva if not math.isnan(r[3])])

    # Rama térmica fría y caliente + escalón magnético en Irm = 104 A
    i_fria_full = np.concatenate([i_plot, [I_rm, 20.0 * I_r]])
    t_fria_full = np.concatenate([tf_plot, [t_mag_s, t_mag_s]])
    i_cal_full = np.concatenate([i_plot, [I_rm, 20.0 * I_r]])
    t_cal_full = np.concatenate([tc_plot, [t_mag_s, t_mag_s]])

    ax.fill_between(i_fria_full, t_cal_full, t_fria_full, color="#1f77b4", alpha=0.18,
                    label="Banda térmica Clase 10 (caliente / fría)")
    ax.loglog(i_fria_full, t_fria_full, color="#1f77b4", linewidth=2.0, label="Curva fría (3RV2011-1HA10)")
    ax.loglog(i_cal_full, t_cal_full, color="#0d47a1", linewidth=1.6, linestyle="--", label="Curva caliente (estado nominal previo)")

    # Líneas verticales de referencia: In, 1.2*In, Ia, Irm
    ax.axvline(I_r, color="#2e7d32", linestyle=":", linewidth=1.3, label=f"$I_n = I_r = {I_r:.2f}$ A")
    ax.axvline(1.20 * I_r, color="#f57c00", linestyle="-.", linewidth=1.3, label=f"$1.2\\,I_n = {1.20*I_r:.2f}$ A (disparo < 2 h)")
    ax.axvline(I_a, color="#d32f2f", linestyle="--", linewidth=1.5, label=f"$I_a = 6.5\\,I_n = {I_a:.1f}$ A (arranque)")
    ax.axvline(I_rm, color="#6a1b9a", linestyle="-", linewidth=1.3, alpha=0.7, label=f"$I_{{rm}} = {I_rm:.0f}$ A (disparo magnético)")

    # Puntos destacados
    t_12_f = tiempo_termico_frio(1.20)
    t_ia_f = tiempo_termico_frio(k_arranque)
    t_ia_c = tiempo_termico_caliente(k_arranque)
    ax.scatter([1.20 * I_r, I_a, I_a, I_rm], [t_12_f, t_ia_f, t_ia_c, t_mag_s],
               color=["#f57c00", "#d32f2f", "#d32f2f", "#6a1b9a"], zorder=5, s=42)

    ax.annotate(f"1.2 $I_n$ ({t_12_f:.0f} s)", xy=(1.20 * I_r, t_12_f),
                xytext=(1.35 * I_r, t_12_f * 1.45), fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color="#f57c00", lw=0.9))
    ax.annotate(f"$I_a$ fría ({t_ia_f:.2f} s)", xy=(I_a, t_ia_f),
                xytext=(I_a * 0.42, t_ia_f * 2.2), fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color="#d32f2f", lw=0.9))
    ax.annotate(f"$I_a$ cal. ({t_ia_c:.2f} s)", xy=(I_a, t_ia_c),
                xytext=(I_a * 0.36, t_ia_c * 0.38), fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color="#d32f2f", lw=0.9))
    ax.annotate(f"$I_{{rm}} = 104$ A\n(t <= 10 ms)", xy=(I_rm, t_mag_s),
                xytext=(I_rm * 0.62, 0.035), fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color="#6a1b9a", lw=0.9))

    ax.set_xlim(I_r * 0.95, 21.0 * I_r)
    ax.set_ylim(0.005, 10000.0)
    ax.set_xlabel("Corriente $I$ [A] (escala logarítmica)", fontsize=10)
    ax.set_ylabel("Tiempo de disparo $t$ [s] (escala logarítmica)", fontsize=10)
    ax.set_title("Curva Tiempo-Corriente Guardamotor -QM1 (Siemens SIRIUS 3RV2011-1HA10, Clase 10, $I_r = 6.62$ A)", fontsize=10.5)
    ax.grid(True, which="both", linestyle=":", alpha=0.55)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.92)

    fig_path = figuras_dir / "curva_proteccion_qm1.png"
    fig.tight_layout()
    fig.savefig(fig_path)
    plt.close(fig)

    # =========================================================================
    # 6. REPORTE DE VERIFICACIÓN POR CONSOLA
    # =========================================================================
    print("=" * 76)
    print("FASE 1 - MEMORIA DE CÁLCULO ELÉCTRICO Y PROTECCIONES (VERIFICADO)")
    print("=" * 76)
    print(f"Motor 4 polos 50 Hz 380 V (Y): Pn = {P_n_W/1000:.2f} kW ({P_n_HP:.2f} HP), n_s = {n_s:.0f} rpm")
    print(f"  P_abs = {P_abs_W:.2f} W | S_n = {S_n_VA:.2f} VA | Q_n = {Q_n_var:.2f} var")
    print(f"  In = {I_n:.4f} A -> Adoptado Ir = {I_r:.2f} A")
    print(f"  Ia = {k_arranque:.1f} * In = {I_a:.2f} A")
    print("-" * 76)
    print(f"Alimentador Cu/PVC 70 C (IRAM NM 247-3), S = {S_cond:.1f} mm2, L = {L_m:.1f} m:")
    print(f"  Iz0 (AEA 40 C, B1, 3 cond.) = {I_z0_aea_40C:.2f} A | (IEC 30 C) = {I_z0_iec_30C:.2f} A")
    print(f"  Iz (40 C, 2 circ. ka=0.80)  = {I_z_40C_2c:.2f} A | (35 C, 2 circ.) = {I_z_35C_2c:.2f} A | (45 C, 2 circ.) = {I_z_45C_2c:.2f} A")
    print(f"  Iz (IEC 40 C kT=0.87, ka=0.80) = {I_z_iec_40C_2c:.2f} A")
    print(f"  Criterio Ib <= Ir <= Iz: {I_b:.2f} <= {I_r:.2f} <= {I_z:.2f} -> {criterio_termico_1}")
    print(f"  Criterio I2 <= 1.45*Iz : {I_2_disp:.2f} <= {I_z_145:.2f} -> {criterio_termico_2}")
    print(f"  Caida tension regimen (L=25 m, cos_phi=0.82): dU = {dU_reg_V:.3f} V ({dU_reg_pct:.3f} % <= 3 %)")
    print(f"  Caida tension arranque (Ia={I_a:.2f} A, cos_phi_a=0.40): dU_a = {dU_arr_V:.3f} V ({dU_arr_pct:.3f} % <= 15 %)")
    print(f"  Caida tension arranque cota max (cos_phi=0.82): dU_a_max = {dU_arr_max_V:.3f} V ({dU_arr_max_pct:.3f} %)")
    print(f"  Cortocircuito (k=115, S=2.5 mm2): k^2*S^2 = {E_adm_A2s:.2f} A^2.s")
    print(f"  Icc sin limitacion en t=10 ms: I_max = {I_cc_max_10ms:.1f} A (a 2500 A: I^2*t={E_cc_ref_A2s:.0f} A^2.s, t_adm={t_adm_ref_ms:.2f} ms)")
    print("-" * 76)
    print("Guardamotor -QM1 Siemens SIRIUS 3RV2011-1HA10 (5.5-8.0 A, Clase 10, Icu=100 kA):")
    print(f"  Ir = {I_r:.2f} A | Irm = {I_rm:.1f} A ({M_rm:.2f} * Ir) | Margen Irm/Ia = {margen_arr_mag:.2f}")
    print(f"  1.05 * Ir ({1.05*I_r:.2f} A): No dispara (>= 7200 s)")
    print(f"  1.20 * Ir ({1.20*I_r:.2f} A): t_fria = {tiempo_termico_frio(1.20):.1f} s | t_cal = {tiempo_termico_caliente(1.20):.1f} s (< 7200 s)")
    print(f"  1.50 * Ir ({1.50*I_r:.2f} A): t_fria = {tiempo_termico_frio(1.50):.1f} s | t_cal = {tiempo_termico_caliente(1.50):.1f} s (< 240 s)")
    print(f"  6.50 * Ir (Ia={I_a:.2f} A): t_fria = {tiempo_termico_frio(k_arranque):.2f} s | t_cal = {tiempo_termico_caliente(k_arranque):.2f} s")
    print(f"  7.20 * Ir ({7.20*I_r:.2f} A): t_fria = {tiempo_termico_frio(7.20):.2f} s (banda 4-10 s) | t_cal = {tiempo_termico_caliente(7.20):.2f} s")
    print("-" * 76)
    print(f"Contactor -KM1 3RT2016-1BB41 (9 A AC-3): I_bobina = {I_bobina_A:.3f} A < {I_do_logo_max:.2f} A (LOGO! 24CE)")
    print(f"Fuente LOGO!Power 6EP3332 (2.5 A / 60 W): I_carga_est = {I_carga_DC_est:.2f} A ({100*I_carga_DC_est/I_fuente_DC:.1f} %)")
    print("-" * 76)
    print("Archivos generados:")
    for p in [csv_curva_path, csv_env_path, csv_puntos_path, csv_resumen_path, fig_path]:
        print(f"  - {p}")
    print("=" * 76)


if __name__ == "__main__":
    main()
