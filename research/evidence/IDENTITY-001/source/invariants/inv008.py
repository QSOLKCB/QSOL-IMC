"""Bounded semantic test identity, independent of a declared incidental path."""
import json


def _text(value, *, empty=False):
    if (type(value) is not str or (not empty and not value)
            or any(not 32 <= ord(char) <= 126 for char in value)):
        raise ValueError('expected printable ASCII text')
    return value


def identity(namespace, case, parameters, fixture_path):
    """Encode exact semantic fields; fixture_path is declared incidental."""
    _text(namespace)
    _text(case)
    _text(fixture_path)
    if type(parameters) is not tuple:
        raise ValueError('expected tuple of parameter pairs')
    fields = {}
    for pair in parameters:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError('expected parameter pair')
        name, value = pair
        _text(name)
        _text(value, empty=True)
        if name in fields:
            raise ValueError('duplicate semantic parameter')
        fields[name] = value
    return json.dumps([namespace, case, sorted(fields.items())],
                      ensure_ascii=True, separators=(',', ':')).encode('ascii')


def outcome_ledger(records):
    """Reject duplicate logical cases instead of overwriting their outcomes."""
    ledger = {}
    for namespace, case, parameters, fixture_path, outcome in records:
        key = identity(namespace, case, parameters, fixture_path)
        if type(outcome) is not str or outcome not in ('passed', 'failed', 'skipped'):
            raise ValueError('invalid outcome')
        if key in ledger:
            raise ValueError('duplicate logical case')
        ledger[key] = outcome
    return ledger


def parity(reference, candidate):
    """Compare a bounded outcome map, not full production OPT receipts."""
    return outcome_ledger(reference) == outcome_ledger(candidate)
