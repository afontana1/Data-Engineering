from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXAMPLES = [
    'n-tier-example',
    'n-layer-example',
    'hexagonal-example',
    'onion-example',
    'clean-example',
]


def main() -> int:
    failures: list[str] = []
    for example in EXAMPLES:
        print(f'\n=== {example} ===')
        result = subprocess.run(
            [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
            cwd=ROOT / example,
            check=False,
        )
        if result.returncode != 0:
            failures.append(example)

    if failures:
        print('\nFailed:', ', '.join(failures))
        return 1

    print('\nAll architecture examples passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
