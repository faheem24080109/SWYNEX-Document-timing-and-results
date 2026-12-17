# SWYNEX-Document-timing-and-results

VLSI Design Internship, Task 04: document waveforms and timing assumptions for a simulated digital controller. **Simulation only, no physical signoff.** All data is synthetic/fictional.

## Contents

| Path | What it is |
|---|---|
| `REPORT.md` | **Simulation report** (design, timing assumptions, waveform, validation, limitations) |
| `input/` | Original supplied files, unmodified: `practice-data.csv`, `data-dictionary.csv`, `validation-template.csv` |
| `src/sim.py` | Cycle-based Python model and test runner |
| `output/observed_output.csv` | Working output: expected vs observed for all 16 vectors, with timing and slack |
| `output/waveform_practice.png` / `.vcd` | Waveform of the 16-vector run (image, and VCD for GTKWave) |
| `output/validation-results.csv` | Filled validation template (6 cases, each with expected, observed, evidence) |
| `output/synthetic_inputs.csv` | The 2 synthetic vectors I created (labeled SYNTHETIC) |
| `output/waveform_T01..T05.png` | Per-case waveform evidence |

## How to run

```
python3 -I src/sim.py
```
Requires Python 3 and `matplotlib`. Prints PASS/FAIL per case and rewrites `output/`.

## Summary

- Model: `Y_next = ~reset & enable & a & b`, registered on the rising edge, reset has priority (inferred from the supplied truth table).
- Assumed timing: 10 ns clock, 2 ns setup, 1 ns hold, 1 ns clock-to-Q (setup slack 3.0 ns, hold slack 4.0 ns).
- Result: 16/16 practice vectors match; 6/6 validation cases pass.

See `REPORT.md` for assumptions, decisions and limitations.
