# From request to playable screen

## 1. Establish the screen contract

Read the host instructions, UI/brief.md and UI/log.md. Check ui_status and inspect the current game code and captures. Record the player's decision, screen entry and exit, owning player, source of truth, fields with units, actions and failure states. Separate measured values, estimates and unknowns. Never mutate a live save to construct a preview. Identify locked decisions and hand edits before changing a screen.

## 2. Explore and select

Write UI/screens/id.json with a short lowercase id. Common fields are title, location, status, goal and action. For two subjects, supply subjects as two labels, traits as [label, left, right] rows, forecast as [label, value] rows, note and conditions. For menus, guides and inventory summaries, set kind to panel and supply section, rows of [label, value], choices, summary and note. Keep values as display strings. Choose a different composition when the task requires a map, diegetic display or other specialist view. Preserve private imagery and branding outside the kit.

From the host root run `python Tools/ue5-ui-workflow/concepts.py id` or ui_concepts. The HTML filename identifies the exact visual revision. For PNGs run `python Tools/ue5-ui-workflow/preview.py <generated.html>` on trusted local output. The three directions compare hierarchy, density and primary action placement with the same data. These are static studies. Review each at its intended viewing distance, identify tradeoffs and recommend one. When approval was requested, stop that screen here. Record the user's selection, revision, date, exceptions and approved constraints in UI/log.md before implementing. Keep superseded evidence. Do not infer approval from a test pass.

## 3. Design system

The host owns UI/theme.json. Give ink and panel six-digit dark sRGB values. Set paper, accent, muted and warm to foreground colors. Use paper for content, muted for supporting labels, accent for active controls and warm for attention. Invert to ink on accent. Every foreground pair against both surfaces must reach 4.5 to 1. Check text over live backgrounds in actual frames and add an opaque surface where needed.

Use integer display, heading, body and caption sizes in Slate points and unit in layout units. Start at 72, 32, 21, 16 and 8 respectively on a 1600 × 900 reference frame. Reserve bold for headings and actions. Allow wrapping and localization. Space related items by one unit, groups by two or three and panels by four or more. Keep important controls inside a 5% safe area. Aim for at least 44 physical pixels per target at minimum size. Fit the reference frame with ScaleBox and use overlay alignment and flowing boxes. Let surplus scene area show. For long content prefer a bounded scrolling list with focus following selection.

Use immediate state feedback, 100–160 ms emphasis and 180–240 ms page transitions when motion conveys meaning. Avoid looping UI pulses. Ambient camera movement should be slow, optional and stationary when reduced motion is active. Keep text fixed. Pair color with shape, label or position. Avoid flashes and forced animation waits.

Run `python Tools/ue5-ui-workflow/theme.py UI/theme.json Source/Module/ProjectTheme.h` to export. Append --check for a read-only drift and contrast test. Keep hand edits in the source tokens or separate code.

## 4. Generate native UI

Create a UCommonActivatableWidget subclass per independent screen. Include the generated reflection header last. Construct the UWidgetTree before AddToViewport and give the owning player a valid desired focus target. Keep UPROPERTY references to persistent objects. Use LOCTEXT, FText::Format and locale-aware numbers. Expose configurable materials and text when designers need to author variants. Blueprint views can subclass the native presenter or use BindWidget with named children and validated types. Do not construct a second tree over authored children.

```cpp
const WorkflowUI::FKit Kit{WidgetTree, ProjectUITheme()};
auto* Controls = Kit.Make<UVerticalBox>();
auto* Accept = Kit.Button(LOCTEXT("Accept", "Confirm"), true);
Controls->AddChildToVerticalBox(Kit.Box(Accept, 360, 64));
WidgetTree->RootWidget = Kit.Surface(Controls, Kit.T.Ink, FMargin(4*Kit.T.Unit));
Accept->OnClicked.AddDynamic(this, &ThisClass::OnAccept);
```

The owner implements the UFUNCTION callback, validates the action against game state and refreshes the display on change. Avoid ticking data bindings. Do not make a second simulation in UI code.

| Kit method | Host responsibility |
| --- | --- |
| Button, Highlight | Bind click and hover, set keyboard focus and a second visual cue. Disable invalid actions and show why. |
| Toggle, Slider | Bind OnCheckStateChanged or OnValueChanged. Give a label and visible value. Support directional steps and cancel. |
| Tabs | Use the returned buttons to choose a WidgetSwitcher page, update highlight and remember last focus per page. |
| List | Supply rows for short lists and scroll selected entries into view. Use UListView for large data sets. |
| Modal | Supply body and action widgets. Push as top input owner, focus the safe choice, block background actions and restore invoking focus on close. |
| Tooltip | Provide the same help on focus or inline. Keep required information out of hover-only text. |

Capture input only on the active page. Route mouse, keyboard and controller to the same actions. Back dismisses one level. Consume the opening and closing gestures, prevent repeat purchase and restore cursor, movement and camera. Use a CommonUI stack for nested independent screens. A small mutually exclusive local state machine is sufficient for one screen and its confirmations.

Use M_UI_Shade for horizontal contrast and M_UI_Footer over a lower edge. Both are translucent UI-domain materials. Parameters are Ink (linear RGB) and Strength (0–1). Set on a dynamic material instance owned by the view. Use a solid backing as a fallback. Keep optional third-party functions in the host after provenance and permissions are verified.

## 5. Review and handoff

- Automate real widget paths. Check entry, hover, movement across the first and last item, activate, cancel, repeat, safe confirmation, restore and reopen. For mouse automation use the painted hit grid with a real pointer path. Check focus and state after every step. Record simulated and physical input separately.
- Inspect 720p, 1080p, 16:10 and ultrawide. Include 4K when suitable. Check long names, empty lists, disabled controls, missing assets, bright scenes, small text, non-color cues, motion off, keyboard-only and controller-only paths. Verify action labels with controller hardware before claiming hardware coverage.
- Collect unique PNG sets and logs with the same seed and screen states. Compare to a reviewed reference at matching resolution using ui_compare or `python Tools/ue5-ui-workflow/compare.py UI/baselines/1920x1080 <new-run>`. Default tolerance is 12 per RGB channel. More than 2% changed pixels fails the CLI. Inspect smaller localized changes and moving backgrounds manually. A missing frame or wrong size fails. Never auto-promote a candidate after a failure.
- Record the revision, approvals, evidence, open issues and next step in the host. Keep licensed content and all captures outside this repository. Rebuild the actual launch target and exercise the original gameplay loop after changing input or viewport routing.
