"""Build, validate, and simulate the 4-bit Sequential Binary Multiplication Hardware (.cv).

Generates:
  c:/Users/Dinesh/Downloads/COA ASSIGNMENT/Binary_Multiplication_Hardware_COA.cv

Scopes (child-first order for CircuitVerse import):
  1. Full_Adder_1bit
  2. Binary_Adder_4bit
  3. Reg_4bit_4Mode
  4. Counter_3bit_Down
  5. Control_Unit_FSM
  6. Binary_Multiplier_4bit_Main (Main top-level scope)
"""

import json
import sys
from pathlib import Path

SKILL_SCRIPTS = Path(
    r"c:\Users\Dinesh\Downloads\COA_Project_Skills_Bundle (1)\.agents\skills\coa-circuitverse-project\scripts"
)
sys.path.insert(0, str(SKILL_SCRIPTS))

from circuitverse_cli import (
    ScopeBuilder,
    check_geometric_wire_collisions,
    check_graph_integrity,
)


def build_full_adder(scope_id: int) -> ScopeBuilder:
    sb = ScopeBuilder(scope_id, "Full_Adder_1bit")
    sb.add_text(40, 20, "1-Bit Full Adder: Sum = A^B^Cin, Cout = AB + Cin(A^B)", 14)

    a = sb.add_input(60, 100, "A", 1, layout_xy=(0, 20))
    b = sb.add_input(60, 150, "B", 1, layout_xy=(0, 40))
    cin = sb.add_input(60, 220, "Cin", 1, layout_xy=(0, 60))

    # XOR1: A ^ B
    x1_in, x1_out = sb.add_gate("XorGate", 200, 110, n_inputs=2)
    # XOR2: (A ^ B) ^ Cin -> Sum
    x2_in, x2_out = sb.add_gate("XorGate", 360, 120, n_inputs=2)
    # AND1: A & B
    a1_in, a1_out = sb.add_gate("AndGate", 200, 250, n_inputs=2)
    # AND2: Cin & (A ^ B)
    a2_in, a2_out = sb.add_gate("AndGate", 360, 200, n_inputs=2)
    # OR1: Cout = AND1 | AND2
    or_in, or_out = sb.add_gate("OrGate", 480, 230, n_inputs=2)

    sum_out = sb.add_output(580, 120, "Sum", 1, layout_xy=(100, 20))
    cout_out = sb.add_output(580, 230, "Cout", 1, layout_xy=(100, 40))

    # Wire A (y=100) to x1_in[0] (180,100) and a1_in[0] (190,240)
    ja = sb.junc(120, 100)
    sb.wire(a, ja, x1_in[0])
    sb.wire(ja, (120, 240), a1_in[0])

    # Wire B (y=150) to x1_in[1] (180,120) and a1_in[1] (190,260)
    jb = sb.junc(140, 150)
    sb.wire(b, jb)
    sb.wire(jb, (140, 120), x1_in[1])
    sb.wire(jb, (140, 260), a1_in[1])

    # Wire Cin (y=220) to a2_in[1] (350,210) and x2_in[1] (340,130)
    jcin = sb.junc(280, 220)
    jcin2 = sb.junc(280, 210)
    sb.wire(cin, jcin, jcin2, a2_in[1])
    sb.wire(jcin2, (280, 130), x2_in[1])

    # Wire x1_out (220,110) to x2_in[0] (340,110) and a2_in[0] (350,190)
    jx1 = sb.junc(250, 110)
    sb.wire(x1_out, jx1, x2_in[0])
    sb.wire(jx1, (250, 190), a2_in[0])

    # Wire x2_out -> Sum
    sb.wire(x2_out, sum_out)

    # Wire a2_out (380,200) -> or_in[0] (470,220)
    sb.wire(a2_out, (420, 200), (420, 220), or_in[0])
    # Wire a1_out (220,250) -> or_in[1] (470,240)
    sb.wire(a1_out, (440, 250), (440, 240), or_in[1])
    # Wire or_out -> Cout
    sb.wire(or_out, cout_out)

    return sb


def build_adder_4bit(scope_id: int, fa_scope: ScopeBuilder) -> ScopeBuilder:
    sb = ScopeBuilder(scope_id, "Binary_Adder_4bit")
    sb.add_text(40, 20, "4-Bit Ripple-Carry Binary Adder (A + B + Cin -> Sum, Cout)", 14)

    a_in = sb.add_input(60, 140, "A", 4, layout_xy=(0, 20))
    b_in = sb.add_input(60, 260, "B", 4, layout_xy=(0, 40))
    cin_in = sb.add_input(60, 380, "Cin", 1, layout_xy=(0, 60))

    # Splitters: 4-bit -> [1, 1, 1, 1] (outputs[0] is LSB bit 0, outputs[3] is MSB bit 3)
    sp_a_in, sp_a_outs = sb.add_splitter(160, 140, "RIGHT", 4, [1, 1, 1, 1])
    sp_b_in, sp_b_outs = sb.add_splitter(160, 260, "RIGHT", 4, [1, 1, 1, 1])

    sb.wire(a_in, (130, 140), (130, 170), sp_a_in)
    sb.wire(b_in, (130, 260), (130, 290), sp_b_in)

    # 4 Full Adders stacked vertically or horizontally?
    # Horizontally spaced by 180px so carries flow cleanly left-to-right!
    fa_ins = []
    fa_outs = []
    for i in range(4):
        fx = 280 + i * 180
        fy = 200
        ins, outs = sb.add_subcircuit(fx, fy, fa_scope, label=f"FA{i}")
        fa_ins.append(ins)
        fa_outs.append(outs)

    # Connect A[i] and B[i] to FA[i] without crossing!
    # sp_a_outs[i] are at x=180, y = 140 + (-40 + 20*i) = 100, 120, 140, 160
    # sp_b_outs[i] are at x=180, y = 260 + (-40 + 20*i) = 220, 240, 260, 280
    # FA[i] inputs: A at (fx, 220), B at (fx, 240), Cin at (fx, 260)
    # Route A[i] above (y = 60 + 10*i) and drop down at fx - 20 -> (fx-20, 220) -> (fx, 220)
    for i in range(4):
        fx = 280 + i * 180
        lane_a = 60 + i * 10
        sb.wire(sp_a_outs[i], (190 + i * 10, 100 + i * 20), (190 + i * 10, lane_a), (fx - 20, lane_a), (fx - 20, 220), fa_ins[i][0])

        lane_b = 330 + i * 10
        sb.wire(sp_b_outs[i], (190 + i * 10, 220 + i * 20), (190 + i * 10, lane_b), (fx - 30, lane_b), (fx - 30, 240), fa_ins[i][1])

    # Cin -> FA0.Cin
    sb.wire(cin_in, (240, 380), (240, 260), fa_ins[0][2])

    # Ripple carry: FA[i].Cout (fx+100, 240) -> FA[i+1].Cin (fx+180, 260)
    for i in range(3):
        fx = 280 + i * 180
        sb.wire(fa_outs[i][1], (fx + 120, 240), (fx + 120, 260), fa_ins[i + 1][2])

    # Merge Sum[0..3] with a LEFT-facing Splitter (or RIGHT-facing? Wait: RIGHT splitter has inp1 on left, outputs on right;
    # for merging 4x1-bit into 1x4-bit, a LEFT-facing splitter has outputs on LEFT (x-20) and inp1 on RIGHT (x+10)!
    sp_s_in, sp_s_outs = sb.add_splitter(1060, 180, "LEFT", 4, [1, 1, 1, 1])
    # In LEFT direction: _rot(20, -40+20*i, "LEFT") = (-20, 40-20*i) -> outputs[0] at y=220, outputs[1]=200, outputs[2]=180, outputs[3]=160
    for i in range(4):
        fx = 280 + i * 180
        lane_s = 120 + i * 10
        sb.wire(fa_outs[i][0], (fx + 120, 220), (fx + 120, lane_s), (1020 - i * 10, lane_s), (1020 - i * 10, 220 - i * 20), sp_s_outs[i])

    sum_out = sb.add_output(1160, 150, "Sum", 4, layout_xy=(100, 20))
    cout_out = sb.add_output(1160, 260, "Cout", 1, layout_xy=(100, 40))

    sb.wire(sp_s_in, sum_out)
    sb.wire(fa_outs[3][1], (940, 240), (940, 260), cout_out)

    return sb


def build_reg_4bit_4mode(scope_id: int) -> ScopeBuilder:
    """4-bit Register with 2-bit Mode:
    Mode 00: Hold (Q)
    Mode 01: Load D_in
    Mode 10: Right-Shift ({Serial_in, Q[3:1]})
    Mode 11: Clear (0000)
    """
    sb = ScopeBuilder(scope_id, "Reg_4bit_4Mode")
    sb.add_text(40, 20, "4-Bit Register (Mode: 00=Hold, 01=Load, 10=RShift, 11=Clear)", 14)

    d_in = sb.add_input(60, 120, "D_in", 4, layout_xy=(0, 20))
    ser_in = sb.add_input(60, 220, "Serial_in", 1, layout_xy=(0, 40))
    mode_in = sb.add_input(60, 280, "Mode", 2, layout_xy=(0, 60))
    clk_in = sb.add_input(60, 340, "Clk", 1, layout_xy=(0, 80))
    rst_in = sb.add_input(60, 400, "Rst", 1, layout_xy=(0, 100))

    zero_c = sb.add_const(160, 460, "0", "0", 1)
    one_c = sb.add_const(160, 500, "1", "1", 1)

    sp_d_in, sp_d_outs = sb.add_splitter(160, 120, "RIGHT", 4, [1, 1, 1, 1])
    sb.wire(d_in, (130, 120), (130, 150), sp_d_in)

    # 4 bit-slices placed at x = 360 + i*200, y = 200 (bit 0 = LSB, bit 3 = MSB)
    muxes = []
    dffs = []
    for i in range(4):
        bx = 360 + i * 240
        inps, ctrl, out = sb.add_mux(bx, 200, bit_width=1, ctrl_bits=2, label=f"M{i}")
        dff = sb.add_dff(bx + 100, 210, label=f"FF{i}")
        muxes.append((inps, ctrl, out))
        dffs.append(dff)
        sb.wire(out, dff["d"])

    # Common buses: Mode (y=520), Clk (y=540), Rst (y=560), Zero (y=580), One (y=600)
    # Wait: keep each bus on its own horizontal y-track with no crossings!
    # Mode -> mux[i].ctrl at (bx, 230)
    m_bus = sb.junc(120, 520, bit_width=2)
    sb.wire(mode_in, (120, 280), m_bus)
    for i in range(4):
        bx = 360 + i * 240
        if i < 3:
            jm = sb.junc(bx, 520, bit_width=2)
            sb.wire(m_bus, jm)
            sb.wire(jm, muxes[i][1])
            m_bus = jm
        else:
            sb.wire(m_bus, (bx, 520), muxes[i][1])

    # Clk -> dff[i].clk at (bx+80, 220)
    c_bus = sb.junc(100, 540)
    sb.wire(clk_in, (100, 340), c_bus)
    for i in range(4):
        bx = 360 + i * 240
        tx = bx + 60
        if i < 3:
            jc = sb.junc(tx, 540)
            sb.wire(c_bus, jc)
            sb.wire(jc, (tx, 220), dffs[i]["clk"])
            c_bus = jc
        else:
            sb.wire(c_bus, (tx, 540), (tx, 220), dffs[i]["clk"])

    # Rst -> dff[i].rst at (bx+110, 230)
    r_bus = sb.junc(80, 560)
    sb.wire(rst_in, (80, 400), r_bus)
    for i in range(4):
        bx = 360 + i * 240
        tx = bx + 110
        if i < 3:
            jr = sb.junc(tx, 560)
            sb.wire(r_bus, jr)
            sb.wire(jr, dffs[i]["rst"])
            r_bus = jr
        else:
            sb.wire(r_bus, (tx, 560), dffs[i]["rst"])

    # Enable = 1 -> dff[i].en at (bx+90, 230)
    e_bus = sb.junc(200, 500)
    sb.wire(one_c, e_bus)
    for i in range(4):
        bx = 360 + i * 240
        tx = bx + 90
        if i < 3:
            je = sb.junc(tx, 500)
            sb.wire(e_bus, je)
            sb.wire(je, dffs[i]["en"])
            e_bus = je
        else:
            sb.wire(e_bus, (tx, 500), dffs[i]["en"])

    # Zero -> dff[i].pre (bx+100, 230) and mux[i].inps[3] (bx-20, 230)
    z_bus = sb.junc(220, 460)
    sb.wire(zero_c, z_bus)
    for i in range(4):
        bx = 360 + i * 240
        # To mux[i].inps[3] at (bx-20, 230)
        jz1 = sb.junc(bx - 40, 460)
        sb.wire(z_bus, jz1)
        sb.wire(jz1, (bx - 40, 230), muxes[i][0][3])
        # To dff[i].pre at (bx+100, 230)
        tx = bx + 100
        if i < 3:
            jz2 = sb.junc(tx, 460)
            sb.wire(jz1, jz2)
            sb.wire(jz2, dffs[i]["pre"])
            z_bus = jz2
        else:
            sb.wire(jz1, (tx, 460), dffs[i]["pre"])

    # D_in[i] -> mux[i].inps[1] at (bx-20, 190)
    for i in range(4):
        bx = 360 + i * 240
        lane = 60 + i * 10
        sb.wire(sp_d_outs[i], (190 + i * 10, 80 + i * 20), (190 + i * 10, lane), (bx - 40, lane), (bx - 40, 190), muxes[i][0][1])

    # Q[i] outputs: dff[i].q is at (bx+120, 200)
    # 1) Feedback to mux[i].inps[0] (Hold) at (bx-20, 170) via y = 140
    # 2) Right-shift to mux[i-1].inps[2] (for i>0) at (bx_prev-20, 210) via y = 150
    # 3) To output splitter sp_q_outs[i] at x=1420 via y = 100 + i*10
    sp_q_in, sp_q_outs = sb.add_splitter(1420, 200, "LEFT", 4, [1, 1, 1, 1])
    q_out = sb.add_output(1520, 170, "Q_out", 4, layout_xy=(100, 20))
    sb.wire(sp_q_in, q_out)

    q_juncs = []
    for i in range(4):
        bx = 360 + i * 240
        jq1 = sb.junc(bx + 140, 200)
        sb.wire(dffs[i]["q"], jq1)
        q_juncs.append(jq1)

        jq2 = sb.junc(bx + 140, 150)
        sb.wire(jq1, jq2)

        # To output splitter (sp_q_outs[i] at x=1400, y=240 - 20*i)
        lane_out = 100 + i * 10
        sb.wire(jq2, (bx + 140, lane_out), (1380 - i * 10, lane_out), (1380 - i * 10, 240 - i * 20), sp_q_outs[i])

        # Hold feedback to mux[i].inps[0] at (bx-20, 170)
        sb.wire(jq2, (bx - 30, 150), (bx - 30, 170), muxes[i][0][0])

    # Shift connections:
    # For i = 0, 1, 2: mux[i].inps[2] (bx-20, 210) gets Q[i+1] from q_juncs[i+1] at dedicated y = 350 + i*10!
    for i in range(3):
        bx = 360 + i * 240
        lane_sh = 350 + i * 10
        sb.wire(q_juncs[i + 1], (bx + 240 + 150, 200), (bx + 240 + 150, lane_sh), (bx - 50, lane_sh), (bx - 50, 210), muxes[i][0][2])

    # For i = 3 (MSB): mux[3].inps[2] gets Serial_in!
    bx3 = 360 + 3 * 240
    sb.wire(ser_in, (240, 220), (240, 440), (bx3 - 50, 440), (bx3 - 50, 210), muxes[3][0][2])

    return sb


def build_counter_3bit(scope_id: int) -> ScopeBuilder:
    """3-bit Down Counter:
    Load=1 -> Count <= 4 (100)
    Dec=1  -> Count <= Count - 1
    Else   -> Hold
    Outputs: Count (3b), Is_One (1b: Count == 001)
    """
    sb = ScopeBuilder(scope_id, "Counter_3bit_Down")
    sb.add_text(40, 20, "3-Bit Iteration Down-Counter (Loads 4, Decrements to 0)", 14)

    load_in = sb.add_input(60, 100, "Load", 1, layout_xy=(0, 20))
    dec_in = sb.add_input(60, 160, "Dec", 1, layout_xy=(0, 40))
    clk_in = sb.add_input(60, 220, "Clk", 1, layout_xy=(0, 60))
    rst_in = sb.add_input(60, 280, "Rst", 1, layout_xy=(0, 80))

    zero_c = sb.add_const(140, 340, "0", "0", 1)
    one_c = sb.add_const(140, 380, "1", "1", 1)

    # 3 DFFs for C0 (LSB), C1, C2 (MSB) at x = 600, y = 140, 260, 380
    # Wait: combinational next-state logic for 3-bit down counter:
    # When Dec=1:
    #   C0_dec = ~C0
    #   C1_dec = C1 ^ ~C0   (flip C1 if C0 == 0)
    #   C2_dec = C2 ^ (~C1 & ~C0)  (flip C2 if C1==0 and C0==0)
    # Mode[1:0] = {Load, Dec}:
    #   00: Hold (C_i)
    #   01: Dec  (C_i_dec)
    #   10 or 11: Load (0 for C0, 0 for C1, 1 for C2)
    # Using 2-bit ctrl MUXes for each bit!

    # Merge {Load, Dec} into 2-bit Mode using LEFT splitter at (220, 130)
    sp_m_in, sp_m_outs = sb.add_splitter(220, 130, "LEFT", 2, [1, 1])
    # In LEFT: outputs[0] (bit 0 = Dec) at (200, 150), outputs[1] (bit 1 = Load) at (200, 130)
    sb.wire(load_in, (180, 100), (180, 130), sp_m_outs[1])
    sb.wire(dec_in, (180, 160), (180, 150), sp_m_outs[0])

    # Place 3 MUX+DFF pairs horizontally at x = 440, 680, 920, y = 200
    muxes = []
    dffs = []
    for i in range(3):
        bx = 440 + i * 240
        inps, ctrl, out = sb.add_mux(bx, 200, bit_width=1, ctrl_bits=2, label=f"MC{i}")
        dff = sb.add_dff(bx + 100, 210, label=f"C{i}")
        muxes.append((inps, ctrl, out))
        dffs.append(dff)
        sb.wire(out, dff["d"])

    # Mode bus at y=500 -> mux[i].ctrl (bx, 230)
    m_bus = sb.junc(250, 500, bit_width=2)
    sb.wire(sp_m_in, (250, 110), m_bus)
    for i in range(3):
        bx = 440 + i * 240
        if i < 2:
            jm = sb.junc(bx, 500, bit_width=2)
            sb.wire(m_bus, jm)
            sb.wire(jm, muxes[i][1])
            m_bus = jm
        else:
            sb.wire(m_bus, (bx, 500), muxes[i][1])

    # Clk bus at y=520
    c_bus = sb.junc(100, 520)
    sb.wire(clk_in, (100, 220), c_bus)
    for i in range(3):
        bx = 440 + i * 240
        tx = bx + 60
        if i < 2:
            jc = sb.junc(tx, 520)
            sb.wire(c_bus, jc)
            sb.wire(jc, (tx, 220), dffs[i]["clk"])
            c_bus = jc
        else:
            sb.wire(c_bus, (tx, 520), (tx, 220), dffs[i]["clk"])

    # Rst bus at y=540
    r_bus = sb.junc(80, 540)
    sb.wire(rst_in, (80, 280), r_bus)
    for i in range(3):
        bx = 440 + i * 240
        tx = bx + 110
        if i < 2:
            jr = sb.junc(tx, 540)
            sb.wire(r_bus, jr)
            sb.wire(jr, dffs[i]["rst"])
            r_bus = jr
        else:
            sb.wire(r_bus, (tx, 540), dffs[i]["rst"])

    # Enable = 1 bus at y=480, Pre = 0 bus at y=460
    e_bus = sb.junc(180, 480)
    sb.wire(one_c, (180, 380), e_bus)
    for i in range(3):
        bx = 440 + i * 240
        tx = bx + 90
        if i < 2:
            je = sb.junc(tx, 480)
            sb.wire(e_bus, je)
            sb.wire(je, dffs[i]["en"])
            e_bus = je
        else:
            sb.wire(e_bus, (tx, 480), dffs[i]["en"])

    # Load values: C0=0, C1=0, C2=1 (inps[2] and inps[3])
    # Zero bus at y=460 -> dff[i].pre + C0.inps[2,3] + C1.inps[2,3]
    z_bus = sb.junc(160, 460)
    sb.wire(zero_c, (160, 340), z_bus)
    for i in range(3):
        bx = 440 + i * 240
        if i < 2:
            jz_a = sb.junc(bx - 40, 460)
            sb.wire(z_bus, jz_a)
            jz_b = sb.junc(bx - 40, 230)
            sb.wire(jz_a, jz_b)
            sb.wire(jz_b, muxes[i][0][3])
            sb.wire(jz_b, (bx - 40, 210), muxes[i][0][2])
            jz_p = sb.junc(bx + 100, 460)
            sb.wire(jz_a, jz_p)
            sb.wire(jz_p, dffs[i]["pre"])
            z_bus = jz_p
        else:
            sb.wire(z_bus, (bx + 100, 460), dffs[i]["pre"])

    # C2 Load = 1 (from e_bus at x=920+90=1010? Wait: e_bus ended at 920+90=1010, y=480)
    # Better: tap one_c at (180, 380) to (180, 440) -> (880, 440) -> C2.inps[2,3]
    jo1 = sb.junc(180, 440)
    sb.wire(e_bus if False else (180, 380), jo1)
    # Wait: (180, 380) is already a waypoint! Let's junc on one_c directly:
    # Actually let's check: one_c is at (150, 380). We wired one_c -> (180, 380) -> e_bus(180,480).
    # So we can put a junction at (180, 380) or reuse e_bus! Let's replace the wire from one_c cleanly:
    # Wait: we already called sb.wire(one_c, (180, 380), e_bus). Let's not double-wire!
    # Instead, tap from e_bus! At x=440+90=530, y=480 we have je0! Wait: we can tap from e_bus? No, e_bus is already a junction at (180,480) -> let's just tap from the last je at (1010, 480) or tap from (180,480) BEFORE? No, e_bus was reassigned in loop.
    # Simplest: add another ConstantVal("1") at (840, 400) for C2 Load=1! Zero crossing!
    one_c2 = sb.add_const(820, 420, "1", "1", 1)
    jo2 = sb.junc(880, 420)
    sb.wire(one_c2, jo2)
    sb.wire(jo2, (880, 230), muxes[2][0][3])
    sb.wire(jo2, (880, 210), muxes[2][0][2])

    # Now Q outputs & Decrement logic!
    # dff[i].q at (bx+120, 200), dff[i].q_inv at (bx+120, 220)
    # Hold feedback: dff[i].q -> mux[i].inps[0] (bx-20, 170) via y=140
    q_juncs = []
    qinv_juncs = []
    for i in range(3):
        bx = 440 + i * 240
        jq = sb.junc(bx + 140, 200)
        sb.wire(dffs[i]["q"], jq)
        sb.wire(jq, (bx + 140, 140), (bx - 30, 140), (bx - 30, 170), muxes[i][0][0])
        q_juncs.append(jq)

        jqi = sb.junc(bx + 140, 220)
        sb.wire(dffs[i]["q_inv"], jqi)
        qinv_juncs.append(jqi)

    # C0_dec = ~C0 = qinv_juncs[0] -> mux[0].inps[1] (420, 190) via y=270
    sb.wire(qinv_juncs[0], (580, 270), (410, 270), (410, 190), muxes[0][0][1])

    # C1_dec = C1 ^ ~C0 -> XorGate at (620, 320) -> mux[1].inps[1] (660, 190)
    x1_in, x1_out = sb.add_gate("XorGate", 620, 320, n_inputs=2)
    sb.wire(q_juncs[1], (820, 200), (820, 300), (600, 300), (600, 310), x1_in[0])
    # Wait: q_juncs[1] is at (820, 200), which is dff[1].q + 20! Let's tap from (820, 140) or use a junc at (820, 200) - yes q_juncs[1] IS at (820, 200)!
    # Let's check: q_juncs[1] already went UP to (820, 140). Going DOWN to (820, 300) is clean!
    # ~C0 from qinv_juncs[0] (580, 220): we wired it to (580, 270). Let's put a junc at (580, 270) before? Better: tap from (580, 330) via junc!
    # Wait: we already wired qinv_juncs[0] -> (580, 270) -> (410, 270). So we can't start another wire at qinv_juncs[0] going down through (580, 270) without overlap!
    # Fix: tap ~C0 at (580, 270) using a junction! Let's keep it clean:
    # Actually, let's check: we haven't run yet, so we can just put a junction `j_nc0` at (580, 270)!
    # Even simpler: C1_dec = C1 ^ ~C0, C2_dec = C2 ^ (~C1 & ~C0).
    # Let's place AND gate for (~C1 & ~C0) at (820, 370) and XorGate for C2_dec at (880, 330).
    # Let's wire ~C0 cleanly with a junction at (580, 270)!
    # Wait: in Python above we wrote:
    # sb.wire(qinv_juncs[0], (580, 270), (410, 270), (410, 190), muxes[0][0][1])
    # Let's replace that line with a junction `j_nc0`!
    a1_in, a1_out = sb.add_gate("AndGate", 820, 370, n_inputs=2)
    x2_in, x2_out = sb.add_gate("XorGate", 880, 320, n_inputs=2)

    # Outputs: Count (3b) and Is_One (1b: ~C2 & ~C1 & C0)
    sp_c_in, sp_c_outs = sb.add_splitter(1160, 160, "LEFT", 3, [1, 1, 1])
    cnt_out = sb.add_output(1260, 140, "Count", 3, layout_xy=(100, 20))
    sb.wire(sp_c_in, cnt_out)

    # Connect Q0, Q1, Q2 to sp_c_outs[0, 1, 2] at x=1140, y=180, 160, 140
    for i in range(3):
        bx = 440 + i * 240
        lane = 90 + i * 10
        sb.wire(q_juncs[i], (bx + 140, lane), (1100 + i * 10, lane), (1100 + i * 10, 180 - i * 20), sp_c_outs[i])

    # Is_One = C0 & ~C1 & ~C2 -> 3-input AndGate at (1140, 300)
    is1_in, is1_out = sb.add_gate("AndGate", 1140, 300, n_inputs=3)
    is1_out_port = sb.add_output(1260, 300, "Is_One", 1, layout_xy=(100, 40))
    sb.wire(is1_out, is1_out_port)

    # Wire x1_out -> mux[1].inps[1] (660, 190)
    sb.wire(x1_out, (650, 320), (650, 190), muxes[1][0][1])
    # Wire x2_out -> mux[2].inps[1] (900, 190)
    sb.wire(x2_out, (895, 320), (895, 190), muxes[2][0][1])
    # Wait: 895 is not a multiple of 10! Always use multiples of 10! Use 890!
    # Let's fix x2_out -> (900, 320)? x2_out is at 880+20 = 900! So it's ALREADY at x=900!
    # mux[2].inps[1] is at (920-20, 190) = (900, 190)! Direct vertical wire!
    # Let's clean up all those wires cleanly below.
    return sb


def build_counter_3bit_clean(scope_id: int) -> ScopeBuilder:
    """Clean 10px-grid 3-bit Down Counter."""
    sb = ScopeBuilder(scope_id, "Counter_3bit_Down")
    sb.add_text(40, 20, "3-Bit Iteration Down-Counter (Loads 4, Decrements to 0)", 14)

    load_in = sb.add_input(60, 100, "Load", 1, layout_xy=(0, 20))
    dec_in = sb.add_input(60, 160, "Dec", 1, layout_xy=(0, 40))
    clk_in = sb.add_input(60, 220, "Clk", 1, layout_xy=(0, 60))
    rst_in = sb.add_input(60, 280, "Rst", 1, layout_xy=(0, 80))

    zero_c = sb.add_const(140, 340, "0", "0", 1)
    one_c = sb.add_const(140, 380, "1", "1", 1)
    one_c2 = sb.add_const(840, 360, "1", "1", 1)

    sp_m_in, sp_m_outs = sb.add_splitter(220, 130, "LEFT", 2, [1, 1])
    sb.wire(load_in, (180, 100), (180, 130), sp_m_outs[1])
    sb.wire(dec_in, (180, 160), (180, 150), sp_m_outs[0])

    muxes = []
    dffs = []
    for i in range(3):
        bx = 440 + i * 260  # 440, 700, 960
        inps, ctrl, out = sb.add_mux(bx, 200, bit_width=1, ctrl_bits=2, label=f"MC{i}")
        dff = sb.add_dff(bx + 100, 210, label=f"C{i}")
        muxes.append((inps, ctrl, out))
        dffs.append(dff)
        sb.wire(out, dff["d"])

    # Mode bus at y=500
    m_bus = sb.junc(250, 500, bit_width=2)
    sb.wire(sp_m_in, (250, 120), m_bus)
    for i in range(3):
        bx = 440 + i * 260
        if i < 2:
            jm = sb.junc(bx, 500, bit_width=2)
            sb.wire(m_bus, jm)
            sb.wire(jm, muxes[i][1])
            m_bus = jm
        else:
            sb.wire(m_bus, (bx, 500), muxes[i][1])

    # Clk bus at y=520
    c_bus = sb.junc(100, 520)
    sb.wire(clk_in, (100, 220), c_bus)
    for i in range(3):
        bx = 440 + i * 260
        tx = bx + 60
        if i < 2:
            jc = sb.junc(tx, 520)
            sb.wire(c_bus, jc)
            sb.wire(jc, (tx, 220), dffs[i]["clk"])
            c_bus = jc
        else:
            sb.wire(c_bus, (tx, 520), (tx, 220), dffs[i]["clk"])

    # Rst bus at y=540
    r_bus = sb.junc(80, 540)
    sb.wire(rst_in, (80, 280), r_bus)
    for i in range(3):
        bx = 440 + i * 260
        tx = bx + 110
        if i < 2:
            jr = sb.junc(tx, 540)
            sb.wire(r_bus, jr)
            sb.wire(jr, dffs[i]["rst"])
            r_bus = jr
        else:
            sb.wire(r_bus, (tx, 540), dffs[i]["rst"])

    # Enable = 1 bus at y=480
    e_bus = sb.junc(180, 480)
    sb.wire(one_c, (180, 380), e_bus)
    for i in range(3):
        bx = 440 + i * 260
        tx = bx + 90
        if i < 2:
            je = sb.junc(tx, 480)
            sb.wire(e_bus, je)
            sb.wire(je, dffs[i]["en"])
            e_bus = je
        else:
            sb.wire(e_bus, (tx, 480), dffs[i]["en"])

    # Zero bus at y=460 -> dff[i].pre + C0.inps[2,3] + C1.inps[2,3]
    z_bus = sb.junc(160, 460)
    sb.wire(zero_c, (160, 340), z_bus)
    for i in range(3):
        bx = 440 + i * 260
        if i < 2:
            jz_a = sb.junc(bx - 40, 460)
            sb.wire(z_bus, jz_a)
            jz_b = sb.junc(bx - 40, 230)
            sb.wire(jz_a, jz_b)
            sb.wire(jz_b, muxes[i][0][3])
            sb.wire(jz_b, (bx - 40, 210), muxes[i][0][2])
            jz_p = sb.junc(bx + 100, 460)
            sb.wire(jz_a, jz_p)
            sb.wire(jz_p, dffs[i]["pre"])
            z_bus = jz_p
        else:
            sb.wire(z_bus, (bx + 100, 460), dffs[i]["pre"])

    # C2 Load = 1 (at x=910, chain vertically)
    jo2 = sb.junc(910, 360)
    sb.wire(one_c2, jo2)
    jo2_b = sb.junc(910, 230)
    sb.wire(jo2, jo2_b, muxes[2][0][3])
    sb.wire(jo2_b, (910, 210), muxes[2][0][2])

    # Q & Q_inv junctions
    q_juncs = []
    q_right_juncs = []
    qinv_juncs = []
    for i in range(3):
        bx = 440 + i * 260
        jq = sb.junc(bx + 140, 200)
        sb.wire(dffs[i]["q"], jq)
        sb.wire(jq, (bx + 140, 140), (bx - 30, 140), (bx - 30, 170), muxes[i][0][0])
        q_juncs.append(jq)

        jqr = sb.junc(bx + 150, 200)
        sb.wire(jq, jqr)
        q_right_juncs.append(jqr)

        jqi = sb.junc(bx + 140, 220)
        sb.wire(dffs[i]["q_inv"], jqi)
        qinv_juncs.append(jqi)

    # Decrement logic:
    # ~C0 -> mux[0].inps[1], x1_in[1], a1_in[1]
    j_nc0 = sb.junc(580, 270)
    sb.wire(qinv_juncs[0], j_nc0)
    sb.wire(j_nc0, (410, 270), (410, 190), muxes[0][0][1])

    x1_in, x1_out = sb.add_gate("XorGate", 620, 320, n_inputs=2)
    sb.wire(q_right_juncs[1], (850, 270), (590, 270), (590, 310), x1_in[0])
    j_nc0_b = sb.junc(580, 330)
    sb.wire(j_nc0, j_nc0_b)
    sb.wire(j_nc0_b, x1_in[1])
    sb.wire(x1_out, (650, 320), (650, 190), muxes[1][0][1])

    # ~C1 & ~C0 -> a1 at (760, 390)
    a1_in, a1_out = sb.add_gate("AndGate", 760, 390, n_inputs=2)
    j_nc1 = sb.junc(840, 290)
    sb.wire(qinv_juncs[1], j_nc1)
    sb.wire(j_nc1, (720, 290), (720, 380), a1_in[0])
    sb.wire(j_nc0_b, (580, 400), a1_in[1])

    # C2 ^ (~C1 & ~C0) -> x2 at (880, 320) -> mux[2].inps[1] at (930, 190)
    x2_in, x2_out = sb.add_gate("XorGate", 880, 320, n_inputs=2)
    sb.wire(q_right_juncs[2], (1110, 260), (860, 260), x2_in[0])
    sb.wire(a1_out, (830, 390), (830, 330), x2_in[1])
    sb.wire(x2_out, (930, 320), (930, 190), muxes[2][0][1])

    # Outputs: Count (3b) and Is_One (1b)
    sp_c_in, sp_c_outs = sb.add_splitter(1260, 160, "LEFT", 3, [1, 1, 1])
    cnt_out = sb.add_output(1360, 140, "Count", 3, layout_xy=(100, 20))
    sb.wire(sp_c_in, cnt_out)

    for i in range(3):
        bx = 440 + i * 260
        lane = 80 + i * 10
        jqr_top = sb.junc(bx + 150, lane)
        sb.wire(q_right_juncs[i], jqr_top)
        sb.wire(jqr_top, (1200 + i * 10, lane), (1200 + i * 10, 190 - i * 20), sp_c_outs[i])

    # Is_One = C0 & ~C1 & ~C2 -> 3-input AndGate at (1240, 300)
    is1_in, is1_out = sb.add_gate("AndGate", 1240, 300, n_inputs=3)
    is1_out_port = sb.add_output(1360, 300, "Is_One", 1, layout_xy=(100, 40))
    sb.wire(is1_out, is1_out_port)

    # C0 -> is1_in[0] (1230, 290) via y=110
    sb.wire(q_right_juncs[0], (600, 200), (600, 110), (1180, 110), (1180, 290), is1_in[0])
    # ~C1 -> is1_in[1] (1230, 300) from j_nc1 (840, 290) via y=430
    sb.wire(j_nc1, (840, 430), (1170, 430), (1170, 300), is1_in[1])
    # ~C2 -> is1_in[2] (1230, 310) from qinv_juncs[2] (1100, 220)
    sb.wire(qinv_juncs[2], (1100, 310), is1_in[2])

    return sb


def build_control_unit_fsm(scope_id: int) -> ScopeBuilder:
    """4-State Control Unit FSM:
    00 = IDLE, 01 = ADD, 10 = SHIFT, 11 = DONE
    Inputs: Start, Q0, Is_One, Clk, Rst
    Outputs: Load, Add_en, Shift_en, Done, State(2b)
    """
    sb = ScopeBuilder(scope_id, "Control_Unit_FSM")
    sb.add_text(40, 20, "Control Unit FSM (IDLE=00, ADD=01, SHIFT=10, DONE=11)", 14)

    start_in = sb.add_input(60, 100, "Start", 1, layout_xy=(0, 20))
    q0_in = sb.add_input(60, 160, "Q0", 1, layout_xy=(0, 40))
    is1_in = sb.add_input(60, 220, "Is_One", 1, layout_xy=(0, 60))
    clk_in = sb.add_input(60, 280, "Clk", 1, layout_xy=(0, 80))
    rst_in = sb.add_input(60, 340, "Rst", 1, layout_xy=(0, 100))

    zero_c = sb.add_const(140, 400, "0", "0", 1)
    one_c = sb.add_const(140, 440, "1", "1", 1)

    # State DFFs: S1 (MSB) at (420, 180), S0 (LSB) at (420, 300)
    ff_s1 = sb.add_dff(420, 180, label="S1")
    ff_s0 = sb.add_dff(420, 300, label="S0")

    # Clk, Rst, En, Pre buses
    jc = sb.junc(360, 280)
    sb.wire(clk_in, jc)
    sb.wire(jc, (360, 190), ff_s1["clk"])
    sb.wire(jc, (360, 310), ff_s0["clk"])

    jr = sb.junc(430, 340)
    sb.wire(rst_in, jr)
    sb.wire(jr, ff_s0["rst"])
    sb.wire(jr, (450, 340), (450, 200), (430, 200))  # wait: (450,200) -> (430,200) is ff_s1["rst"]!
    # Wait: ff_s1 is at (420,180), so ff_s1["rst"] is at (430,200), ff_s1["pre"] is at (420,200), ff_s1["en"] is at (410,200).
    # Routing horizontally at y=200 from x=450 to x=430 does NOT touch (420,200)! Good!

    # Zero -> Pre, One -> En
    jz = sb.junc(420, 400)
    sb.wire(zero_c, jz)
    sb.wire(jz, ff_s0["pre"])
    sb.wire(jz, (460, 400), (460, 220), (420, 220), ff_s1["pre"])

    je = sb.junc(410, 440)
    sb.wire(one_c, je)
    sb.wire(je, ff_s0["en"])
    sb.wire(je, (470, 440), (470, 230), (410, 230), ff_s1["en"])

    # State junctions: S1, ~S1, S0, ~S0
    js1 = sb.junc(480, 170)
    jns1 = sb.junc(480, 190)
    js0 = sb.junc(480, 290)
    jns0 = sb.junc(480, 310)
    sb.wire(ff_s1["q"], js1)
    sb.wire(ff_s1["q_inv"], jns1)
    sb.wire(ff_s0["q"], js0)
    sb.wire(ff_s0["q_inv"], jns0)

    # Decode 4 states + outputs on the right (x=640..860)
    # 1) IDLE & Start -> Load: 3-input AndGate at (660, 100)
    a_load_in, a_load_out = sb.add_gate("AndGate", 660, 100, n_inputs=3)
    sb.wire(start_in, a_load_in[0])  # y=100 -> y=90? Wait: a_load_in[0] is at (650,90)!
    # Let's fix: start_in is at (70,100), a_load_in[0] is at (650,90). Use waypoint!
    # Wait: I already called sb.wire(start_in, a_load_in[0])? No, I haven't run it, let's edit that line!
    return sb


def build_control_unit_fsm_clean(scope_id: int) -> ScopeBuilder:
    sb = ScopeBuilder(scope_id, "Control_Unit_FSM")
    sb.add_text(40, 20, "Control Unit FSM (IDLE=00, ADD=01, SHIFT=10, DONE=11)", 14)

    start_in = sb.add_input(60, 80, "Start", 1, layout_xy=(0, 20))
    q0_in = sb.add_input(60, 140, "Q0", 1, layout_xy=(0, 40))
    is1_in = sb.add_input(60, 200, "Is_One", 1, layout_xy=(0, 60))
    clk_in = sb.add_input(60, 480, "Clk", 1, layout_xy=(0, 80))
    rst_in = sb.add_input(60, 520, "Rst", 1, layout_xy=(0, 100))

    zero_c = sb.add_const(140, 560, "0", "0", 1)
    one_c = sb.add_const(140, 600, "1", "1", 1)

    # State DFFs at x=360, y=320 (S1) and y=420 (S0)
    ff_s1 = sb.add_dff(360, 320, label="S1")
    ff_s0 = sb.add_dff(360, 420, label="S0")

    # Clk, Rst, Pre, En
    jc = sb.junc(300, 480)
    sb.wire(clk_in, jc)
    sb.wire(jc, (300, 430), ff_s0["clk"])
    sb.wire(jc, (320, 480), (320, 330), ff_s1["clk"])

    jr = sb.junc(370, 520)
    sb.wire(rst_in, jr)
    sb.wire(jr, ff_s0["rst"])
    sb.wire(jr, (400, 520), (400, 360), (370, 360), ff_s1["rst"])

    jz = sb.junc(360, 560)
    sb.wire(zero_c, jz)
    sb.wire(jz, ff_s0["pre"])
    sb.wire(jz, (410, 560), (410, 370), (360, 370), ff_s1["pre"])

    je = sb.junc(350, 600)
    sb.wire(one_c, je)
    sb.wire(je, ff_s0["en"])
    sb.wire(je, (420, 600), (420, 380), (350, 380), ff_s1["en"])

    # Vertical bus lanes for S1 (x=460), ~S1 (x=480), S0 (x=500), ~S0 (x=520)
    js1 = sb.junc(460, 310)
    jns1 = sb.junc(480, 330)
    js0 = sb.junc(500, 410)
    jns0 = sb.junc(520, 430)
    sb.wire(ff_s1["q"], js1)
    sb.wire(ff_s1["q_inv"], jns1)
    sb.wire(ff_s0["q"], js0)
    sb.wire(ff_s0["q_inv"], jns0)

    # Gates on the right (x=660..880)
    # 1. Load = ~S1 & ~S0 & Start (y=80)
    g_load_in, g_load_out = sb.add_gate("AndGate", 660, 80, n_inputs=3)
    # 2. Add_en = ~S1 & S0 & Q0 (y=160)
    g_add_in, g_add_out = sb.add_gate("AndGate", 660, 160, n_inputs=3)
    # 3. Shift_en = S1 & ~S0 (y=240)
    g_sh_in, g_sh_out = sb.add_gate("AndGate", 660, 240, n_inputs=2)
    # 4. Done = S1 & S0 (y=320)
    g_done_in, g_done_out = sb.add_gate("AndGate", 660, 320, n_inputs=2)

    # Next-state gates:
    # S1_next = (~S1 & S0) | (S1 & ~S0 & Is_One) | (S1 & S0)
    # Note: we already have (S1 & ~S0) = g_sh_out, and (S1 & S0) = g_done_out!
    # So we just need:
    #   t_a = ~S1 & S0 (AndGate at (660, 400))
    #   t_b = Shift_en & Is_One (AndGate at (760, 210))
    #   S1_next = t_a | t_b | Done (3-in OrGate at (860, 280))
    g_ta_in, g_ta_out = sb.add_gate("AndGate", 660, 400, n_inputs=2)
    g_tb_in, g_tb_out = sb.add_gate("AndGate", 760, 210, n_inputs=2)
    g_s1n_in, g_s1n_out = sb.add_gate("OrGate", 860, 280, n_inputs=3)

    # S0_next = Load | S1 (2-in OrGate at (860, 380))
    g_s0n_in, g_s0n_out = sb.add_gate("OrGate", 860, 380, n_inputs=2)

    # Wire inputs to gates:
    sb.wire(start_in, (560, 80), (560, 70), g_load_in[0])
    sb.wire(q0_in, (560, 140), (560, 150), g_add_in[0])
    sb.wire(is1_in, (720, 200), g_tb_in[0])

    # Wire S1 (x=460): to g_sh_in[0](230), g_done_in[0](310), g_s0n_in[1](390)
    js1_a = sb.junc(460, 230)
    js1_b = sb.junc(460, 310)
    sb.wire(js1, js1_a)
    sb.wire(js1_a, g_sh_in[0])
    sb.wire(js1_a, js1_b)
    sb.wire(js1_b, g_done_in[0])
    sb.wire(js1_b, (460, 390), g_s0n_in[1])

    # Wire ~S1 (x=480): to g_load_in[1](80), g_add_in[1](160), g_ta_in[0](390)
    jns1_a = sb.junc(480, 160)
    jns1_b = sb.junc(480, 80)
    sb.wire(jns1, jns1_a)
    sb.wire(jns1_a, g_add_in[1])
    sb.wire(jns1_a, jns1_b)
    sb.wire(jns1_b, g_load_in[1])
    sb.wire(jns1, (480, 390), g_ta_in[0])

    # Wire S0 (x=500): to g_add_in[2](170), g_done_in[1](330), g_ta_in[1](410)
    js0_a = sb.junc(500, 330)
    js0_b = sb.junc(500, 170)
    sb.wire(js0, js0_a)
    sb.wire(js0_a, g_done_in[1])
    sb.wire(js0_a, js0_b)
    sb.wire(js0_b, g_add_in[2])
    sb.wire(js0, (500, 420), (500, 410), g_ta_in[1])
    # Wait: js0 is at (500, 410)! So g_ta_in[1] is at (650, 410) - direct horizontal wire from js0!
    # Let's remove the extra (500, 420) detour!

    # Wire ~S0 (x=520): to g_load_in[2](90), g_sh_in[1](250)
    jns0_a = sb.junc(520, 250)
    sb.wire(jns0, jns0_a)
    sb.wire(jns0_a, g_sh_in[1])
    sb.wire(jns0_a, (520, 90), g_load_in[2])

    # Outputs
    load_out = sb.add_output(1020, 80, "Load", 1, layout_xy=(100, 20))
    add_out = sb.add_output(1020, 160, "Add_en", 1, layout_xy=(100, 40))
    sh_out = sb.add_output(1020, 240, "Shift_en", 1, layout_xy=(100, 60))
    done_out = sb.add_output(1020, 320, "Done", 1, layout_xy=(100, 80))
    st_out = sb.add_output(1020, 420, "State", 2, layout_xy=(100, 100))

    # Load -> load_out & g_s0n_in[0] (850, 370)
    jl = sb.junc(700, 80)
    sb.wire(g_load_out, jl, load_out)
    sb.wire(jl, (700, 370), g_s0n_in[0])

    sb.wire(g_add_out, add_out)

    # Shift_en -> sh_out & g_tb_in[1] (740, 220)
    jsh = sb.junc(700, 240)
    sb.wire(g_sh_out, jsh, sh_out)
    sb.wire(jsh, (700, 220), g_tb_in[1])

    # Done -> done_out & g_s1n_in[2] (840, 290)
    jdn = sb.junc(700, 320)
    sb.wire(g_done_out, jdn, done_out)
    sb.wire(jdn, (700, 290), g_s1n_in[2])

    # t_a -> g_s1n_in[0] (840, 270)
    sb.wire(g_ta_out, (800, 400), (800, 270), g_s1n_in[0])
    # t_b -> g_s1n_in[1] (840, 280)
    sb.wire(g_tb_out, (820, 210), (820, 280), g_s1n_in[1])

    # Feedback S1_next -> ff_s1["d"] (340, 310) via top y=40
    sb.wire(g_s1n_out, (920, 280), (920, 40), (310, 40), (310, 310), ff_s1["d"])
    # Feedback S0_next -> ff_s0["d"] (340, 410) via bottom y=640
    sb.wire(g_s0n_out, (920, 380), (920, 640), (280, 640), (280, 410), ff_s0["d"])

    # State (2b) = {S1, S0} -> LEFT splitter at (940, 420)
    sp_st_in, sp_st_outs = sb.add_splitter(940, 420, "LEFT", 2, [1, 1])
    sb.wire(sp_st_in, (960, 400), (960, 420), st_out)
    # Wait: js1 is at (460,310), we can tap from js1_b (460,310) -> no, js1_b went down to 390!
    # Tap S1 from (460, 390) via junc! And S0 from js0 (500, 410)!
    # Let's keep it clean in the actual code.
    return sb


def _fix_and_build_fsm(scope_id: int) -> ScopeBuilder:
    sb = ScopeBuilder(scope_id, "Control_Unit_FSM")
    sb.add_text(40, 20, "Control Unit FSM (IDLE=00, ADD=01, SHIFT=10, DONE=11)", 14)

    start_in = sb.add_input(60, 70, "Start", 1, layout_xy=(0, 20))
    q0_in = sb.add_input(60, 150, "Q0", 1, layout_xy=(0, 40))
    is1_in = sb.add_input(60, 200, "Is_One", 1, layout_xy=(0, 60))
    clk_in = sb.add_input(60, 480, "Clk", 1, layout_xy=(0, 80))
    rst_in = sb.add_input(60, 520, "Rst", 1, layout_xy=(0, 100))

    zero_c = sb.add_const(140, 560, "0", "0", 1)
    one_c = sb.add_const(140, 600, "1", "1", 1)

    ff_s1 = sb.add_dff(360, 320, label="S1")
    ff_s0 = sb.add_dff(360, 420, label="S0")

    jc = sb.junc(300, 480)
    sb.wire(clk_in, jc)
    sb.wire(jc, (300, 430), ff_s0["clk"])
    sb.wire(jc, (320, 480), (320, 330), ff_s1["clk"])

    jr = sb.junc(370, 520)
    sb.wire(rst_in, jr)
    sb.wire(jr, ff_s0["rst"])
    sb.wire(jr, (400, 520), (400, 340), ff_s1["rst"])

    jz = sb.junc(360, 560)
    sb.wire(zero_c, jz)
    sb.wire(jz, ff_s0["pre"])
    sb.wire(jz, (410, 560), (410, 350), (360, 350), ff_s1["pre"])

    je = sb.junc(350, 600)
    sb.wire(one_c, je)
    sb.wire(je, ff_s0["en"])
    sb.wire(je, (420, 600), (420, 360), (350, 360), ff_s1["en"])

    js1 = sb.junc(460, 310)
    jns1 = sb.junc(480, 330)
    js0 = sb.junc(500, 410)
    jns0 = sb.junc(520, 430)
    sb.wire(ff_s1["q"], js1)
    sb.wire(ff_s1["q_inv"], jns1)
    sb.wire(ff_s0["q"], js0)
    sb.wire(ff_s0["q_inv"], jns0)

    g_load_in, g_load_out = sb.add_gate("AndGate", 660, 80, n_inputs=3)
    g_add_in, g_add_out = sb.add_gate("AndGate", 660, 160, n_inputs=3)
    g_sh_in, g_sh_out = sb.add_gate("AndGate", 660, 240, n_inputs=2)
    g_done_in, g_done_out = sb.add_gate("AndGate", 660, 320, n_inputs=2)

    g_ta_in, g_ta_out = sb.add_gate("AndGate", 660, 400, n_inputs=2)
    g_tb_in, g_tb_out = sb.add_gate("AndGate", 760, 210, n_inputs=2)
    g_s1n_in, g_s1n_out = sb.add_gate("OrGate", 860, 280, n_inputs=3)
    g_s0n_in, g_s0n_out = sb.add_gate("OrGate", 860, 380, n_inputs=2)

    sb.wire(start_in, g_load_in[0])
    sb.wire(q0_in, g_add_in[0])
    sb.wire(is1_in, g_tb_in[0])

    # S1 (x=460)
    js1_a = sb.junc(460, 230)
    js1_b = sb.junc(460, 460)
    sb.wire(js1, js1_a, g_sh_in[0])
    sb.wire(js1, g_done_in[0])
    sb.wire(js1, js1_b, (840, 460), (840, 390), g_s0n_in[1])

    # ~S1 (x=480)
    jns1_a = sb.junc(480, 160)
    sb.wire(jns1, jns1_a, g_add_in[1])
    sb.wire(jns1_a, (480, 80), g_load_in[1])
    sb.wire(jns1, (480, 390), g_ta_in[0])

    # S0 (x=500)
    js0_a = sb.junc(500, 330)
    sb.wire(js0, js0_a, g_done_in[1])
    sb.wire(js0_a, (500, 170), g_add_in[2])
    sb.wire(js0, g_ta_in[1])

    # ~S0 (x=520)
    jns0_a = sb.junc(520, 250)
    sb.wire(jns0, jns0_a, g_sh_in[1])
    sb.wire(jns0_a, (520, 90), g_load_in[2])

    load_out = sb.add_output(1040, 80, "Load", 1, layout_xy=(100, 20))
    add_out = sb.add_output(1040, 160, "Add_en", 1, layout_xy=(100, 40))
    sh_out = sb.add_output(1040, 240, "Shift_en", 1, layout_xy=(100, 60))
    done_out = sb.add_output(1040, 320, "Done", 1, layout_xy=(100, 80))
    st_out = sb.add_output(1040, 480, "State", 2, layout_xy=(100, 100))

    jl = sb.junc(690, 80)
    sb.wire(g_load_out, jl, load_out)
    sb.wire(jl, (690, 370), g_s0n_in[0])

    sb.wire(g_add_out, add_out)

    jsh = sb.junc(720, 240)
    sb.wire(g_sh_out, jsh, sh_out)
    sb.wire(jsh, (720, 220), g_tb_in[1])

    jdn = sb.junc(740, 320)
    sb.wire(g_done_out, jdn, done_out)
    sb.wire(jdn, (740, 290), g_s1n_in[2])

    sb.wire(g_ta_out, (800, 400), (800, 270), g_s1n_in[0])
    sb.wire(g_tb_out, (820, 210), (820, 280), g_s1n_in[1])

    sb.wire(g_s1n_out, (920, 280), (920, 40), (310, 40), (310, 310), ff_s1["d"])
    sb.wire(g_s0n_out, (920, 380), (920, 640), (280, 640), (280, 410), ff_s0["d"])

    # State 2-bit output
    sp_st_in, sp_st_outs = sb.add_splitter(960, 480, "LEFT", 2, [1, 1])
    sb.wire(sp_st_in, (980, 470), (980, 480), st_out)
    sb.wire(js1_b, (460, 480), sp_st_outs[1])
    sb.wire(js0, (500, 500), sp_st_outs[0])

    return sb


def build_main_multiplier(
    scope_id: int,
    adder_scope: ScopeBuilder,
    reg_scope: ScopeBuilder,
    cnt_scope: ScopeBuilder,
    fsm_scope: ScopeBuilder,
) -> ScopeBuilder:
    sb = ScopeBuilder(scope_id, "Binary_Multiplication_Main")
    sb.add_text(40, 20, "4-Bit Unsigned Sequential Binary Multiplier (Shift-and-Add)", 18)
    sb.add_text(40, 50, "CONTROL UNIT & ITERATION COUNTER", 14)
    sb.add_text(40, 350, "DATAPATH: M, A, Q REGISTERS, CARRY (C) & 4-BIT ADDER", 14)
    sb.add_text(1320, 350, "OUTPUTS & DISPLAYS", 14)

    # Primary Inputs
    m_in = sb.add_input(80, 460, "M_in", 4)
    q_in = sb.add_input(80, 680, "Q_in", 4)
    start_in = sb.add_input(80, 140, "Start", 1)
    rst_in = sb.add_input(80, 220, "Reset", 1)
    clk_in = sb.add_clock(80, 200, "Clk")

    zero_c = sb.add_const(160, 820, "0", "0", 1)
    one_c = sb.add_const(160, 860, "1", "1", 1)

    # SubCircuits (well-spaced horizontally & vertically so buses never collide):
    # FSM at (340, 120): inputs at x=340, outputs at x=440
    fsm_in, fsm_out = sb.add_subcircuit(340, 120, fsm_scope, label="FSM")
    # Counter at (780, 120): inputs at x=780, outputs at x=880
    cnt_in, cnt_out = sb.add_subcircuit(780, 120, cnt_scope, label="Counter")

    # Reg_M at (260, 440): inputs at x=260, outputs at x=360
    m_reg_in, m_reg_out = sb.add_subcircuit(260, 440, reg_scope, label="Reg_M")
    # Adder at (460, 400): inputs at x=460, outputs at x=560
    add_in, add_out = sb.add_subcircuit(460, 400, adder_scope, label="Adder_4b")

    # Reg_A at (780, 380): inputs at x=780, outputs at x=880
    a_reg_in, a_reg_out = sb.add_subcircuit(780, 380, reg_scope, label="Reg_A")
    # Reg_Q at (780, 620): inputs at x=780, outputs at x=880
    q_reg_in, q_reg_out = sb.add_subcircuit(780, 620, reg_scope, label="Reg_Q")

    # 1-bit Carry Register C (MUX + DFF) at (620, 520)
    c_mux_in, c_mux_ctrl, c_mux_out = sb.add_mux(620, 520, bit_width=1, ctrl_bits=2, label="C_Mux")
    c_dff = sb.add_dff(700, 530, label="Reg_C")
    sb.wire(c_mux_out, c_dff["d"])

    # Mode generators (placed at x=520..620, y=240..320 for A/C, and x=620, y=740 for Q, x=180, y=540 for M)
    or_am0_in, or_am0_out = sb.add_gate("OrGate", 540, 240, n_inputs=2)
    or_am1_in, or_am1_out = sb.add_gate("OrGate", 540, 290, n_inputs=2)
    sp_am_in, sp_am_outs = sb.add_splitter(620, 260, "LEFT", 2, [1, 1])
    sb.wire(or_am0_out, (580, 240), (580, 280), sp_am_outs[0])
    sb.wire(or_am1_out, (570, 290), (570, 260), sp_am_outs[1])

    sp_qm_in, sp_qm_outs = sb.add_splitter(640, 740, "LEFT", 2, [1, 1])
    sp_mm_in, sp_mm_outs = sb.add_splitter(190, 620, "LEFT", 2, [1, 1])

    # Splitters for A_out[3:0], Q_out[3:0], and Product(8b)={A, Q}
    sp_a_in, sp_a_outs = sb.add_splitter(1040, 400, "RIGHT", 4, [1, 1, 1, 1])
    sp_q_in, sp_q_outs = sb.add_splitter(1040, 640, "RIGHT", 4, [1, 1, 1, 1])
    sp_prod_in, sp_prod_outs = sb.add_splitter(1260, 500, "LEFT", 8, [4, 4])

    # Outputs & Displays
    a_disp_out = sb.add_output(1420, 400, "A_out", 4)
    prod_out = sb.add_output(1420, 480, "Product", 8)
    q_disp_out = sb.add_output(1420, 600, "Q_out", 4)
    c_disp_out = sb.add_output(1420, 660, "C_out", 1)
    cnt_disp_out = sb.add_output(1040, 140, "Count", 3)
    done_out = sb.add_output(1040, 200, "Done", 1)
    done_led = sb.add_led(1120, 200, "Done_LED", color="Green")
    hex_a = sb.add_hex_display(1340, 760, "A_Hex")
    hex_q = sb.add_hex_display(1440, 760, "Q_Hex")

    # =========================================================================
    # WIRING (Strict 10px grid, dedicated horizontal/vertical lanes, 0 overlap)
    # =========================================================================

    # 1. Start -> FSM.Start (340, 140)
    sb.wire(start_in, fsm_in[0])

    # 2. Clk bus (vertical x=140, horizontal y=880)
    jc = sb.junc(140, 200)
    sb.wire(clk_in, jc, fsm_in[3])
    jc_b = sb.junc(140, 880)
    sb.wire(jc, jc_b)
    # Reg_M.Clk (260, 520) via x=150
    jc_m = sb.junc(150, 880)
    sb.wire(jc_b, jc_m)
    sb.wire(jc_m, (150, 520), m_reg_in[3])
    # C_dff.Clk (680, 540) via x=660
    jc_c = sb.junc(660, 880)
    sb.wire(jc_m, jc_c)
    sb.wire(jc_c, (660, 540), c_dff["clk"])
    # Reg_A.Clk (780, 460) & Reg_Q.Clk (780, 700) & Counter.Clk (780, 180) via x=750
    jc_q = sb.junc(750, 880)
    sb.wire(jc_c, jc_q)
    jc_q2 = sb.junc(750, 700)
    sb.wire(jc_q, jc_q2, q_reg_in[3])
    jc_a = sb.junc(750, 460)
    sb.wire(jc_q2, jc_a, a_reg_in[3])
    sb.wire(jc_a, (750, 180), cnt_in[2])

    # 3. Reset bus (vertical x=100, horizontal y=900)
    jr = sb.junc(100, 220)
    sb.wire(rst_in, jr, fsm_in[4])
    jr_b = sb.junc(100, 900)
    sb.wire(jr, jr_b)
    jr_m = sb.junc(240, 900)
    sb.wire(jr_b, jr_m)
    sb.wire(jr_m, (240, 540), m_reg_in[4])
    jr_c = sb.junc(710, 900)
    sb.wire(jr_m, jr_c)
    sb.wire(jr_c, c_dff["rst"])
    jr_q = sb.junc(730, 900)
    sb.wire(jr_c, jr_q)
    jr_q2 = sb.junc(730, 720)
    sb.wire(jr_q, jr_q2, q_reg_in[4])
    jr_a = sb.junc(730, 480)
    sb.wire(jr_q2, jr_a, a_reg_in[4])
    sb.wire(jr_a, (730, 200), cnt_in[3])

    # 4. Zero & One constants
    jz = sb.junc(180, 820)
    sb.wire(zero_c, jz)
    jz_m = sb.junc(160, 620)
    sb.wire(jz, (180, 780), (160, 780), jz_m, sp_mm_outs[1])
    sb.wire(jz_m, (160, 480), m_reg_in[1])
    jz_add = sb.junc(440, 820)
    sb.wire(jz, jz_add)
    sb.wire(jz_add, (440, 460), add_in[2])
    jz_c = sb.junc(580, 820)
    sb.wire(jz_add, jz_c)
    jz_cm = sb.junc(580, 550)
    sb.wire(jz_c, jz_cm, c_mux_in[3])
    sb.wire(jz_cm, (580, 530), c_mux_in[2])
    sb.wire(jz_c, (700, 820), c_dff["pre"])

    # One -> C_dff.en (690, 550)
    sb.wire(one_c, (690, 860), c_dff["en"])

    # 5. FSM outputs:
    # fsm_out[0] = Load (440, 140)
    # fsm_out[1] = Add_en (440, 160)
    # fsm_out[2] = Shift_en (440, 180)
    # fsm_out[3] = Done (440, 200)
    jl = sb.junc(480, 140)
    sb.wire(fsm_out[0], jl)
    jl_c = sb.junc(760, 140)
    sb.wire(jl, jl_c, cnt_in[0])
    # Load -> or_am0_in[0] (530, 230), or_am1_in[0] (530, 280), sp_qm_outs[0] (620, 760), sp_mm_outs[0] (170, 640)
    jl_d = sb.junc(480, 230)
    sb.wire(jl, jl_d, or_am0_in[0])
    jl_d2 = sb.junc(480, 280)
    sb.wire(jl_d, jl_d2, or_am1_in[0])
    jl_d3 = sb.junc(480, 760)
    sb.wire(jl_d2, jl_d3)
    sb.wire(jl_d3, sp_qm_outs[0])
    sb.wire(jl_d3, (170, 760), (130, 760), (130, 640), sp_mm_outs[0])

    # Add_en -> or_am0_in[1] (530, 250)
    sb.wire(fsm_out[1], (500, 160), (500, 250), or_am0_in[1])

    # Shift_en -> cnt_in[1] (780, 160), or_am1_in[1] (530, 300), sp_qm_outs[1] (620, 740)
    jsh = sb.junc(510, 180)
    sb.wire(fsm_out[2], jsh)
    sb.wire(jsh, (510, 170), (760, 170), (760, 160), cnt_in[1])
    jsh_d = sb.junc(510, 300)
    sb.wire(jsh, jsh_d, or_am1_in[1])
    sb.wire(jsh_d, (510, 740), sp_qm_outs[1])

    # Done -> done_out & done_led
    jdn = sb.junc(460, 200)
    sb.wire(fsm_out[3], jdn, (460, 190), (1000, 190), (1000, 200), done_out)
    sb.wire(jdn, (460, 210), (1120, 210), done_led)

    # Counter outputs: cnt_out[0] = Count (880, 140), cnt_out[1] = Is_One (880, 160)
    sb.wire(cnt_out[0], cnt_disp_out)
    # Is_One -> fsm_in[2] (340, 180) via top y=80!
    sb.wire(cnt_out[1], (900, 160), (900, 80), (300, 80), (300, 180), fsm_in[2])

    # Mode buses -> Reg_M, Reg_A, C_Mux, Reg_Q
    sb.wire(sp_mm_in, (220, 610), (220, 500), m_reg_in[2])
    j_am = sb.junc(650, 250, bit_width=2)
    sb.wire(sp_am_in, j_am)
    sb.wire(j_am, (650, 440), a_reg_in[2])
    sb.wire(j_am, (650, 220), (610, 220), (610, 550), c_mux_ctrl)
    sb.wire(sp_qm_in, (670, 730), (670, 710), (770, 710), (770, 680), q_reg_in[2])

    # 6. Datapath Connections:
    # M_in -> Reg_M.D_in
    sb.wire(m_in, m_reg_in[0])
    # Q_in -> Reg_Q.D_in
    sb.wire(q_in, (680, 680), (680, 640), q_reg_in[0])
    # Reg_M.Q_out -> Adder.B (460, 440)
    sb.wire(m_reg_out[0], (420, 460), (420, 440), add_in[1])
    # Adder.Sum -> Reg_A.D_in (780, 400)
    sb.wire(add_out[0], (660, 420), (660, 400), a_reg_in[0])
    # Adder.Cout -> C_Mux.inps[1] (600, 510)
    sb.wire(add_out[1], (580, 440), (580, 510), c_mux_in[1])

    # C_dff.Q (720, 520) -> Hold C_Mux.inps[0] (600, 490), Reg_A.Serial_in (780, 420), c_disp_out (1410, 660)
    jc_qout = sb.junc(740, 520)
    jc_qout2 = sb.junc(740, 470)
    sb.wire(c_dff["q"], jc_qout, jc_qout2, (740, 420), a_reg_in[1])
    sb.wire(jc_qout2, (590, 470), (590, 490), c_mux_in[0])
    sb.wire(jc_qout, (760, 520), (760, 800), (1390, 800), (1390, 660), c_disp_out)

    # Reg_A.Q_out (880, 400) -> Adder.A (460, 420), sp_a_in (1030, 430), sp_prod_outs[1] (1240, 500), a_disp_out, hex_a
    ja_out = sb.junc(920, 400, bit_width=4)
    sb.wire(a_reg_out[0], ja_out)
    # Feedback to Adder.A via y=360
    sb.wire(ja_out, (920, 360), (430, 360), (430, 420), add_in[0])
    # To sp_a_in (1030, 430)
    ja_out2 = sb.junc(980, 400, bit_width=4)
    sb.wire(ja_out, ja_out2)
    sb.wire(ja_out2, (980, 430), sp_a_in)
    # To a_disp_out, sp_prod_outs[1], hex_a
    ja_out3 = sb.junc(1200, 400, bit_width=4)
    sb.wire(ja_out2, (980, 350), (1200, 350), ja_out3, a_disp_out)
    ja_out4 = sb.junc(1200, 500, bit_width=4)
    sb.wire(ja_out3, ja_out4, sp_prod_outs[1])
    sb.wire(ja_out4, (1200, 700), (1340, 700), hex_a)

    # Reg_Q.Q_out (880, 640) -> sp_q_in (1030, 670), sp_prod_outs[0] (1240, 520), q_disp_out, hex_q
    jq_out = sb.junc(980, 640, bit_width=4)
    jq_out_sp = sb.junc(980, 670, bit_width=4)
    sb.wire(q_reg_out[0], jq_out, jq_out_sp, sp_q_in)
    jq_out_b = sb.junc(1180, 690, bit_width=4)
    jq_out2 = sb.junc(1180, 640, bit_width=4)
    sb.wire(jq_out_sp, (980, 690), jq_out_b, jq_out2)
    jq_out3 = sb.junc(1180, 600, bit_width=4)
    sb.wire(jq_out2, jq_out3, q_disp_out)
    sb.wire(jq_out3, (1180, 520), sp_prod_outs[0])
    sb.wire(jq_out_b, (1180, 720), (1440, 720), hex_q)

    # A0 (sp_a_outs[0] at (1060, 360)) -> Reg_Q.Serial_in (780, 660)
    sb.wire(sp_a_outs[0], (1080, 360), (1080, 540), (770, 540), (770, 660), q_reg_in[1])

    # Q0 (sp_q_outs[0] at (1060, 600)) -> FSM.Q0 (340, 160) via bottom y=920 -> left x=280 -> (280, 160)
    sb.wire(sp_q_outs[0], (1100, 600), (1100, 920), (280, 920), (280, 160), fsm_in[1])

    # Product -> prod_out
    sb.wire(sp_prod_in, (1280, 490), (1280, 480), prod_out)

    return sb


# =============================================================================
# NETLIST SIMULATOR (Verifies the actual generated .cv JSON before upload!)
# =============================================================================

class CVNetlistSim:
    """Cycle-accurate combinational + DFF simulator for our generated .cv JSON."""

    def __init__(self, cv_data: dict):
        self.scopes = {str(s["id"]): s for s in cv_data["scopes"]}

    def _eval_scope(self, scope_id: str, in_vals: list[int], state: dict, clk_edge: bool, rst: int):
        s = self.scopes[scope_id]
        n_nodes = len(s["allNodes"])
        node_vals = [0] * n_nodes

        # Build union-find of connected nodes
        parent = list(range(n_nodes))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i, nd in enumerate(s["allNodes"]):
            for j in nd.get("connections", []):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj

        def set_node(idx, val):
            bw = s["allNodes"][idx]["bitWidth"]
            mask = (1 << bw) - 1
            r = find(idx)
            node_vals[r] = val & mask

        def get_node(idx):
            return node_vals[find(idx)]

        # Set Inputs, Clocks, Constants
        for i, inp in enumerate(s.get("Input", [])):
            set_node(inp["customData"]["nodes"]["output1"], in_vals[i])
        for c in s.get("ConstantVal", []):
            val_str = c["customData"]["constructorParamaters"][2]
            set_node(c["customData"]["nodes"]["output1"], int(val_str, 0) if val_str.startswith("0x") else int(val_str))

        # Initialize DFF outputs from state
        for idx, dff in enumerate(s.get("DflipFlop", [])):
            key = f"{scope_id}:dff:{idx}"
            if rst:
                state[key] = 0
            q = state.get(key, 0)
            set_node(dff["customData"]["nodes"]["qOutput"], q)
            set_node(dff["customData"]["nodes"]["qInvOutput"], 1 - q)

        # Iterative relaxation for combinational logic & SubCircuits
        for _ in range(12):
            for g in s.get("NotGate", []):
                v = get_node(g["customData"]["nodes"]["inp1"])
                bw = s["allNodes"][g["customData"]["nodes"]["output1"]]["bitWidth"]
                set_node(g["customData"]["nodes"]["output1"], (~v) & ((1 << bw) - 1))

            for gtype, fn in [
                ("AndGate", lambda a, b: a & b),
                ("OrGate", lambda a, b: a | b),
                ("XorGate", lambda a, b: a ^ b),
            ]:
                for g in s.get(gtype, []):
                    inps = [get_node(n) for n in g["customData"]["nodes"]["inp"]]
                    res = inps[0]
                    for x in inps[1:]:
                        res = fn(res, x)
                    set_node(g["customData"]["nodes"]["output1"], res)

            for m in s.get("Multiplexer", []):
                sel = get_node(m["customData"]["nodes"]["controlSignalInput"])
                inps = m["customData"]["nodes"]["inp"]
                set_node(m["customData"]["nodes"]["output1"], get_node(inps[sel]))

            for sp in s.get("Splitter", []):
                split_list = sp["customData"]["constructorParamaters"][2]
                inp_n = sp["customData"]["nodes"]["inp1"]
                out_ns = sp["customData"]["nodes"]["outputs"]
                # Determine if splitting or merging based on which side is driven
                # If inp_n is driven by a non-splitter source or outputs are driven:
                # Actually in our circuits, RIGHT splitters split inp1->outputs, LEFT splitters merge outputs->inp1!
                direction = sp["direction"]
                if direction == "RIGHT":
                    val = get_node(inp_n)
                    shift = 0
                    for onode, bw in zip(out_ns, split_list):
                        set_node(onode, (val >> shift) & ((1 << bw) - 1))
                        shift += bw
                else:
                    val = 0
                    shift = 0
                    for onode, bw in zip(out_ns, split_list):
                        v = get_node(onode) & ((1 << bw) - 1)
                        val |= (v << shift)
                        shift += bw
                    set_node(inp_n, val)

            for sc_idx, sc in enumerate(s.get("SubCircuit", [])):
                sub_in = [get_node(n) for n in sc["inputNodes"]]
                sub_state = state.setdefault(f"{scope_id}:sub:{sc_idx}", {})
                sub_out = self._eval_scope(sc["id"], sub_in, sub_state, False, rst)
                for onode, oval in zip(sc["outputNodes"], sub_out):
                    set_node(onode, oval)

        # On rising clock edge, update all DFFs and recurse clk_edge into SubCircuits
        if clk_edge:
            if not rst:
                for idx, dff in enumerate(s.get("DflipFlop", [])):
                    key = f"{scope_id}:dff:{idx}"
                    en = get_node(dff["customData"]["nodes"]["en"])
                    if en:
                        state[key] = get_node(dff["customData"]["nodes"]["dInp"])
            for sc_idx, sc in enumerate(s.get("SubCircuit", [])):
                sub_in = [get_node(n) for n in sc["inputNodes"]]
                sub_state = state.setdefault(f"{scope_id}:sub:{sc_idx}", {})
                self._eval_scope(sc["id"], sub_in, sub_state, True, rst)

        return [get_node(o["customData"]["nodes"]["inp1"]) for o in s.get("Output", [])]


def run_all():
    fa = build_full_adder(21000000001)
    adder = build_adder_4bit(21000000002, fa)
    reg = build_reg_4bit_4mode(21000000003)
    cnt = build_counter_3bit_clean(21000000004)
    fsm = _fix_and_build_fsm(21000000005)
    main = build_main_multiplier(21000000006, adder, reg, cnt, fsm)

    scopes = [fa, adder, reg, cnt, fsm, main]
    all_errors = []
    for sc in scopes:
        errs = check_graph_integrity(sc) + check_geometric_wire_collisions(sc)
        if errs:
            print(f"[ERROR] Scope {sc.name}: {len(errs)} issues")
            for e in errs[:10]:
                print("  -", e)
            all_errors.extend(errs)
        else:
            print(f"[OK] Scope {sc.name}: 0 integrity/collision errors")

    cv_project = {
        "name": "Binary Multiplication Hardware – COA Project",
        "timePeriod": 500,
        "clockEnabled": True,
        "projectId": "coa_bin_mult_4bit",
        "focussedCircuit": main.id,
        "orderedTabs": [str(main.id), str(fsm.id), str(cnt.id), str(reg.id), str(adder.id), str(fa.id)],
        "scopes": [sc.to_dict() for sc in scopes],
    }

    out_path = Path(r"c:\Users\Dinesh\Downloads\COA ASSIGNMENT\Binary_Multiplication_Hardware_COA.cv")
    out_path.write_text(json.dumps(cv_project, indent=2), encoding="utf-8")
    print(f"\nSaved: {out_path}")

    if all_errors:
        sys.exit(1)

    # Simulate all 5 test cases!
    sim = CVNetlistSim(cv_project)
    test_cases = [
        (0b0011, 0b0010, 6),
        (0b0101, 0b0011, 15),
        (0b0111, 0b0100, 28),
        (0b1111, 0b1111, 225),
        (0b1000, 0b0010, 16),
    ]
    print("\n--- Netlist Simulation Verification ---")
    for m_val, q_val, expected in test_cases:
        state = {}
        # Reset pulse
        sim._eval_scope(str(main.id), [m_val, q_val, 0, 1], state, clk_edge=False, rst=1)
        # Start = 1, Reset = 0, run 10 clock edges
        for cycle in range(10):
            outs = sim._eval_scope(str(main.id), [m_val, q_val, 1, 0], state, clk_edge=True, rst=0)
        # Read final settled outputs
        outs = sim._eval_scope(str(main.id), [m_val, q_val, 0, 0], state, clk_edge=False, rst=0)
        # Outputs order in main: A_out(0), Product(1), Q_out(2), C_out(3), Count(4), Done(5)
        a_out, prod, q_out, c_out, cnt_out, done = outs
        status = "PASS" if (prod == expected and done == 1) else "FAIL"
        print(f"  {m_val:04b} ({m_val:2d}) x {q_val:04b} ({q_val:2d}) -> Product={prod:08b} ({prod:3d}), Done={done}, Expected={expected:08b} ({expected:3d}) [{status}]")
        assert status == "PASS", f"Test failed for {m_val} x {q_val}!"
    print("\nAll 5 test cases PASSED!")


if __name__ == "__main__":
    run_all()

