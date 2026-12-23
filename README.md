# Binary Multiplication Hardware – COA Project

A functional **4-bit unsigned sequential binary multiplier** implemented in **CircuitVerse** using the **shift-and-add algorithm**, with a separated **Datapath** and **Control Unit**.

- **Live CircuitVerse Project:** https://circuitverse.org/users/492067/projects/binary-multiplication-hardware-coa-project
- **CircuitVerse File:** [`circuit/Binary_Multiplication_Hardware_COA.cv`](circuit/Binary_Multiplication_Hardware_COA.cv)

![Main Circuit Live Simulation (1111 x 1111 = 11100001)](screenshots/main_1111x1111_done.png)

---

## Circuit Architecture (6 Hierarchical Tabs)

1. **`Binary_Multiplication_Main`** — Top-level integration of Datapath, Control Unit, Iteration Counter, and Hex/Binary Displays.
2. **`Control_Unit_FSM`** — 4-state FSM (`IDLE`, `ADD`, `SHIFT`, `DONE`) using 2 D-Flip-Flops and combinational gate logic.
3. **`Counter_3bit_Down`** — 3-bit down-counter initialized to `4` (`100`) with `Is_One` (`Count == 001`) terminal detection.
4. **`Reg_4bit_4Mode`** — Reusable 4-bit register (`Hold`, `Load`, `Right-Shift`, `Clear`) used for `M`, `A`, and `Q`.
5. **`Binary_Adder_4bit`** — 4-bit ripple-carry binary adder (`A + M`).
6. **`Full_Adder_1bit`** — 1-bit Full Adder (`Sum = A ^ B ^ Cin`, `Cout = AB + Cin(A ^ B)`).

For detailed equations and datapath routing, see [`docs/architecture.md`](docs/architecture.md).

---

## Verified Test Cases (Live CircuitVerse & Python Netlist Sim)

| Multiplicand (`M_in`) | Multiplier (`Q_in`) | Expected Result | Observed `A_out` | Observed `Q_out` | Observed `Product` | `Done` |
|---|---|---|---|---|---|---|
| `0011` (3) | `0010` (2) | `00000110` (6) | `0000` (`0`) | `0110` (`6`) | `00000110` (6) | `1` |
| `0101` (5) | `0011` (3) | `00001111` (15) | `0000` (`0`) | `1111` (`F`) | `00001111` (15) | `1` |
| `0111` (7) | `0100` (4) | `00011100` (28) | `0001` (`1`) | `1100` (`C`) | `00011100` (28) | `1` |
| `1111` (15) | `1111` (15) | `11100001` (225) | `1110` (`E`) | `0001` (`1`) | `11100001` (225) | `1` |
| `1000` (8) | `0010` (2) | `00010000` (16) | `0001` (`1`) | `0000` (`0`) | `00010000` (16) | `1` |

---

## How to Run Locally

```bash
python scripts/build_multiplier_cv.py
```

This regenerates `Binary_Multiplication_Hardware_COA.cv`, checks all 6 scopes for graph integrity and geometric wire collisions (`0` errors), and runs the cycle-accurate netlist simulation for all 5 test cases.
