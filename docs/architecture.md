# Architecture: 4-Bit Sequential Binary Multiplier

## Overview

The multiplier implements the **unsigned shift-and-add multiplication algorithm** using a clean separation between **Control Unit** and **Datapath**.

## 1. Datapath Components

- **`Reg_M` (4-bit Multiplicand Register):** Loads `M_in` during initialization and holds it constant throughout the 4 iterations.
- **`Reg_Q` (4-bit Multiplier Register):** Loads `Q_in` during initialization and shifts right on each `SHIFT` cycle, shifting `A[0]` into `Q[3]`.
- **`Reg_A` (4-bit Accumulator Register):** Cleared to `0000` on `Load`, loaded with `Adder.Sum` when `Add_en = 1`, and shifted right on `SHIFT` (`C -> A[3]`).
- **`Reg_C` (1-bit Carry Register):** Cleared to `0` on `Load`, loaded with `Adder.Cout` when `Add_en = 1`, and cleared to `0` on `SHIFT`.
- **`Adder_4bit` (4-bit Ripple-Carry Adder):** Built from 4× `Full_Adder_1bit` subcircuits, computing `{Cout, Sum} = A + M`.

## 2. Control Unit & Counter

- **`Control_Unit_FSM`:** 4-state Moore/Mealy FSM (`IDLE=00`, `ADD=01`, `SHIFT=10`, `DONE=11`):
  - `Load = (~S1 & ~S0) & Start`
  - `Add_en = (~S1 & S0) & Q0`
  - `Shift_en = S1 & ~S0`
  - `Done = S1 & S0`
- **`Counter_3bit_Down`:** Loads `100` (4) on `Load`, decrements by 1 on `Shift_en`, and asserts `Is_One` when `Count == 001` so the 4th shift transitions to `DONE`.
