# Artificial starburst amacrine cell (SAC)

A passive resistor–capacitor (RC) model of a starburst amacrine cell dendrite, built on breadboards with light-dependent resistors (LDRs) as inputs. Direction selectivity comes from the cable structure alone; no computation happens in the signal path.

- `sim/` circuit simulator (`hw.py`), real-morphology cable model (`morph.py`), all experiments (`run_all.py`), figures (`figs.py`)
- `data/` public SAC morphologies from ModelDB 223890 (Ding et al., Nature 2016)
- `paper/` IEEE-format paper and figures
- `docs/` hardware build guide (LaTeX/TikZ) and bill of materials
- `twin/` interactive 3D digital twin (browser, Three.js)

Simulated results are synthetic. Measured hardware data will be added under `hardware/`.
