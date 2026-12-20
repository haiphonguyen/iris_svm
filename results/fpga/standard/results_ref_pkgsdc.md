# Quartus results: initial version with the package's own .sdc

Read back from the compiled project (build/quartus/ref_last_run/parallel_pkgsdc) by quartus/scripts/run_quartus.py metrics().
Power: vectorless estimate of the Power Analyzer, NOT a measurement.

| Project | LE | Registers | 9-bit multipliers | Memory bits | Pins | Fmax (Slow 85C) | Worst setup slack (ns) | Worst hold slack (ns) | Total power (est.) | Core dynamic (est.) |
|---|---|---|---|---|---|---|---|---|---|---|
| ref_parallel_pkgsdc | 2,303 | 849 | 0 | 11,008 | 55 | 52.47 MHz | 0.942 | 0.174 | 174.68 mW | 16.42 mW |
