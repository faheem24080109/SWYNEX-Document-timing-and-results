# Simulation Report: Document Timing and Results

**Project:** Digital controller (simulated) | **Task 04:** Document timing and results
**Scope:** Waveforms and timing assumptions, **simulation only, no physical signoff.**
**Data:** `practice-data.csv` (supplied, fictional practice case). Two extra vectors are labeled SYNTHETIC.

---

## 1. Design under test (inferred)

`practice-data.csv` gives only input vectors and a steady-state `expected_output`. The 16 rows are the full truth table of `reset, enable, input_a, input_b`. Only `T08` (`reset=0, enable=1, a=1, b=1`) expects `1`; the other 15 expect `0`.

The simplest rule consistent with that table is the one I modelled:

```
Y_next = (NOT reset) AND enable AND input_a AND input_b      (reset has priority)
Y      = register(Y_next) captured on the rising clock edge   (reset value 0)
```

This is an **assumption** (Section 3). The data does not say whether the output is registered or combinational.

## 2. Original-to-output workflow

```
Inputs (unmodified):  practice-data.csv, data-dictionary.csv, validation-template.csv
                      + 2 synthetic vectors (S01, S02) created inside sim.py
                                   |
                                   v
                               sim.py
                                   |
        +--------------------------+---------------------------+
        v                          v                           v
 observed_output.csv      validation-results.csv     waveform_practice.png / .vcd
 (expected vs observed,   (filled template,          waveform_T01..T05.png
  timing and slack)        cases T01-T06)            synthetic_inputs.csv
```

The original inputs are copied unmodified into ``. Nothing is edited in place.

## 3. Timing assumptions (not measured, not signed off)

| Parameter | Value | Basis |
|---|---|---|
| Clock period | 10 ns (100 MHz) | Chosen for readability, no spec supplied |
| Active edge | Rising | Convention |
| Input change time | Falling edge (5 ns before capture) | Gives margin on setup |
| Setup requirement | 2 ns | Assumed |
| Hold requirement | 1 ns | Assumed |
| Clock-to-Q delay | 1 ns | Assumed |
| Vector duration | 1 clock cycle each | One vector per cycle |
| Output latency | 1 cycle: Y valid at capture edge + 1 ns | Registered output assumed |

**Derived slack (all 16 vectors, identical by construction):**
- Setup slack = 5 ns available − 2 ns required = **3.0 ns**
- Hold slack = 5 ns until the next input change − 1 ns required = **4.0 ns**

These are idealized figures from assumed constants. They are not static timing analysis, and no gate, wire or process data was used.

## 4. Waveform

![Practice waveform](waveform_practice.png)

Reading it: vector `T08` is driven at 75 ns and captured at the 80 ns rising edge. `Y` rises at 81 ns, one clock-to-Q after capture. `T09` asserts `reset`, so `Y` falls at 91 ns even though other inputs are still active. Every other vector leaves `Y` at 0. A standard VCD (`waveform_practice.vcd`, timescale 100 ps) is included for GTKWave or similar viewers.

## 5. Validation evidence

| ID | Case | Expected | Observed | Result | Evidence |
|---|---|---|---|---|---|
| T01 | Normal input (practice `T08`: 0,1,1,1) | Y=1, valid=1 | Y=1, valid=1 | PASS | `waveform_T01.png` |
| T02 | Missing input (SYNTHETIC `S01`: `input_b` empty) | Vector rejected, Y=0, value not silently replaced | valid=0, Y=0, error "missing value in 'input_b'" | PASS | `waveform_T02.png` |
| T03 | Constraint violation (SYNTHETIC `S02`: `input_a=2`, range is {0,1}) | Vector rejected, Y=0 | valid=0, Y=0, error "outside documented range {0,1}" | PASS | `waveform_T03.png` |
| T04 | Reset priority (practice `T16`: 1,1,1,1) | Y=0 | Y=0 | PASS | `waveform_T04.png` |
| T05 | Enable gating (practice `T04`: 0,0,1,1) | Y=0 | Y=0 | PASS | `waveform_T05.png` |
| T06 | Full regression, all 16 practice rows | 16/16 match `expected_output` | 16/16 match, 0 mismatches | PASS | `observed_output.csv`, `waveform_practice.png/.vcd` |

The filled template is `validation-results.csv`. Each PASS comes from the script comparing the model's output with the expected value, not from a hand edit. The script exits non-zero if any case fails.

## 6. Decisions

1. **Registered output.** Chosen so there is a meaningful clock-to-Q and setup/hold story to document. A combinational version would give the same truth table with different timing.
2. **Reject, don't repair.** A blank or out-of-range input marks the vector invalid and forces `Y=0`. The learning guide says not to silently replace missing values.
3. **Reset priority.** Practice rows `T13` to `T16` (reset=1) all expect 0, including `T16` with every other input at 1.
4. **Synthetic vectors only where needed.** `practice-data.csv` has no missing-input or out-of-range row, so `S01` and `S02` were created (`synthetic_inputs.csv`).

## 7. Limitations

- Design behavior and timing numbers are assumptions, not given by the task data.
- This is a behavioral Python model. There is no RTL, netlist, SDF back-annotation or STA, and no physical signoff of any kind.
- Setup/hold slack is the same for every vector because the stimulus is ideal. It shows how timing would be documented, not real margin.
- The 16-row input exercises each input combination once and checks no sequential behavior across cycles beyond the reset case.
- Waveforms T01–T05 plot each run for one vector plus one idle cycle; the `valid` trace drops to 0 for rejected vectors (T02, T03). Only the 16-vector plot shows the full sequence.

## 8. Reproduce

```
python3 -I sim.py     # needs Python 3 and matplotlib; regenerates everything in 
```
