<#
.SYNOPSIS
    Zero-cloud-secret local SteamCMD Workshop sync launcher for ETS2 Country Realism.

.DESCRIPTION
    Resolves settings using strict precedence:
      1. CLI parameters
      2. Environment variables (ETS2R_STEAMCMD, STEAM_USERNAME, STEAM_SUMMER_ITEM_ID, STEAM_WINTER_ITEM_ID)
      3. Gitignored JSON config (scripts/local_workshop_sync.local.json) parsed via ConvertFrom-Json

    Never stores Steam passwords, TOTP shared secrets, or config.vdf blobs.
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
            'steam_config_vdf'
        )
        foreach ($prop in $configObject.PSObject.Properties) {
            if ($forbiddenKeys -contains $prop.Name.ToLowerInvariant()) {
                throw "Refusing to load config '$ConfigPath': forbidden secret key '$($prop.Name)' is not allowed. Use native SteamCMD cached_login without storing secrets on disk."
            }
        }
    }

    $resolvedBundleDir = Resolve-Setting -CliValue $BundleDir -EnvName '' -ConfigObject $configObject -ConfigKey 'bundle_dir'
    $resolvedSteamCmd = Resolve-Setting -CliValue $SteamCmd -EnvName 'ETS2R_STEAMCMD' -ConfigObject $configObject -ConfigKey 'steamcmd'
    $resolvedUsername = Resolve-Setting -CliValue $SteamUsername -EnvName 'STEAM_USERNAME' -ConfigObject $configObject -ConfigKey 'steam_username'
    $resolvedSummerId = Resolve-Setting -CliValue $SummerItemId -EnvName 'STEAM_SUMMER_ITEM_ID' -ConfigObject $configObject -ConfigKey 'summer_item_id'
    $resolvedWinterId = Resolve-Setting -CliValue $WinterItemId -EnvName 'STEAM_WINTER_ITEM_ID' -ConfigObject $configObject -ConfigKey 'winter_item_id'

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

    $uvArgs.Add('--target-edition')
    $uvArgs.Add($resolvedTarget)
    $uvArgs.Add('--layout')
    $uvArgs.Add($resolvedLayout)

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
