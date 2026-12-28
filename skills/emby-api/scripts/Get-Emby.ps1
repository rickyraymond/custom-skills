#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Position=0)]
    [ValidateSet('Summary','Libraries','Counts','Users','Items','Item')]
    [string] $Action = 'Summary',
    [ValidatePattern('^[0-9]+$')] [string] $Id,
    [ValidatePattern('^[0-9a-fA-F-]{1,64}$')] [string] $UserId,
    [hashtable] $Query = @{},
    [ValidateRange(1,500)] [int] $Limit = 50,
    [ValidateRange(0,2147483647)] [int] $StartIndex = 0,
    [switch] $All
)
$ErrorActionPreference = 'Stop'
$base = ([string]$env:EMBY_BASE_URL).Trim().TrimEnd('/')
$expectedName = $env:EMBY_SERVER_NAME
$endpoint = $null
if (![uri]::TryCreate($base, [UriKind]::Absolute, [ref]$endpoint) -or
    $endpoint.Scheme -notin 'https','http' -or !$endpoint.Host -or
    $endpoint.UserInfo -or $endpoint.Query -or $endpoint.Fragment) {
    throw 'Set EMBY_BASE_URL to the Emby API base URL without credentials, query or fragment.'
}
if ([string]::IsNullOrWhiteSpace($expectedName)) {
    throw 'Set EMBY_SERVER_NAME to the expected Emby server name.'
}
$keyFile = Join-Path $HOME 'AppData\Local\Emby-Codex.xml'
$headers = @{}
$secret = $null

function Get-EmbyResponse([string] $Route, [hashtable] $Parameters = @{}) {
    $uri = "$base/$Route"
    if ($Parameters.Count) {
        $pairs = foreach ($pair in $Parameters.GetEnumerator()) {
            $value = [uri]::EscapeDataString(($pair.Value -join ','))
            "$($pair.Key)=$value"
        }
        $uri += '?' + ($pairs -join '&')
    }
    try {
        Invoke-RestMethod -Method Get -Uri $uri -Headers $headers -NoProxy -MaximumRedirection 0 -TimeoutSec 30 -Verbose:$false -Debug:$false
    } catch {
        $code = [int]$_.Exception.Response.StatusCode
        if ($code -in 401,403) { throw "Emby denied access (HTTP $code). Check the local key and account permissions." }
        if ($code) { throw "Emby GET $Route failed (HTTP $code)." }
        throw "Cannot reach Emby for $Route. Check LAN connectivity and sandbox network access."
    }
}

function Get-EmbyLibraries {
    (Get-EmbyResponse 'Library/VirtualFolders') | Select-Object Name,CollectionType,ItemId
}

function Get-EmbyCounts {
    Get-EmbyResponse 'Items/Counts' | Select-Object MovieCount,SeriesCount,EpisodeCount,BoxSetCount,SongCount,AlbumCount,BookCount
}

if ($Action -eq 'Item' -and !$Id) { throw 'Item needs -Id.' }
if ($Id -and $Action -ne 'Item') { throw 'Use -Id only with Item.' }
if ($Action -notin 'Items','Item' -and ($UserId -or $Query.Count)) { throw 'UserId and Query require Items or Item.' }
if ($Action -ne 'Items' -and ($All -or $PSBoundParameters.ContainsKey('Limit') -or $PSBoundParameters.ContainsKey('StartIndex'))) {
    throw 'Paging is available only for Items.'
}
$options = @{ Recursive = 'true'; EnableImages = 'false'; EnableTotalRecordCount = 'true' }
foreach ($key in $Query.Keys) {
    if ($key -notmatch '^[A-Za-z][A-Za-z0-9]*$' -or $key -in 'ApiKey','Token','AccessToken','StartIndex','Limit','UserId','EnableTotalRecordCount') {
        throw 'Invalid or reserved query parameter. Use the named options for paging and user selection.'
    }
    $options[$key] = $Query[$key]
}
if ($Action -eq 'Item') { $options['Ids'] = $Id }
if ($UserId) { $options['UserId'] = $UserId }
if (!(Test-Path -LiteralPath $keyFile -PathType Leaf)) { throw 'Missing Emby-Codex.xml in your Windows Local AppData folder.' }
try {
    $server = Get-EmbyResponse 'System/Info/Public'
    if ($server.ServerName -cne $expectedName) { throw 'Unexpected Emby server. Stopped before sending the key.' }
    try {
        $secret = Import-Clixml -LiteralPath $keyFile
        if ($secret -isnot [securestring] -or !$secret.Length) { throw 'Invalid key' }
        $headers['X-Emby-Token'] = [Net.NetworkCredential]::new('', $secret).Password.Trim()
    } catch { throw 'Cannot read Emby-Codex.xml. Use the Windows account and PC that saved the key.' }
    switch ($Action) {
        'Summary' {
            [pscustomobject]@{Server=$server.ServerName; Version=$server.Version; Libraries=@(Get-EmbyLibraries); Counts=Get-EmbyCounts}
        }
        'Libraries' { Get-EmbyLibraries }
        'Counts' { Get-EmbyCounts }
        'Users' { (Get-EmbyResponse 'Users') | Select-Object Name,Id }
        default {
            $options['Limit'] = $Limit
            $options['StartIndex'] = $StartIndex
            $lastFirst = $null
            do {
                $page = Get-EmbyResponse 'Items' $options
                if ($null -eq $page.Items) { throw 'Emby returned an invalid item page.' }
                if ($All -and $null -eq $page.TotalRecordCount) { throw 'Cannot verify a complete result without TotalRecordCount.' }
                if (!$page.Items.Count) {
                    if ($All -and $options.StartIndex -lt $page.TotalRecordCount) { throw 'Emby stopped paging early. Results are incomplete.' }
                    break
                }
                if ($lastFirst -and $page.Items[0].Id -eq $lastFirst) { throw 'Emby repeated a page. Results are incomplete.' }
                $lastFirst = $page.Items[0].Id
                $page.Items
                $options.StartIndex += $page.Items.Count
            } while ($All -and $options.StartIndex -lt $page.TotalRecordCount)
        }
    }
} finally {
    $headers.Clear()
    if ($secret -is [securestring]) { $secret.Dispose() }
}
