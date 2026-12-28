---
name: emby-api
description: Query the user's Emby server with their locally saved API key. Use for Emby library counts, title searches, media audits, watch status, and matching the collection against external lists.
---

# Emby API

Use PowerShell 7 and the bundled [Get-Emby.ps1](scripts/Get-Emby.ps1). Resolve the helper from the installed skill directory. It returns PowerShell objects and only makes GET requests. Network access may require execution outside the sandbox.

```powershell
$emby = Join-Path $HOME '.codex/skills/emby-api/scripts/Get-Emby.ps1'
& $emby Summary | ConvertTo-Json -Depth 4
& $emby Items -Query @{SearchTerm='Alien'; IncludeItemTypes='Movie'} |
    Select-Object Id,Name,ProductionYear
$movies = @(& $emby Items -All -Limit 200 -Query @{
    IncludeItemTypes='Movie'; Fields='ProviderIds'; SortBy='SortName'
})
```

- Use `Libraries` for names and IDs or `Counts` for totals. Filter `Items` by `ParentId` from a library's ItemId or by `IncludeItemTypes` such as Movie, Series or Episode. To inspect one item use `& $emby Item -Id $id -Query @{Fields='MediaSources,ProviderIds'}`.
- Items returns up to 50 matches by default. Use `-All` for complete comparisons and audits. With `-All`, Limit controls page size. Check unique IDs against Counts for unfiltered inventories. Report incomplete results if a page fails.
- For personal history use `& $emby Users` to identify the intended profile, then `& $emby Items -UserId $userId -Query @{IncludeItemTypes='Movie'; Filters='IsUnplayed'} -All`. Resolve ambiguity before attributing activity. Library membership alone says nothing about watch status.
- Compare external lists locally by shared provider ID when available, then normalized title and release year. Flag ambiguous remakes or alternate cuts. Project only fields needed for the answer. Avoid exposing full file paths or streaming URLs.

## Connection and permissions

The helper reads the Windows-encrypted SecureString at `$HOME\AppData\Local\Emby-Codex.xml` on this PC. Sandboxed LOCALAPPDATA can point elsewhere. Never display the key, paste it into a URL, copy it into the skill, or ask for it in chat.

Set both variables in the PowerShell session that runs the helper or launches Codex. Replace the examples with your trusted server's API base URL and exact, case-sensitive server name.

```powershell
$env:EMBY_BASE_URL = 'https://media.example.com/emby'
$env:EMBY_SERVER_NAME = 'My Emby Server'
```

Use HTTPS whenever possible. HTTP exposes the key in transit and should only be used on a trusted LAN. The helper checks the public server name before sending the key. This catches configuration mistakes but cannot authenticate the server. Stop on a mismatch.

If the key is missing or revoked, have the user save a dedicated key in their own Windows PowerShell prompt with `Read-Host 'Emby API Key' -AsSecureString | Export-Clixml "$HOME\AppData\Local\Emby-Codex.xml"`.

The helper is read-only. Treat server changes as separate work requiring authorization for the specific change. The API key itself may grant broader access.
