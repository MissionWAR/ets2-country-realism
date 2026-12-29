<#
.SYNOPSIS
    Zero-cloud-secret local SteamCMD Workshop sync launcher for ETS2 Country Realism.

.DESCRIPTION
    Resolves settings using strict precedence:
      1. CLI parameters
      2. Environment variables (ETS2R_STEAMCMD, STEAM_USERNAME, STEAM_SUMMER_ITEM_ID,
         STEAM_WINTER_ITEM_ID, STEAM_PROMODS_SUMMER_ITEM_ID, STEAM_PROMODS_WINTER_ITEM_ID,
         ETS2_MOD_DIR)
      3. Gitignored JSON config (scripts/local_workshop_sync.local.json) parsed via ConvertFrom-Json

    Never stores Steam passwords, TOTP shared secrets, config.vdf blobs, or Steam Web API keys.
    Pass -NoPause for unattended Windows Task Scheduler runs.
#>

[CmdletBinding()]
param(
    [string]$ConfigPath = (Join-Path $PSScriptRoot 'local_workshop_sync.local.json'),
    [string]$BundleDir = '',
    [string]$SteamCmd = '',
    [string]$SteamUsername = '',
    [string]$SummerItemId = '',
    [string]$WinterItemId = '',
    [ValidateSet('core', 'promods', 'all')]
    [string]$SyncScope = 'core',
    [switch]$IncludeProMods,
    [switch]$ProModsOnly,
    [string]$ProModsSummerItemId = '',
    [string]$ProModsWinterItemId = '',
    [string]$ModDir = '',
    [string]$SnapshotsDir = '',
    [string]$ProModsState = '',
    [switch]$AllowPartialPacks,
    [switch]$StrictSmokeProbe,
    [switch]$NoSmokeProbe,
    [ValidateSet('all', 'summer', 'winter')]
    [string]$TargetEdition = 'all',
    [ValidateSet('dir', 'zip')]
    [string]$Layout = 'dir',
    [switch]$AllowCoreAnomalies,
    [switch]$Force,
    [switch]$DryRun,
    [switch]$GitCommit,
    [switch]$GitPush,
    [switch]$NoPause
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Resolve-Setting {
    param(
        [string]$CliValue,
        [string]$EnvName,
        [object]$ConfigObject,
        [string]$ConfigKey
    )

    if (-not [string]::IsNullOrWhiteSpace($CliValue)) {
        return $CliValue.Trim()
    }
    if (-not [string]::IsNullOrWhiteSpace($EnvName)) {
        $envVal = [Environment]::GetEnvironmentVariable($EnvName)
        if (-not [string]::IsNullOrWhiteSpace($envVal)) {
            return $envVal.Trim()
        }
    }
    if ($null -ne $ConfigObject) {
        $prop = $ConfigObject.PSObject.Properties[$ConfigKey]
        if ($null -ne $prop -and $null -ne $prop.Value) {
            $cfgVal = [string]$prop.Value
            if (-not [string]::IsNullOrWhiteSpace($cfgVal)) {
                return $cfgVal.Trim()
            }
        }
    }
    return ''
}

function Resolve-JsonBoolSetting {
    param(
        [object]$ConfigObject,
        [string]$ConfigKey,
        [string]$ConfigPathLabel
    )

    if ($null -eq $ConfigObject) {
        return $null
    }
    $prop = $ConfigObject.PSObject.Properties[$ConfigKey]
    if ($null -eq $prop -or $null -eq $prop.Value) {
        return $null
    }
    if ($prop.Value -isnot [bool]) {
        throw "Invalid '$ConfigKey' value in '$ConfigPathLabel': expected JSON boolean (true or false)."
    }
    return [bool]$prop.Value
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$configObject = $null
$exitCode = 1
$hadConfigError = $false

try {
    if ($PSBoundParameters.ContainsKey('ConfigPath')) {
        if ([string]::IsNullOrWhiteSpace($ConfigPath) -or -not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
            throw "Explicit -ConfigPath does not exist: '$ConfigPath'"
        }
    }

    if (-not [string]::IsNullOrWhiteSpace($ConfigPath) -and (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
        $rawJson = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8
        $configObject = $rawJson | ConvertFrom-Json

        if ($null -eq $configObject -or $configObject -isnot [PSCustomObject]) {
            throw "Config file '$ConfigPath' must contain a top-level JSON object."
        }

        $forbiddenKeys = @(
            'steam_password',
            'password',
            'shared_secret',
            'steam_shared_secret',
            'config_vdf',
            'steam_config_vdf',
            'steam_web_api_key',
            'web_api_key'
        )
        foreach ($prop in $configObject.PSObject.Properties) {
            if ($forbiddenKeys -contains $prop.Name.ToLowerInvariant()) {
                throw "Refusing to load config '$ConfigPath': forbidden secret key '$($prop.Name)' is not allowed. Use native SteamCMD cached_login without storing secrets on disk."
            }
        }
    }

    $cfgIncludeProMods = Resolve-JsonBoolSetting -ConfigObject $configObject -ConfigKey 'include_promods' -ConfigPathLabel $ConfigPath
    $cfgAllowPartialPacks = Resolve-JsonBoolSetting -ConfigObject $configObject -ConfigKey 'allow_partial_packs' -ConfigPathLabel $ConfigPath
    $cfgSmokeProbe = Resolve-JsonBoolSetting -ConfigObject $configObject -ConfigKey 'smoke_probe' -ConfigPathLabel $ConfigPath
    $cfgStrictSmokeProbe = Resolve-JsonBoolSetting -ConfigObject $configObject -ConfigKey 'strict_smoke_probe' -ConfigPathLabel $ConfigPath

    $resolvedBundleDir = Resolve-Setting -CliValue $BundleDir -EnvName '' -ConfigObject $configObject -ConfigKey 'bundle_dir'
    $resolvedSteamCmd = Resolve-Setting -CliValue $SteamCmd -EnvName 'ETS2R_STEAMCMD' -ConfigObject $configObject -ConfigKey 'steamcmd'
    $resolvedUsername = Resolve-Setting -CliValue $SteamUsername -EnvName 'STEAM_USERNAME' -ConfigObject $configObject -ConfigKey 'steam_username'
    $resolvedSummerId = Resolve-Setting -CliValue $SummerItemId -EnvName 'STEAM_SUMMER_ITEM_ID' -ConfigObject $configObject -ConfigKey 'summer_item_id'
    $resolvedWinterId = Resolve-Setting -CliValue $WinterItemId -EnvName 'STEAM_WINTER_ITEM_ID' -ConfigObject $configObject -ConfigKey 'winter_item_id'
    $resolvedProModsSummerId = Resolve-Setting -CliValue $ProModsSummerItemId -EnvName 'STEAM_PROMODS_SUMMER_ITEM_ID' -ConfigObject $configObject -ConfigKey 'promods_summer_item_id'
    $resolvedProModsWinterId = Resolve-Setting -CliValue $ProModsWinterItemId -EnvName 'STEAM_PROMODS_WINTER_ITEM_ID' -ConfigObject $configObject -ConfigKey 'promods_winter_item_id'
    $resolvedModDir = Resolve-Setting -CliValue $ModDir -EnvName 'ETS2_MOD_DIR' -ConfigObject $configObject -ConfigKey 'mod_dir'
    $resolvedSnapshotsDir = Resolve-Setting -CliValue $SnapshotsDir -EnvName '' -ConfigObject $configObject -ConfigKey 'snapshots_dir'
    $resolvedProModsState = Resolve-Setting -CliValue $ProModsState -EnvName '' -ConfigObject $configObject -ConfigKey 'promods_state'

    $cfgScope = Resolve-Setting -CliValue '' -EnvName '' -ConfigObject $configObject -ConfigKey 'sync_scope'
    if (-not [string]::IsNullOrWhiteSpace($cfgScope)) {
        if ($cfgScope -notin @('core', 'promods', 'all')) {
            throw "Invalid 'sync_scope' value '$cfgScope' in '$ConfigPath' (expected 'core', 'promods', or 'all')."
        }
        $cfgScope = $cfgScope.ToLowerInvariant()
        if ($cfgScope -eq 'core' -and $cfgIncludeProMods -eq $true) {
            throw "Contradictory JSON config in '$ConfigPath': 'sync_scope' is 'core' while 'include_promods' is true."
        }
        if ($cfgScope -eq 'promods' -and $cfgIncludeProMods -eq $true) {
            throw "Contradictory JSON config in '$ConfigPath': 'sync_scope' is 'promods' while 'include_promods' is true."
        }
        if ($cfgScope -eq 'all' -and $cfgIncludeProMods -eq $false) {
            throw "Contradictory JSON config in '$ConfigPath': 'sync_scope' is 'all' while 'include_promods' is false."
        }
    }
    if ($cfgSmokeProbe -eq $false -and $cfgStrictSmokeProbe -eq $true) {
        throw "Contradictory JSON config in '$ConfigPath': 'smoke_probe' is false while 'strict_smoke_probe' is true."
    }

    $hasCliSyncScope = $PSBoundParameters.ContainsKey('SyncScope')
    $hasCliIncludeProModsBound = $PSBoundParameters.ContainsKey('IncludeProMods')
    $hasCliIncludeProMods = [bool]$IncludeProMods
    $hasCliProModsOnly = [bool]$ProModsOnly

    if ($hasCliIncludeProMods -and $hasCliProModsOnly) {
        throw '-IncludeProMods cannot be combined with -ProModsOnly.'
    }
    if ($hasCliSyncScope -and $SyncScope -eq 'core' -and ($hasCliIncludeProMods -or $hasCliProModsOnly)) {
        throw '-SyncScope core cannot be combined with -IncludeProMods or -ProModsOnly.'
    }
    if ($hasCliSyncScope -and $SyncScope -eq 'all' -and $hasCliProModsOnly) {
        throw '-SyncScope all cannot be combined with -ProModsOnly.'
    }
    if ($hasCliSyncScope -and $SyncScope -eq 'promods' -and $hasCliIncludeProMods) {
        throw '-SyncScope promods cannot be combined with -IncludeProMods.'
    }

    if ($hasCliIncludeProMods) {
        $resolvedScope = 'all'
    }
    elseif ($hasCliProModsOnly) {
        $resolvedScope = 'promods'
    }
    elseif ($hasCliSyncScope) {
        $resolvedScope = $SyncScope
    }
    elseif ($hasCliIncludeProModsBound -and -not $hasCliIncludeProMods) {
        $resolvedScope = 'core'
    }
    elseif (-not [string]::IsNullOrWhiteSpace($cfgScope)) {
        $resolvedScope = $cfgScope
    }
    elseif ($cfgIncludeProMods -eq $true) {
        $resolvedScope = 'all'
    }
    else {
        $resolvedScope = 'core'
    }
    $resolvedScope = $resolvedScope.ToLowerInvariant()

    $hasCliNoSmokeProbe = $PSBoundParameters.ContainsKey('NoSmokeProbe')
    $hasCliStrictSmokeProbe = $PSBoundParameters.ContainsKey('StrictSmokeProbe')
    if ($NoSmokeProbe -and $StrictSmokeProbe) {
        throw '-NoSmokeProbe cannot be combined with -StrictSmokeProbe.'
    }

    $resolvedNoSmokeProbe = ($cfgSmokeProbe -eq $false)
    $resolvedStrictSmokeProbe = ($cfgStrictSmokeProbe -eq $true)
    if ($hasCliNoSmokeProbe) {
        if ([bool]$NoSmokeProbe) {
            $resolvedNoSmokeProbe = $true
            $resolvedStrictSmokeProbe = $false
        }
        else {
            $resolvedNoSmokeProbe = $false
        }
    }
    if ($hasCliStrictSmokeProbe) {
        if ([bool]$StrictSmokeProbe) {
            $resolvedStrictSmokeProbe = $true
            $resolvedNoSmokeProbe = $false
        }
        else {
            $resolvedStrictSmokeProbe = $false
        }
    }

    if ($PSBoundParameters.ContainsKey('AllowPartialPacks')) {
        $resolvedAllowPartialPacks = [bool]$AllowPartialPacks
    }
    else {
        $resolvedAllowPartialPacks = ($cfgAllowPartialPacks -eq $true)
    }

    $idEntries = New-Object 'System.Collections.Generic.List[object]'
    if (-not [string]::IsNullOrWhiteSpace($resolvedSummerId)) {
        $idEntries.Add([PSCustomObject]@{ Label = 'summer_item_id'; Value = $resolvedSummerId })
    }
    if (-not [string]::IsNullOrWhiteSpace($resolvedWinterId)) {
        $idEntries.Add([PSCustomObject]@{ Label = 'winter_item_id'; Value = $resolvedWinterId })
    }
    if ($resolvedScope -ne 'core') {
        if (-not [string]::IsNullOrWhiteSpace($resolvedProModsSummerId)) {
            $idEntries.Add([PSCustomObject]@{ Label = 'promods_summer_item_id'; Value = $resolvedProModsSummerId })
        }
        if (-not [string]::IsNullOrWhiteSpace($resolvedProModsWinterId)) {
            $idEntries.Add([PSCustomObject]@{ Label = 'promods_winter_item_id'; Value = $resolvedProModsWinterId })
        }
    }
    else {
        if (-not [string]::IsNullOrWhiteSpace($ProModsSummerItemId)) {
            $idEntries.Add([PSCustomObject]@{ Label = 'promods_summer_item_id'; Value = $ProModsSummerItemId.Trim() })
        }
        if (-not [string]::IsNullOrWhiteSpace($ProModsWinterItemId)) {
            $idEntries.Add([PSCustomObject]@{ Label = 'promods_winter_item_id'; Value = $ProModsWinterItemId.Trim() })
        }
    }

    $seenIds = @{}
    foreach ($entry in $idEntries) {
        if ($entry.Value -notmatch '^[1-9][0-9]*$') {
            throw "Invalid Workshop item ID for '$($entry.Label)': '$($entry.Value)' (expected a positive integer)."
        }
        if ($seenIds.ContainsKey($entry.Value)) {
            throw "Duplicate Workshop item ID '$($entry.Value)' configured for '$($seenIds[$entry.Value])' and '$($entry.Label)'; all configured Workshop item IDs must be pairwise distinct."
        }
        $seenIds[$entry.Value] = $entry.Label
    }

    $resolvedTarget = $TargetEdition
    if (-not $PSBoundParameters.ContainsKey('TargetEdition')) {
        $cfgTarget = Resolve-Setting -CliValue '' -EnvName '' -ConfigObject $configObject -ConfigKey 'target_edition'
        if (-not [string]::IsNullOrWhiteSpace($cfgTarget)) {
            if ($cfgTarget -notin @('all', 'summer', 'winter')) {
                throw "Invalid 'target_edition' value '$cfgTarget' in '$ConfigPath' (expected 'all', 'summer', or 'winter')."
            }
            $resolvedTarget = $cfgTarget
        }
    }
    $resolvedTarget = $resolvedTarget.ToLowerInvariant()

    $resolvedLayout = $Layout
    if (-not $PSBoundParameters.ContainsKey('Layout')) {
        $cfgLayout = Resolve-Setting -CliValue '' -EnvName '' -ConfigObject $configObject -ConfigKey 'layout'
        if (-not [string]::IsNullOrWhiteSpace($cfgLayout)) {
            if ($cfgLayout -notin @('dir', 'zip')) {
                throw "Invalid 'layout' value '$cfgLayout' in '$ConfigPath' (expected 'dir' or 'zip')."
            }
            $resolvedLayout = $cfgLayout
        }
    }
    $resolvedLayout = $resolvedLayout.ToLowerInvariant()

    $uvArgs = [System.Collections.Generic.List[string]]::new()
    foreach ($baseArg in @('run', '--offline', 'ets2-realism', 'publish', 'local-sync')) {
        $uvArgs.Add($baseArg)
    }

    if (-not [string]::IsNullOrWhiteSpace($resolvedBundleDir)) {
        $uvArgs.Add('--bundle-dir')
        $uvArgs.Add($resolvedBundleDir)
    }
    if (-not [string]::IsNullOrWhiteSpace($resolvedSteamCmd)) {
        $uvArgs.Add('--steamcmd')
        $uvArgs.Add($resolvedSteamCmd)
    }
    if (-not [string]::IsNullOrWhiteSpace($resolvedUsername)) {
        $uvArgs.Add('--steam-username')
        $uvArgs.Add($resolvedUsername)
    }
    if (-not [string]::IsNullOrWhiteSpace($resolvedSummerId)) {
        $uvArgs.Add('--summer-item-id')
        $uvArgs.Add($resolvedSummerId)
    }
    if (-not [string]::IsNullOrWhiteSpace($resolvedWinterId)) {
        $uvArgs.Add('--winter-item-id')
        $uvArgs.Add($resolvedWinterId)
    }

    if ($resolvedScope -ne 'core' -or $hasCliSyncScope) {
        $uvArgs.Add('--sync-scope')
        $uvArgs.Add($resolvedScope)
    }
    if ($resolvedScope -ne 'core') {
        if (-not [string]::IsNullOrWhiteSpace($resolvedProModsSummerId)) {
            $uvArgs.Add('--promods-summer-item-id')
            $uvArgs.Add($resolvedProModsSummerId)
        }
        if (-not [string]::IsNullOrWhiteSpace($resolvedProModsWinterId)) {
            $uvArgs.Add('--promods-winter-item-id')
            $uvArgs.Add($resolvedProModsWinterId)
        }
        if (-not [string]::IsNullOrWhiteSpace($resolvedModDir)) {
            $uvArgs.Add('--mod-dir')
            $uvArgs.Add($resolvedModDir)
        }
        if (-not [string]::IsNullOrWhiteSpace($resolvedSnapshotsDir)) {
            $uvArgs.Add('--snapshots-dir')
            $uvArgs.Add($resolvedSnapshotsDir)
        }
        if (-not [string]::IsNullOrWhiteSpace($resolvedProModsState)) {
            $uvArgs.Add('--promods-state')
            $uvArgs.Add($resolvedProModsState)
        }
        if ($resolvedAllowPartialPacks) {
            $uvArgs.Add('--allow-partial-packs')
        }
    }

    $uvArgs.Add('--target-edition')
    $uvArgs.Add($resolvedTarget)
    $uvArgs.Add('--layout')
    $uvArgs.Add($resolvedLayout)

    if ($resolvedNoSmokeProbe) {
        $uvArgs.Add('--no-smoke-probe')
    }
    elseif ($resolvedStrictSmokeProbe) {
        $uvArgs.Add('--strict-smoke-probe')
    }

    if ($AllowCoreAnomalies) { $uvArgs.Add('--allow-core-anomalies') }
    if ($Force) { $uvArgs.Add('--force') }
    if ($DryRun) { $uvArgs.Add('--dry-run') }
    if ($GitCommit) { $uvArgs.Add('--git-commit') }
    if ($GitPush) { $uvArgs.Add('--git-push') }

    Push-Location -LiteralPath $repoRoot
    $prevErrorAction = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & uv @uvArgs
        $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 1 }
    }
    finally {
        $ErrorActionPreference = $prevErrorAction
        Pop-Location
    }
}
catch {
    $hadConfigError = $true
    $exitCode = 1
    Write-Host "Local Workshop sync error: $($_.Exception.Message)" -ForegroundColor Red
}

if (-not $hadConfigError) {
    if ($exitCode -eq 0) {
        Write-Host 'Local Workshop sync completed cleanly (exit code 0).' -ForegroundColor Green
    }
    elseif ($exitCode -eq 2) {
        Write-Host 'Local Workshop sync paused by publish anomaly gate (exit code 2). Review gate report before retrying.' -ForegroundColor Yellow
    }
    else {
        Write-Host "Local Workshop sync failed (exit code $exitCode)." -ForegroundColor Red
    }
}

if (-not $NoPause -and [Environment]::UserInteractive) {
    $null = Read-Host 'Press Enter to close'
}

exit $exitCode
