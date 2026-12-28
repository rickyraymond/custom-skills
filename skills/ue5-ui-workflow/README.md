# UE5 UI workflow

A project-local workflow for Codex, native UMG and CommonUI. Start at [WORKFLOW.md](WORKFLOW.md). The repository holds the kit, concept layouts, material authoring, review tools and portable skill. Keep project data and generated assets in the host.

## Use in another project

1. Copy this entire folder to `Tools/ue5-ui-workflow` in the host project. If the skill is not already installed, copy [SKILL.md](SKILL.md) and `agents/` to `.agents/skills/ue5-ui-workflow/` in that project. Link the workflow from the host AGENTS.md. Keep the project brief, log, tokens, screen JSON, concept reviews and baselines under its own UI directory.
2. Use Python 3.11+ with Pillow for comparison. Optional offline preview rendering uses Python Playwright and installed Edge. From this folder run `python -B -m unittest discover -s tests -v`.
3. Enable CommonUI in the uproject and configure [CommonGameViewportClient](https://dev.epicgames.com/documentation/unreal-engine/common-ui-quickstart-guide-for-unreal-engine) or a subclass. Retain the host's existing input system. Add UMG, Slate, SlateCore, CommonUI, CommonInput and InputCore to the consuming module. Add the absolute path to `unreal` in PrivateIncludePaths, resolved relative to ModuleDirectory. The kit has no asset paths or gameplay types. Tested on UE 5.6.1 for Windows.
4. Generate the host theme header, then use [the kit](unreal/WorkflowUI.h) in the game module. For UI materials use Unreal Python with Editor Scripting Utilities. Call `runpy.run_path(path_to_materials_py)['author']('/Game/YourFolder/UI')` inside Unreal. Reference these assets from cooked content or include that directory in the cook. Never overwrite a graph to refresh it. Author a new version and inspect changes first.
5. Bind a local stdio server with a project-specific entry like the one below. Replace both absolute paths and ensure the launch Python has the required packages. Restart the client after setup. Server and CLI use the same Python functions. No network listener, editor remote execution, package download, global configuration change or login is required.

```toml
[mcp_servers.unreal_ui]
command = "python"
args = ["-B", "D:/Game/Tools/ue5-ui-workflow/server.py", "D:/Game"]
tool_timeout_sec = 180
```

The MCP contract assumes one uproject, Config/DefaultEngine.ini, UI/theme.json and UI/screens. The host supplies Tools/UIStatus.ps1 and the game-specific Windows capture driver Tools/ReviewUI.ps1. The latter takes -Width and -Height, exits nonzero on failure, and puts review.log plus named PNG files under Saved/UIReview/WIDTHxHEIGHT/unique-run. Emit `UI REVIEW PASS` in the log and stdout only after checks succeed. The review script must isolate saves, reject an active editor or game, and bound run time for its own project. Verify in-game input with the project's test harness. MCP does not execute arbitrary Python or console text.

| Tool | Arguments | Effect |
| --- | --- | --- |
| ui_status | none | Read wiring, palette, graph locations, briefs and latest log paths. |
| ui_concepts | screen | Generate three offline alternatives for an existing screen id. |
| ui_capture | resolution | Invoke only the host capture driver. Run one at a time. |
| ui_compare | resolution | Measure the latest passing run against UI/baselines at that size. A failed latest run blocks comparison. |

Use resolution strings 1280x720, 1600x900, 1920x1080, 1920x1200, 2560x1080 or 3840x2160. Require the machine's build and GPU precautions before launching capture. Use the host scripts directly if MCP is unavailable.

[Source revision](https://github.com/rickyraymond/ue5-ui-workflow/tree/a5c369dd27fb22c28ac9708bca2927d58774370c). The portable skill now lives alongside the kit.
