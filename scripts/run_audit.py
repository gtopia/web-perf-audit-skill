#!/usr/bin/env python3
"""One-command pass-1 audit: collect (Lighthouse) -> probe -> analyze."""

import argparse
import os
import subprocess
import sys

SCRIPTS = os.path.dirname(os.path.abspath(__file__))


def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    return subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description='Run WPERF pass-1 data collection and rule evaluation')
    ap.add_argument('--url', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--form-factor', choices=['mobile', 'desktop'], default='mobile')
    ap.add_argument('--allow-private', action='store_true', help='allow local/private target (only for local test pages)')
    ap.add_argument('--control-url', help='control site to detect local proxy/network bias')
    ap.add_argument('--crux', action='store_true', help='fetch CrUX p75 using PSI_API_KEY env')
    ap.add_argument('--chrome-flags')
    args = ap.parse_args()

    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    collect = os.path.join(out, 'collect.json')
    probe = os.path.join(out, 'probe.json')

    collect_cmd = ['node', os.path.join(SCRIPTS, 'collect.mjs'), '--url', args.url,
                   '--runs', str(args.runs), '--form-factor', args.form_factor, '--out', collect]
    if args.chrome_flags:
        collect_cmd += ['--chrome-flags', args.chrome_flags]
    run(collect_cmd)

    probe_cmd = [sys.executable, os.path.join(SCRIPTS, 'probe.py'), '--url', args.url,
                 '--out', probe, '--form-factor', args.form_factor]
    if args.allow_private: probe_cmd.append('--allow-private')
    if args.crux: probe_cmd.append('--crux')
    if args.control_url: probe_cmd += ['--control-url', args.control_url]
    run(probe_cmd)

    run([sys.executable, os.path.join(SCRIPTS, 'analyze.py'),
         '--collect', collect, '--probe', probe, '--out-dir', out])
    print(f'\nPass 1 complete: {out}/findings.json, {out}/ai-bundle.json')
    print('Next: read ai-bundle.json and write ai-analysis.json, then run analyze.py --findings ... --ai-analysis ...')


if __name__ == '__main__':
    main()
