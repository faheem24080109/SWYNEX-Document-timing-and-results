# SWYNEX-Document-timing-and-results

VLSI Design Internship, Task 04: document waveforms and timing assumptions for a simulated digital controller. **Simulation only, no physical signoff.** All data is synthetic/fictional.

All files sit in one folder.

| File | What it is |
|---|---|
| `REPORT.md` | **Simulation report** (design, timing assumptions, waveform, validation, limitations) |
| `sim.py` | Cycle-based Python model and test runner |
| `practice-data.csv`, `data-dictionary.csv`, `validation-template.csv` | Original supplied inputs, unmodified |
| `observed_output.csv` | Working output: expected vs observed for all 16 vectors, with timing and slack |
| `waveform_practice.png`, `waveform_practice.vcd` | Waveform of the 16-vector run (image, and VCD for GTKWave) |
| `validation-results.csv` | Filled validation template (6 cases, each with expected, observed, evidence) |
| `synthetic_inputs.csv` | The 2 synthetic vectors I created (labeled SYNTHETIC) |
| `waveform_T01.png` to `waveform_T05.png` | Per-case waveform evidence |

## How to run

```
python3 -I sim.py
```
Requires Python 3 and `matplotlib`. Reads `practice-data.csv` from the same folder, prints PASS/FAIL per case and regenerates the output files.

## Summary

- Model: `Y_next = ~reset & enable & a & b`, registered on the rising edge, reset has priority (inferred from the supplied truth table).
- Assumed timing: 10 ns clock, 2 ns setup, 1 ns hold, 1 ns clock-to-Q (setup slack 3.0 ns, hold slack 4.0 ns).
- Result: 16/16 practice vectors match; 6/6 validation cases pass.

See `REPORT.md` for assumptions, decisions and limitations.
