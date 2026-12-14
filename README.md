# Whiteboard Review Evidence Receipt

An independent, offline prototype inspired by [/dev/fast Whiteboard](https://dev.fast/docs/create-a-review/), which already links reviews and diagrams to code. This prototype explores a narrower idea: label supplied test evidence with the review context it actually covers. It does not integrate with Whiteboard or establish a product gap.

```sh
python3 main.py demo.json
python3 -B -m unittest -v
```

The fictional invoice review has one current pass, two stale records (base changed or fixture changed), one current fail and one missing result. The hunk is unchanged in both stale cases. Output is deterministic JSON, and exit codes are 0 for READY, 1 for HOLD, 2 for invalid input. READY requires every listed check to have exact-context passing evidence.

Input is a JSON object with `checks` (check name to current context) and `evidence` (check name to recorded `context` and `result`: `pass` or `fail`). Each context has exactly three case-sensitive identifiers: `base`, `hunk`, and `fixture`. A producer should supply meaningful immutable IDs; this tool compares them but cannot authenticate evidence, run tests, infer dependencies, or verify merge readiness. Nothing accesses network or modifies the input.
