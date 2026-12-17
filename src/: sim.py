#!/usr/bin/env python3
"""Task 04 - Document timing and results (simulated digital controller).

Cycle-based model of a small synchronous controller, driven by
practice-data.csv. Produces observed outputs, a waveform (PNG + VCD),
and a filled validation table. Standard library + matplotlib only.

Usage:  python3 src/sim.py            (run from the repository root)
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_DIR = os.path.join(ROOT, "input")
OUT_DIR = os.path.join(ROOT, "output")
os.makedirs(OUT_DIR, exist_ok=True)

# ---- Documented timing assumptions (simulation only, NOT signoff) ----------
T_CLK_NS = 10.0      # clock period: 100 MHz
T_SETUP_NS = 2.0     # assumed input setup before the active (rising) edge
T_HOLD_NS = 1.0      # assumed input hold after the active edge
T_CQ_NS = 1.0        # assumed clock-to-Q delay of the output register
# Inputs are driven T_SETUP_NS + margin before each rising edge, i.e. they
# change at the FALLING edge (T_CLK/2 = 5 ns), so setup slack = 5 - 2 = 3 ns.
# Each test vector is held for exactly one clock cycle.

VALID = {"0", "1"}
FIELDS = ["reset", "enable", "input_a", "input_b"]


def next_state(reset, enable, a, b):
    """Design rule: Y_next = (~reset) & enable & a & b  (reset has priority)."""
    if reset:
        return 0
    return 1 if (enable and a and b) else 0


def parse_row(row):
    """Return (vector, error). Never silently replaces a missing value."""
    vals = {}
    for f in FIELDS:
        raw = (row.get(f) or "").strip()
        if raw == "":
            return None, f"missing value in '{f}'"
        if raw not in VALID:
            return None, f"'{f}'={raw!r} outside documented range {{0,1}}"
        vals[f] = int(raw)
    return vals, None


def simulate(rows):
    """Apply one vector per clock cycle. Returns a list of per-cycle records."""
    y = 0                       # output register, resets to 0
    out = []
    for k, row in enumerate(rows):
        vec, err = parse_row(row)
        t_drive = k * T_CLK_NS + T_CLK_NS / 2          # inputs change @ falling edge
        t_edge = (k + 1) * T_CLK_NS                    # capturing rising edge
        t_out = t_edge + T_CQ_NS                       # output visible after clk-to-q
        if err:
            # Rejected vector: flagged, register forced to safe value 0.
            y_new = 0
            rec = dict(case_id=row["case_id"], valid=0, error=err, y=y_new,
                       reset="", enable="", a="", b="")
        else:
            y_new = next_state(vec["reset"], vec["enable"], vec["input_a"], vec["input_b"])
            rec = dict(case_id=row["case_id"], valid=1, error="", y=y_new,
                       reset=vec["reset"], enable=vec["enable"],
                       a=vec["input_a"], b=vec["input_b"])
        rec.update(t_drive=t_drive, t_edge=t_edge, t_out=t_out,
                   setup_slack=t_edge - t_drive - T_SETUP_NS,
                   hold_slack=(T_CLK_NS / 2) - T_HOLD_NS)   # next change is 5 ns after edge
        out.append(rec)
        y = y_new
    return out


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_vcd(recs, path):
    """Minimal VCD dump (1 time unit = 100 ps, so 10 ns clock = 100 units)."""
    ids = {"clk": "!", "reset": '"', "enable": "#", "input_a": "$",
           "input_b": "%", "Y": "&", "valid": "'"}
    n = len(recs)
    ev = {}
    def add(t, sig, val):
        ev.setdefault(round(t, 3), []).append((sig, val))
    for s_ in ("clk", "reset", "enable", "input_a", "input_b", "Y"):
        add(0, s_, 0)
    add(0, "valid", 1)
    for k in range(1, n + 2):
        add(k * T_CLK_NS, "clk", 1)               # rising (capturing) edge
        add(k * T_CLK_NS + T_CLK_NS / 2, "clk", 0)  # falling edge
    for r in recs:
        td = r["t_drive"]
        if r["valid"]:
            add(td, "reset", r["reset"]); add(td, "enable", r["enable"])
            add(td, "input_a", r["a"]); add(td, "input_b", r["b"])
        add(td, "valid", r["valid"])
        add(r["t_out"], "Y", r["y"])
    with open(path, "w") as f:
        f.write("$date synthetic $end\n$version task04 sim.py $end\n$timescale 100ps $end\n")
        f.write("$scope module ctrl $end\n")
        for name, i in ids.items():
            f.write(f"$var wire 1 {i} {name} $end\n")
        f.write("$upscope $end\n$enddefinitions $end\n")
        for t in sorted(ev):
            f.write(f"#{int(round(t * 10))}\n")
            for sig, val in ev[t]:
                f.write(f"{val}{ids[sig]}\n")


def plot(recs, path):
    n = len(recs)
    T = T_CLK_NS
    sigs = ["clk", "reset", "enable", "input_a", "input_b", "valid", "Y"]
    fig, axes = plt.subplots(len(sigs), 1, figsize=(16, 8.5), sharex=True)
    xmax = (n + 1) * T + 2
    # clock
    clk_t, clk_v = [0], [0]
    for k in range(1, n + 2):
        clk_t += [k * T, k * T, k * T + T / 2, k * T + T / 2]
        clk_v += [0, 1, 1, 0]
    clk_t.append(xmax); clk_v.append(0)
    series = {"clk": (clk_t, clk_v)}
    def step(key, getter, init=0):
        ts, vs = [0], [init]
        for r in recs:
            v = getter(r)
            if v == "":
                v = vs[-1]
            ts += [r["t_drive"], r["t_drive"]]; vs += [vs[-1], v]
        ts.append(xmax); vs.append(vs[-1])
        series[key] = (ts, vs)
    step("reset", lambda r: r["reset"]); step("enable", lambda r: r["enable"])
    step("input_a", lambda r: r["a"]); step("input_b", lambda r: r["b"])
    step("valid", lambda r: r["valid"], init=1)
    ts, vs = [0], [0]
    for r in recs:
        ts += [r["t_out"], r["t_out"]]; vs += [vs[-1], r["y"]]
    ts.append(xmax); vs.append(vs[-1]); series["Y"] = (ts, vs)

    for ax, s in zip(axes, sigs):
        ts, vs = series[s]
        ax.step(ts, vs, where="post" if s != "clk" else "post", lw=1.6,
                color="#d62728" if s == "Y" else "#1f3a93")
        ax.set_ylim(-0.3, 1.4); ax.set_yticks([0, 1]); ax.set_ylabel(s, rotation=0, ha="right", va="center")
        for k in range(n + 2):
            ax.axvline(k * T, color="#cccccc", lw=0.5, zorder=0)
    for k, r in enumerate(recs):
        axes[0].text((k + 1) * T + T / 2, 1.1, r["case_id"], ha="center", fontsize=7, color="#555")
    axes[-1].set_xlabel("time (ns)  -  vectors applied at falling edge, captured at next rising edge; Y valid after t_edge + 1 ns")
    axes[0].set_title("Task 04 - Digital controller waveform (simulation only, no physical signoff)")
    axes[-1].set_xlim(0, xmax)
    plt.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def main():
    practice = read_csv(os.path.join(IN_DIR, "practice-data.csv"))

    # --- run 1: full 16-vector practice set ---------------------------------
    recs = simulate(practice)
    exp = {r["case_id"]: int(r["expected_output"]) for r in practice}
    with open(os.path.join(OUT_DIR, "observed_output.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "reset", "enable", "input_a", "input_b", "expected_output",
                    "observed_output", "match", "t_drive_ns", "t_capture_edge_ns",
                    "t_output_valid_ns", "setup_slack_ns", "hold_slack_ns"])
        mism = 0
        for r in recs:
            m = int(r["y"] == exp[r["case_id"]]); mism += (1 - m)
            w.writerow([r["case_id"], r["reset"], r["enable"], r["a"], r["b"],
                        exp[r["case_id"]], r["y"], m, r["t_drive"], r["t_edge"],
                        r["t_out"], r["setup_slack"], r["hold_slack"]])
    plot(recs, os.path.join(OUT_DIR, "waveform_practice.png"))
    write_vcd(recs, os.path.join(OUT_DIR, "waveform_practice.vcd"))
    print(f"practice set: {len(recs)} vectors, mismatches = {mism}")

    # --- validation cases (synthetic where the practice file has no such case)
    def mk(cid, **kw):
        d = dict(case_id=cid, reset="0", enable="0", input_a="0", input_b="0")
        d.update(kw); return d

    cases = [
        # (test_id, name, row, expected_y, expected_valid, expectation text)
        ("T01", "Normal input", mk("T08", reset="0", enable="1", input_a="1", input_b="1"), 1, 1,
         "Y=1 one cycle after vector (reset=0, enable=1, a=1, b=1); taken from practice case T08"),
        ("T02", "Missing or empty input", mk("S01", reset="0", enable="1", input_a="1", input_b=""), 0, 0,
         "Vector rejected (valid=0), Y held at safe 0; missing value NOT silently replaced"),
        ("T03", "Constraint violation", mk("S02", reset="0", enable="1", input_a="2", input_b="1"), 0, 0,
         "Vector rejected (valid=0): input_a=2 violates documented range {0,1}; Y=0"),
        ("T04", "Reset priority", mk("T16", reset="1", enable="1", input_a="1", input_b="1"), 0, 1,
         "Y=0 even though enable=a=b=1, because reset has priority; practice case T16"),
        ("T05", "Enable gating", mk("T04", reset="0", enable="0", input_a="1", input_b="1"), 0, 1,
         "Y=0 when enable=0 despite a=b=1; practice case T04"),
    ]
    val_rows = []
    synth = []
    for tid, name, row, ey, ev, why in cases:
        # Each case is simulated stand-alone (output register starts at 0).
        # A trailing idle vector shows the registered result appearing one cycle later.
        run = simulate([row, mk("IDLE")])
        r0 = run[0]
        ok = (r0["y"] == ey) and (r0["valid"] == ev)
        if row["case_id"].startswith("S"):
            synth.append({"case_id": row["case_id"], **{k: row[k] for k in FIELDS},
                          "note": "SYNTHETIC test vector created for Task 04"})
        plot(run, os.path.join(OUT_DIR, f"waveform_{tid}.png"))
        val_rows.append({
            "test_id": tid, "test_case": name,
            "expected": f"Y={ey}, valid={ev} ({why})",
            "observed": f"Y={r0['y']}, valid={r0['valid']}" + (f", error: {r0['error']}" if r0["error"] else ""),
            "pass_fail": "PASS" if ok else "FAIL",
            "evidence": f"output/waveform_{tid}.png; vector={{reset={row['reset']!r}, enable={row['enable']!r}, a={row['input_a']!r}, b={row['input_b']!r}}}; Y sampled at t={r0['t_out']:.1f} ns (capture edge + clk-to-Q)",
        })
    # full regression as its own validation row
    val_rows.append({
        "test_id": "T06", "test_case": "Full practice-data regression (16 vectors)",
        "expected": "observed_output == expected_output for all 16 rows (only T08 -> 1)",
        "observed": f"{16 - mism}/16 rows match, {mism} mismatches; setup slack min = {min(r['setup_slack'] for r in recs):.1f} ns, hold slack = {recs[0]['hold_slack']:.1f} ns",
        "pass_fail": "PASS" if mism == 0 else "FAIL",
        "evidence": "output/observed_output.csv; output/waveform_practice.png; output/waveform_practice.vcd",
    })
    with open(os.path.join(OUT_DIR, "validation-results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
        w.writeheader(); w.writerows(val_rows)
    with open(os.path.join(OUT_DIR, "synthetic_inputs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["case_id"] + FIELDS + ["note"])
        w.writeheader(); w.writerows(synth)
    for v in val_rows:
        print(v["test_id"], v["pass_fail"], "|", v["observed"])
    if any(v["pass_fail"] != "PASS" for v in val_rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
