"""PyCharm Run veya python run_dashboard.py [--part 1|2|3|ml]."""
import argparse
from pathlib import Path
import importlib.util
import os
import sys

def main():
    root = Path(__file__).resolve().parent
    if importlib.util.find_spec('streamlit') is None:
        raise SystemExit('Select the project .venv interpreter and install requirements.txt first.')
    parser = argparse.ArgumentParser(description='Big 5 Football Atlas launcher')
    parser.add_argument('--part', choices=['1', '2', '3', 'ml'])
    args, options = parser.parse_known_args()
    script = root / ('ml_charts.py' if args.part=='ml' else f'part{args.part}.py' if args.part else 'app.py')
    if not any(arg.startswith('--server.headless') for arg in options):
        options.insert(0, '--server.headless=false')
    os.chdir(root)
    os.execv(sys.executable, [sys.executable, '-m', 'streamlit', 'run', str(script),
                             '--server.address=127.0.0.1', *options])

if __name__ == '__main__':
    main()
