---
name: ue5-ui-workflow
description: Generate and review UE5 CommonUI and UMG menus, in-game interfaces and comparison screen concepts in a project using Tools/ue5-ui-workflow. Use for UI design, implementation and visual or input regression checks.
---

If the project lacks `Tools/ue5-ui-workflow`, use the bundled README.md for setup. Keep existing project customizations intact.

Read Tools/ue5-ui-workflow/WORKFLOW.md and UI/brief.md from the project root. Inspect the latest UI/log.md and run Tools/UIStatus.ps1. Use the local unreal_ui MCP tools when available, with the documented CLI equivalents as fallback.

Keep game-specific text, imagery, tokens, records and generated reviews on the project side. Treat a request for concepts before implementation as a selection gate. Show the alternatives, identify the review revision, and wait for the user's choice before building that screen. For approved work, use the project build precautions, capture relevant states and log actual evidence and open issues.
