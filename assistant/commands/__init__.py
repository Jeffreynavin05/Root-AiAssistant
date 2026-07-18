"""Command package: one module per capability.

To add a new voice command, drop a new .py file in this folder that defines
TOOL_SCHEMAS (a list of Gemini function-declaration dicts) and an
execute(action, **kwargs) function. discover() picks it up automatically —
no other file needs to change.
"""
import importlib
import pkgutil


def discover() -> dict:
    """Import every module in this package and return {module_name: module}."""
    modules = {}
    for _, name, _ in pkgutil.iter_modules(__path__):
        modules[name] = importlib.import_module(f"{__name__}.{name}")
    return modules
