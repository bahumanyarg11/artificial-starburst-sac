# Arduino code: 6-node chain (five 27 kΩ links)

Wiring: `docs/chain/breadboard.png`. Node 1 (soma end) → A0 … node 6 (tip end) → A5.

## Files
| File | What it does |
|---|---|
| `sac_chain_logger/sac_chain_logger.ino` | Uno sketch. Reads A0–A5 at 200 Hz, prints `t_ms,n1_mV,…,n6_mV` at **250000 baud**. Measures the real 5 V supply so the mV values are correct. |
| `host/log_serial.py` | Records the stream to a CSV on the laptop. |
| `host/analyze.py` | Finds every sweep, works out its direction and speed, and reports DSI with 95% confidence intervals, plus a plot. |
| `host/selftest_synthetic.py` | Makes a simulated recording, so you can test the analysis before the hardware works. |
| `stimulus/sweep.html` | Full-screen moving bar for a laptop or phone, calibrated in mm. |

## Steps
1. **Upload.** Open `sac_chain_logger.ino` in the Arduino IDE. Choose Board: Arduino Uno and the right Port, then Upload.
2. **Dark check.** Open the Serial Monitor and set it to **250000 baud**. Cover the LDRs, type `z` and press Enter.
   - Every node should read about **2300–2700 mV**, all within ~150 mV of each other.
   - A node near 900 mV means its LDR or 100 kΩ series resistor isn't connected.
   - A node near 5000 mV or 0 mV means a short.
   - Also measure the REST rail with the multimeter: it should be about 0.9 V.
3. **Quick look (optional).** Type `p`, close the Serial Monitor and open the Serial Plotter at 250000 baud. Wave a torch along the LDRs: the six traces should rise one after another. Type `p` again to go back to CSV output.
4. **Record.** Close the Serial Monitor and Plotter, then run:
   ```
   pip install pyserial numpy matplotlib
   python host/log_serial.py --out speed480.csv --note "480 mm/s, laptop screen"
   ```
5. **Sweep.**
   - Open `stimulus/sweep.html` in a browser (laptop or phone).
   - Calibrate it with a bank card. Enter one speed, e.g. `480`, with 10 pairs.
   - Lay the screen over the LDRs with the bar moving along the chain, and press Start.
   - In a dark room, a torch swept by hand also works, because the analysis measures direction and speed from the data.
6. **Stop.** Press Ctrl+C in the logger.
7. **Analyse:**
   ```
   python host/analyze.py speed480.csv --speed 480
   ```
   Leave out `--speed` for hand sweeps; sweeps are then grouped by their estimated speed.
   The script writes `speed480_report.png`, `speed480_sweeps.csv` and `speed480_summary.csv`.
8. **Speed series.** Repeat steps 4–7 at 120, 240, 480 and 960 mm/s.

## What to expect
The simulation with nominal parts and 1 µF capacitors gives:
- **Node 6 DSI:** about 0.10 at 480 mm/s, falling at much slower or faster speeds.
- **Node 1:** the mirror image (it prefers tip→soma motion).
- **Both DSIs should be positive.** If one is negative, the node order is reversed: check that node 1 really is the soma end and is wired to A0.

## Notes
- The supply reading uses the Uno's internal 1.1 V reference, which can be off by up to ±10%. For exact values, measure the 5 V pin with the multimeter. Then replace `1125300L` in `readVcc()` with `1125300L × (meter mV / vcc_mV reported)`.
- If your capacitors are 10 µF instead of 1 µF, the best speed drops about 10×, to around 50 mm/s.
- Rows starting with `#` in the CSV are comments: header, notes and status lines.
