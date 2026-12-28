# Custom skills

Personal Codex skills. Copy each skill as a complete folder so its relative links and scripts stay together.

| Skill | Use it for |
| --- | --- |
| [Emby API](skills/emby-api/SKILL.md) | Search the local media library, audit titles and check watch history. |
| [Environment Workflow](skills/environment-workflow/SKILL.md) | Take a 3D environment from reference matching through scene review and optional engine staging. |
| [STL Modifier](skills/stl-modifier/SKILL.md) | Edit and validate existing meshes for FDM printing. |
| [UE5 UI Workflow](skills/ue5-ui-workflow/SKILL.md) | Build UMG and CommonUI screens, compare layouts and check captured results. |
| [UE5 Texture and Model Workflow](skills/ue5-agentic-texture-model-workflow/SKILL.md) | Plan 3D assets, check PBR materials in Blender and prepare a UE5 import. |

## Install a skill on Windows

From the repository root, set `$name` to `emby-api`, `environment-workflow`, `stl-modifier`, `ue5-ui-workflow` or `ue5-agentic-texture-model-workflow`. Run the block once per skill, then restart Codex.

```powershell
$name = 'environment-workflow'
$skills = Join-Path $HOME '.codex/skills'
$target = Join-Path $skills $name
if (Test-Path -LiteralPath $target) { throw "Skill already installed at $target" }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
Copy-Item -Recurse -LiteralPath "./skills/$name" -Destination $target -ErrorAction Stop
```

## [Emby API](skills/emby-api/SKILL.md)

Follow the [connection instructions](skills/emby-api/SKILL.md#connection-and-permissions) to set `EMBY_BASE_URL` and `EMBY_SERVER_NAME` and save your API key locally under your Windows account. The read-only PowerShell 7 helper checks the server name before sending the key. Keep the encrypted XML file out of Git.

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

## [UE5 UI Workflow](skills/ue5-ui-workflow/README.md)

Copy the complete `skills/ue5-ui-workflow` folder to `Tools/ue5-ui-workflow` in your Unreal project. Follow the linked setup guide for CommonUI, theme generation and the optional local MCP server. Keep screen data and captures in the project.

> Use $ue5-ui-workflow to sketch three inventory layouts and compare how many inputs it takes to equip an item.

## [UE5 Texture and Model Workflow](skills/ue5-agentic-texture-model-workflow/README.md)

Copy `skills/ue5-agentic-texture-model-workflow` to a separate workspace. Run the [setup steps](skills/ue5-agentic-texture-model-workflow/sensei/pipeline/setup.md) from that copy. Start with local assets or a cost estimate. The workflow includes its own [MIT license](skills/ue5-agentic-texture-model-workflow/LICENSE).

> Use $ue5-agentic-texture-model-workflow to plan a weathered valve for a greenhouse scene. Check the materials and scale before exporting to Unreal.
