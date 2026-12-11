"""Import every module in the ``picogl`` package and report what fails.

This is the packaging gate: it catches dependencies that are used but not
declared, modules left behind by a refactor, and assets that are loaded at
runtime but never shipped in the wheel. Run it against an *installed* copy of
picogl, not the source tree, so that missing package data shows up:

.. code-block:: bash

    python -m build --wheel
    pip install dist/picogl-*.whl
    python tools/import_smoke.py --allow-missing elmo

:Example:

.. code-block:: bash

    # Fail on any import error at all.
    python tools/import_smoke.py
"""

from __future__ import annotations

import argparse
import importlib
import pkgutil
import sys
from collections import defaultdict
from typing import Iterable

#: Subpackages that are demos or tests rather than library code.
EXCLUDED_PARTS = (".examples", ".tests")


def iter_module_names(package_name: str = "picogl") -> Iterable[str]:
    """Yield the importable module names of *package_name*.

    :param package_name: Top-level package to walk.
    :return: Iterator of dotted module names, demos and tests excluded.
    """
    package = importlib.import_module(package_name)

    for info in pkgutil.walk_packages(package.__path__, f"{package_name}."):
        if any(part in info.name for part in EXCLUDED_PARTS):
            continue
        yield info.name


def missing_root(error: BaseException) -> str | None:
    """Return the top-level package name a :class:`ModuleNotFoundError` names.

    :param error: The exception raised while importing.
    :return: Top-level distribution name, or ``None`` for other errors.
    """
    if isinstance(error, ModuleNotFoundError) and error.name:
        return error.name.split(".")[0]

    return None


def main() -> int:
    """Import every picogl module and report failures.

    :return: ``0`` when every module imported, or only modules whose failure was
        explicitly allowed; ``1`` otherwise.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--allow-missing",
        action="append",
        default=[],
        metavar="DIST",
        help=(
            "Tolerate ModuleNotFoundError for this top-level package. "
            "Repeatable. Use for known, documented gaps only."
        ),
    )
    parser.add_argument(
        "--package", default="picogl", help="Package to walk (default: picogl)."
    )
    args = parser.parse_args()
    allowed = set(args.allow_missing)

    failures: dict[str, list[str]] = defaultdict(list)
    tolerated: dict[str, list[str]] = defaultdict(list)
    total = 0

    for name in iter_module_names(args.package):
        total += 1

        try:
            importlib.import_module(name)
        except BaseException as error:  # noqa: BLE001 - report, never propagate
            root = missing_root(error)
            bucket = tolerated if root in allowed else failures
            bucket[f"{type(error).__name__}: {error}"].append(name)

    hard = sum(len(v) for v in failures.values())
    soft = sum(len(v) for v in tolerated.values())
    print(f"picogl import smoke: {total - hard - soft}/{total} imported")

    if soft:
        print(f"\ntolerated ({soft}), via --allow-missing {sorted(allowed)}:")
        for reason, modules in sorted(tolerated.items()):
            print(f"  {len(modules):4}  {reason}")

    if not failures:
        print("\nOK")
        return 0

    print(f"\nFAILED ({hard}):")
    for reason, modules in sorted(failures.items(), key=lambda kv: -len(kv[1])):
        print(f"  {len(modules):4}  {reason}")
        for module in modules[:5]:
            print(f"          {module}")

    return 1


if __name__ == "__main__":
    sys.exit(main())
