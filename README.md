# Layered service configuration

`ConfigLayers` publishes a process-local configuration from an ordered list of
named UTF-8 JSON object files. Later layers replace scalar or array values and
merge object keys recursively. An object property set to `null` removes that
property. Arrays are whole values, so `null` inside an array is preserved.

`refresh()` parses every layer before publication. A failed refresh raises
`InvalidLayer` and leaves the last valid generation readable. `snapshot()`
returns the generation, a detached configuration and the source layer for each
scalar or array value. The first publication is generation 1. A no-op refresh
keeps the existing generation. Files are limited to 256 KiB per layer. Callers
should replace each input file atomically. There is no multi-file writer
transaction or durable generation counter.

## Run locally

Python 3.9 or newer, standard library only. The demo generates synthetic input
files in a temporary directory.

```sh
python3 -m venv .venv
.venv/bin/python -m pip check
.venv/bin/python -B -m unittest -v
.venv/bin/python -B demo.py
```

The demo shows port 8080 from the defaults, timeout 4 from the site layer, and
removal of `legacy`. Invalid JSON leaves generation 1 active.
