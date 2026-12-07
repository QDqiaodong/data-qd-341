"""Publish effective service configuration and its value provenance."""
import json
import math
from pathlib import Path
from threading import Lock


class InvalidLayer(ValueError):
    """A layer could not be read as an unambiguous JSON object."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate key: {key}')
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f'invalid JSON constant: {value}')


def _finite_number(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('number exceeds finite floating-point range')
    return number


def _overlay(target, patch, origins, name, prefix=()):
    for key, value in patch.items():
        path = prefix + (key,)
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _overlay(target[key], value, origins, name, path)
            continue
        for old in tuple(origins):
            if old[:len(path)] == path:
                del origins[old]
        if value is None:
            target.pop(key, None)
        elif isinstance(value, dict):
            target[key] = {}
            _overlay(target[key], value, origins, name, path)
        else:
            target[key] = value
            origins[path] = name


class ConfigLayers:
    """A process-local publisher with ordered, named input files."""

    def __init__(self, layers):
        self._layers = tuple((name, Path(path)) for name, path in layers)
        names = [name for name, _ in self._layers]
        if not names or any(not isinstance(name, str) or not name for name in names):
            raise ValueError('expected at least one named layer')
        if len(names) != len(set(names)):
            raise ValueError('duplicate layer name')
        self._lock = Lock()
        self._active = (0, '{}', {})

    def refresh(self):
        """Read all layers and publish them together after successful parsing."""
        with self._lock:
            values, origins = {}, {}
            for name, path in self._layers:
                try:
                    with path.open('rb') as source:
                        data = source.read(262145)
                    if len(data) > 262144:
                        raise ValueError('layer exceeds 256 KiB')
                    patch = json.loads(data.decode('utf-8'), object_pairs_hook=_unique_object,
                                       parse_constant=_reject_constant, parse_float=_finite_number)
                    if not isinstance(patch, dict):
                        raise ValueError('top level must be an object')
                    _overlay(values, patch, origins, name)
                except (OSError, ValueError, RecursionError) as exc:
                    raise InvalidLayer(f'layer {name}: {exc}') from exc
            try:
                encoded = json.dumps(values, sort_keys=True, allow_nan=False)
            except (ValueError, RecursionError) as exc:
                raise InvalidLayer(f'effective configuration: {exc}') from exc
            generation, previous, previous_origins = self._active
            if generation == 0 or (encoded, origins) != (previous, previous_origins):
                self._active = (generation + 1, encoded, origins)
            return self._active[0]

    def snapshot(self):
        """Return the generation, detached configuration and leaf provenance."""
        with self._lock:
            generation, encoded, origins = self._active
            return generation, json.loads(encoded), dict(origins)
