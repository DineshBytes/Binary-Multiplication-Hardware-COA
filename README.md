# Binary Multiplication Hardware — COA Project

[![CircuitVerse](https://img.shields.io/badge/CircuitVerse-Live%20Simulation-4CAF50?style=for-the-badge)](https://circuitverse.org/users/492067/projects/binary-multiplication-hardware-coa-project)
[![Architecture](https://img.shields.io/badge/Architecture-4--Bit%20Shift%20%26%20Add-1F4E79?style=for-the-badge)](#architecture-overview)
[![Tests](https://img.shields.io/badge/Verification-5%2F5%20Test%20Cases%20Passed-2E75B6?style=for-the-badge)](#verified-test-cases)

A complete **4-bit unsigned sequential binary multiplier** designed and verified in **CircuitVerse** using the **shift-and-add multiplication algorithm**, with a clean separation between **Control Unit** and **Datapath**.

- **Live CircuitVerse Project:** [Binary Multiplication Hardware – COA Project](https://circuitverse.org/users/492067/projects/binary-multiplication-hardware-coa-project)
- **CircuitVerse Netlist:** [`circuit/Binary_Multiplication_Hardware_COA.cv`](circuit/Binary_Multiplication_Hardware_COA.cv)
- **Formatted Project Report:** [PDF](docs/COA_Project_Binary_Multiplication_Hardware.pdf) | [DOCX](docs/COA_Project_Binary_Multiplication_Hardware.docx)

![Main Circuit Live Simulation (1111 x 1111 = 11100001)](screenshots/main_1111x1111_done.png)

---

## Architecture Overview

The hardware is organized into **6 hierarchical subcircuit tabs**:

| Tab / Module | Type | Description |
|---|---|---|
| `Binary_Multiplication_Main` | Top-Level | Integrates Datapath, Control Unit, Iteration Counter, Hex Displays, and `Done_LED` |
| `Control_Unit_FSM` | Control | 4-state Moore/Mealy FSM (`IDLE`, `ADD`, `SHIFT`, `DONE`) using 2 D-Flip-Flops and combinational gates |
| `Counter_3bit_Down` | Control | 3-bit down-counter initialized to `4` (`100`) with `Is_One` (`Count == 001`) terminal detection |
| `Reg_4bit_4Mode` | Datapath | Reusable 4-bit register (`00` Hold, `01` Load, `10` Right-Shift, `11` Clear) used for `M`, `A`, and `Q` |
| `Binary_Adder_4bit` | Datapath | 4-bit ripple-carry binary adder computing `{Cout, Sum} = A + M` |
| `Full_Adder_1bit` | Datapath | 1-bit Full Adder (`Sum = A ^ B ^ Cin`, `Cout = AB + Cin(A ^ B)`) |

### Control FSM & Algorithm Flow

```mermaid
stateDiagram-v2
    [*] --> IDLE : Reset = 1
    IDLE --> IDLE : Start = 0
    IDLE --> ADD : Start = 1 / Load M, Q; A=0; C=0; Count=4
    ADD --> SHIFT : Q0=1 -> {C,A}=A+M | Q0=0 -> Hold
    SHIFT --> ADD : Is_One = 0 / RShift {C,A,Q}; Count--
    SHIFT --> DONE : Is_One = 1 / RShift {C,A,Q}; Count=0
    DONE --> DONE : Done = 1 (Hold Product)
    DONE --> IDLE : Reset = 1
```

For full signal routing and Boolean equations, see [`docs/architecture.md`](docs/architecture.md).

---

## Verified Test Cases

Every test case was verified both in our **cycle-accurate Python netlist simulator** and **live in CircuitVerse**:

| Multiplicand (`M_in`) | Multiplier (`Q_in`) | Expected Product | Observed `A_out` | Observed `Q_out` | Observed `Product` | `Done` | Status |
|---|---|---|---|---|---|---|---|
| `0011` (3) | `0010` (2) | `00000110` (6) | `0000` (`0`) | `0110` (`6`) | `00000110` (6) | `1` | PASS |
| `0101` (5) | `0011` (3) | `00001111` (15) | `0000` (`0`) | `1111` (`F`) | `00001111` (15) | `1` | PASS |
| `0111` (7) | `0100` (4) | `00011100` (28) | `0001` (`1`) | `1100` (`C`) | `00011100` (28) | `1` | PASS |
| `1111` (15) | `1111` (15) | `11100001` (225) | `1110` (`E`) | `0001` (`1`) | `11100001` (225) | `1` | PASS |
| `1000` (8) | `0010` (2) | `00010000` (16) | `0001` (`1`) | `0000` (`0`) | `00010000` (16) | `1` | PASS |

---

## Subcircuit Gallery

<details>
<summary>Click to view all subcircuit schematics</summary>

| Control Unit FSM | 3-Bit Down Counter |
|---|---|
| ![Control_Unit_FSM](screenshots/subcircuit_fsm.png) | ![Counter_3bit_Down](screenshots/subcircuit_counter.png) |

| 4-Bit 4-Mode Register | 4-Bit Ripple-Carry Adder |
|---|---|
| ![Reg_4bit_4Mode](screenshots/subcircuit_register.png) | ![Binary_Adder_4bit](screenshots/subcircuit_adder_4bit.png) |

</details>

---

## Repository Structure

```text
Binary-Multiplication-Hardware-COA/
├── circuit/
│   └── Binary_Multiplication_Hardware_COA.cv   # Verified CircuitVerse netlist
├── docs/
│   ├── architecture.md                         # Datapath & FSM equations
│   ├── COA_Project_Binary_Multiplication_Hardware.docx
│   └── COA_Project_Binary_Multiplication_Hardware.pdf
├── screenshots/                                # Live CircuitVerse simulation & subcircuit captures
├── scripts/
│   └── build_multiplier_cv.py                  # Programmatic builder, validator & simulator
└── README.md
```

---

## Local Build & Verification

```bash
python scripts/build_multiplier_cv.py
```

This regenerates `Binary_Multiplication_Hardware_COA.cv`, validates all 6 scopes for graph integrity and zero wire collisions, and simulates all 5 test cases.

---

## Viva-Voce Quick Notes

- **Why is a 1-bit Carry register (`C`) needed?** Adding `A + M` (e.g., `15 × 15`) can produce a 5-bit sum. `C` captures `Cout` so the right shift moves it into `A[3]` without losing the carry bit.
- **How many clock cycles does one multiplication take?** `1` cycle for `Load` (`IDLE → ADD`) plus `4 × 2` cycles (`ADD` + `SHIFT`) = **9 clock cycles**.
- **How does the circuit know when to stop?** `Counter_3bit_Down` loads `4` (`100`) and decrements on each `SHIFT`. When `Count == 001` (`Is_One = 1`), the 4th shift transitions the FSM to `DONE` and lights `Done_LED`.
