# Runtime and execution

The entry point `scripts/stl.py` uses its sibling `stl_workflow/` package, not a previous chat's workspace. Always call it through Python. Keep task output/configuration in the active task, not inside this installed skill.

## Discover the interpreter

Prefer an available Python 3.12 environment with the requirements installed. On Codex Desktop, `load_workspace_dependencies` reports the bundled Python executable; use that returned path rather than assuming `python` is on PATH. Then run:

```powershell
& $PythonExe $EntryPoint doctor
& $PythonExe $EntryPoint --help
```

`$EntryPoint` is the absolute path to this skill's `scripts/stl.py`. The doctor report lists package versions and discovered Blender executables. Use the reported Blender path for `inspect --blender` and `render.blender_executable` in job JSON. Blender is optional for geometry processing, but preferred for faithful occlusion and BVH screening.

## Local packaged dependencies

`scripts/_vendor/` contains the already-tested Trimesh, Manifold3D and Rtree packages for **Windows x64 / CPython 3.12**, with distribution metadata and licenses. The entry point uses them only when the interpreter/platform matches `runtime.json`. NumPy, SciPy, Matplotlib and Pillow must be available in the interpreter; the current Codex bundled runtime supplies them. No PYTHONPATH pointing to an old task is needed. No network download is required on this tested machine.

On a different interpreter/platform, incompatible native packages are ignored. If doctor reports missing libraries, create a task-local environment and install `scripts/requirements.txt`; do not install into system Python or alter unrelated environment settings. Use package-download permissions provided for the task.

```powershell
& $PythonExe -m venv work/stl-env
& 'work/stl-env/Scripts/python.exe' -m pip install -r '<skill>/scripts/requirements.txt'
& 'work/stl-env/Scripts/python.exe' '<skill>/scripts/stl.py' doctor
```

Some bundled Python distributions lack working ensurepip. In that case, use their available pip with a task-local target instead of repeatedly creating broken venvs:

```powershell
& $PythonExe -m pip install --target work/stl-deps -r '<skill>/scripts/requirements.txt'
$env:PYTHONPATH = (Resolve-Path work/stl-deps).Path
& $PythonExe '<skill>/scripts/stl.py' doctor
```

Scope environment changes to the command/session and preserve an existing PYTHONPATH if needed. The script's vendor directory takes precedence only for its supported runtime; use a clean environment when intentionally changing native library versions.

## Reproducibility

Create JSON jobs in the active task. Use explicit input units `mm` and record the source SHA-256 from inspection. Relative input/tool paths resolve against the JSON's directory. New runs contain original/final STL, resolved overrides, per-operation checks, versions and source/config/output hashes. `modified.stl` is published only after the required checks pass; failed runs retain diagnostics.

For a complete user-facing deliverable, copy `scripts/stl.py`, the `scripts/stl_workflow/` package and `scripts/requirements.txt` alongside the job/config/results in a task output folder. The vendor cache is optional in that snapshot; users can install the pinned requirements. Do not copy the entire skill or unrelated historical assets into each job.

The original engine tests are in `scripts/tests/`. Use `python -m pytest <skill>/scripts/tests -q` with pytest installed if the engine is changed. Set pytest's temporary directory inside the task when the sandbox cannot use the default OS temporary directory.
