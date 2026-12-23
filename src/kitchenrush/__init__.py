"""Compatibility namespace for pre-ChowBench scripts and saved Python objects."""

import sys
from importlib import import_module
from pkgutil import walk_packages

import chowbench

# Resolve both spellings to the same types and adapter registry. Only load the
# compatibility aliases when an old script actually imports kitchenrush.
for _, name, _ in walk_packages(chowbench.__path__, "chowbench."):
    if name != "chowbench.cli":  # Keep python -m kitchenrush.cli executable.
        sys.modules[__name__ + name[len("chowbench"):]] = import_module(name)
sys.modules[__name__] = chowbench
