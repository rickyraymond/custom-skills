# Custom skills

Personal Codex skills. Copy each skill as a complete folder so its relative links and scripts stay together.

| Skill | Use it for |
| --- | --- |
| [Emby API](skills/emby-api/SKILL.md) | Search the local media library, audit titles and check watch history. |
| [Environment Workflow](skills/environment-workflow/SKILL.md) | Take a 3D environment from reference matching through scene review and optional engine staging. |
| [STL Modifier](skills/stl-modifier/SKILL.md) | Edit and validate existing meshes for FDM printing. |

## Install a skill on Windows

From the repository root, set `$name` to `emby-api`, `environment-workflow` or `stl-modifier`. Run the block once per skill, then restart Codex.

```powershell
$name = 'environment-workflow'
$skills = Join-Path $HOME '.codex/skills'
$target = Join-Path $skills $name
if (Test-Path -LiteralPath $target) { throw "Skill already installed at $target" }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
Copy-Item -Recurse -LiteralPath "./skills/$name" -Destination $target -ErrorAction Stop
```

## [Emby API](skills/emby-api/SKILL.md)

The read-only PowerShell 7 helper is configured for my Emby server on the trusted home network. It checks the server name before sending the key. Follow the [connection instructions](skills/emby-api/SKILL.md#connection-and-permissions) to save the key locally under your Windows account. Keep the encrypted XML file out of Git.

> Use $emby-api to list my libraries and count the movies in my collection.

## [Environment Workflow](skills/environment-workflow/SKILL.md)

Use a project's existing scene and review process or start with a reference and the [scene record](skills/environment-workflow/assets/scene-record.md). The workflow can stop at a Blender review or continue through a test import and runtime checks. It requires no particular project layout or asset provider.

> Use $environment-workflow to compare the station blockout with the concept art. Check the platform scale and sight lines from the entrance before adding props.

## [STL Modifier](skills/stl-modifier/SKILL.md)

Inspect an STL, add magnet pockets, adjust screw holes or cut counterbores for FDM printing. The workflow checks the exported mesh and saves a JSON job so you can repeat an edit with different dimensions.

> Use $stl-modifier to inspect bracket.stl in millimeters. Show me the mounting holes and how much material surrounds each one before we choose a magnet size.

### Check the STL runtime

After installation, use Python 3.12 and an environment with the [required packages](skills/stl-modifier/scripts/requirements.txt). The skill bundles Trimesh, Manifold3D and Rtree for 64-bit Windows with CPython 3.12.

```powershell
python "$HOME/.codex/skills/stl-modifier/scripts/stl.py" doctor
```

Check that `geometry_ready` is `true`. See [runtime setup](skills/stl-modifier/references/runtime.md) for missing dependencies or other platforms.

For a first edit, see the [job configuration guide](skills/stl-modifier/references/configuration.md) and [magnet pocket example](skills/stl-modifier/assets/magnet-pocket.example.json). Choose coordinates from your own model.
