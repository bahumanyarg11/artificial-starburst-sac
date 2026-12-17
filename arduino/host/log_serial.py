#!/usr/bin/env python3
"""Record the Uno's stream to a CSV file.

    pip install pyserial
    python log_serial.py                       # auto-detects the Uno, writes run_<time>.csv
    python log_serial.py --port COM5 --out sweeps_480.csv --rate 200

Press Ctrl+C to stop. Close the Arduino Serial Monitor first (only one program can use the port).
"""
import argparse, sys, time
from datetime import datetime

import serial
import serial.tools.list_ports


def find_port():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        d = (p.description or '') + (p.manufacturer or '')
        if 'Arduino' in d or 'CH340' in d or 'USB' in d or 'ACM' in p.device:
            return p.device
    if ports:
        return ports[0].device
    sys.exit('No serial port found. Is the Uno plugged in?')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port')
    ap.add_argument('--baud', type=int, default=250000)
    ap.add_argument('--rate', type=int, default=200, help='sample rate in Hz (10-400)')
    ap.add_argument('--out')
    ap.add_argument('--note', default='', help='free text saved in the file header, e.g. "480 mm/s, phone screen"')
    a = ap.parse_args()

    port = a.port or find_port()
    out = a.out or datetime.now().strftime('run_%Y%m%d_%H%M%S.csv')
    ser = serial.Serial(port, a.baud, timeout=1)
    time.sleep(2.0)                       # the Uno resets when the port opens
    ser.reset_input_buffer()
    for c in ('s', 'v', f'r{a.rate}', 'g'):
        ser.write((c + '\n').encode())
        time.sleep(0.15)

    n = 0
    t_start = time.time()
    print(f'Logging {port} -> {out}   (Ctrl+C to stop)')
    with open(out, 'w', newline='') as f:
        f.write(f'# note: {a.note}\n# started: {datetime.now().isoformat()}\n')
        try:
            while True:
                line = ser.readline().decode('ascii', 'ignore').strip()
                if not line:
                    continue
                f.write(line + '\n')
                if line.startswith('#'):
                    print(line)
                    continue
                if line[0].isdigit():
                    n += 1
                    if n % 200 == 0:
                        vals = line.split(',')[1:]
                        print(f'\r{n:7d} samples  {time.time() - t_start:6.1f} s   mV: ' + ' '.join(f'{v:>5}' for v in vals), end='')
        except KeyboardInterrupt:
            pass
    ser.write(b's\n')
    ser.close()
    print(f'\nSaved {n} samples to {out}')


if __name__ == '__main__':
    main()
