# Custom skills

Personal Codex skills. Each folder under [skills](skills/) contains a skill and the files it needs.

## [STL Modifier](skills/stl-modifier/SKILL.md)

Inspect an STL, add magnet pockets, adjust screw holes or cut counterbores for FDM printing. The workflow checks the exported mesh and saves a JSON job so you can repeat an edit with different dimensions.

> Use $stl-modifier to inspect bracket.stl in millimeters. Show me the mounting holes and how much material surrounds each one before we choose a magnet size.

### Restore on a new Windows machine

Run these commands in PowerShell from the repository root. Use Python 3.12 and an environment with the [required packages](skills/stl-modifier/scripts/requirements.txt). The skill bundles Trimesh, Manifold3D and Rtree for 64-bit Windows with CPython 3.12.

```powershell
$skills = Join-Path $HOME '.codex/skills'
$target = Join-Path $skills 'stl-modifier'
if (Test-Path -LiteralPath $target) { throw "Skill already installed at $target" }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
Copy-Item -Recurse -LiteralPath ./skills/stl-modifier -Destination $target
python "$target/scripts/stl.py" doctor
```

Check that `geometry_ready` is `true`. See [runtime setup](skills/stl-modifier/references/runtime.md) for missing dependencies or other platforms. Restart Codex after installing.

For a first edit, see the [job configuration guide](skills/stl-modifier/references/configuration.md) and [magnet pocket example](skills/stl-modifier/assets/magnet-pocket.example.json). Choose coordinates from your own model.
