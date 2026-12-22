# Model Validation

The full model validation guide, updated six-case verification table (`IN-01` through `CA-02`), scoring checklist, and deployment test log live in [evidence/validation.md](evidence/validation.md).

## Quick commands (Windows PowerShell)

```powershell
.venv\Scripts\python.exe validate.py --case IN-01
.venv\Scripts\python.exe validate.py
.venv\Scripts\python.exe validate.py --temperature 0.3 --max-steps 4
```

See [evidence/validation.md](evidence/validation.md) for the exact `baseline` vs. `optimized` settings, five-item evaluation checklist, and results table.
