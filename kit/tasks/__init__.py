"""Extra coding tasks come in pairs with independently executable examples."""
from importlib import import_module
from pkgutil import iter_modules


def collect(base):
    cases = dict(base)
    for item in sorted(iter_modules(__path__), key=lambda module: module.name):
        module = import_module(f"{__name__}.{item.name}")
        for key, samples in module.CASES.items():
            if key in cases or len(samples) < 4 or len(dict(samples)) != len(samples):
                raise ValueError(f"実装課題 {key} のIDかテストケースを確認してください")
            cases[key] = samples
    return cases
