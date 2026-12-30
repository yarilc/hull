# Smoke-test Hull release candidates on Windows hosts (PowerShell 5.1 and 7).
#
# Usage:
#   powershell -File tools\smoke-candidate.ps1 -Archives DIR -Operator HANDLE `
#       -HostDescription TEXT [-Product NAME|all|stale] [-Record FILE] [-WorkDir DIR]
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Archives,
    [Parameter(Mandatory = $true)][string]$Operator,
    [Parameter(Mandatory = $true)][string]$HostDescription,
    [string]$Product = 'stale',
    [string]$Record = '',
    [string]$WorkDir = ''
)

Set-StrictMode -Version 3
$ErrorActionPreference = 'Stop'

function Write-SmokeError {
    param([string]$Message)
    [Console]::Error.WriteLine('smoke-candidate: ' + $Message)
    exit 1
}

function ConvertTo-Data {
    param($Value)
    if ($null -eq $Value) {
        return $null
    }
    if ($Value -is [System.Management.Automation.PSCustomObject]) {
        $result = @{}
        foreach ($property in $Value.PSObject.Properties) {
            $result[$property.Name] = ConvertTo-Data $property.Value
        }
        return $result
    }
    if ($Value -is [System.Collections.IDictionary]) {
        $result = @{}
        foreach ($key in $Value.Keys) {
            $result[[string]$key] = ConvertTo-Data $Value[$key]
        }
        return $result
    }
    return $Value
}

function ConvertTo-JsonString {
    param([string]$Text)
    $builder = New-Object System.Text.StringBuilder
    foreach ($character in $Text.ToCharArray()) {
        $code = [int]$character
        if ($character -eq '"') {
            [void]$builder.Append('\"')
        } elseif ($character -eq '\') {
            [void]$builder.Append('\\')
        } elseif ($code -eq 8) {
            [void]$builder.Append('\b')
        } elseif ($code -eq 12) {
            [void]$builder.Append('\f')
        } elseif ($code -eq 10) {
            [void]$builder.Append('\n')
        } elseif ($code -eq 13) {
            [void]$builder.Append('\r')
        } elseif ($code -eq 9) {
            [void]$builder.Append('\t')
        } elseif ($code -lt 32) {
            [void]$builder.Append(('\u{0:x4}' -f $code))
        } elseif ($code -lt 127) {
            [void]$builder.Append($character)
        } else {
            [void]$builder.Append(('\u{0:x4}' -f $code))
        }
    }
    return $builder.ToString()
}

function Get-SortedKey {
    param([string[]]$Keys)
    $copy = @($Keys)
    for ($index = 1; $index -lt $copy.Count; $index++) {
        $current = $copy[$index]
        $position = $index - 1
        while ($position -ge 0 -and [string]::CompareOrdinal($copy[$position], $current) -gt 0) {
            $copy[$position + 1] = $copy[$position]
            $position--
        }
        $copy[$position + 1] = $current
    }
    return $copy
}

function ConvertTo-CanonicalJson {
    param($Value, [int]$Level = 0)
    if ($null -eq $Value) {
        return 'null'
    }
    if ($Value -is [bool]) {
        if ($Value) { return 'true' }
        return 'false'
    }
    if ($Value -is [string]) {
        return '"' + (ConvertTo-JsonString $Value) + '"'
    }
    if ($Value -is [int] -or $Value -is [long] -or $Value -is [int16] -or $Value -is [byte]) {
        return [string]$Value
    }
    if ($Value -is [System.Collections.IDictionary]) {
        $keys = @($Value.Keys | ForEach-Object { [string]$_ })
        if ($keys.Count -eq 0) {
            return '{}'
        }
        $sorted = Get-SortedKey -Keys $keys
        $innerPad = ' ' * (2 * ($Level + 1))
        $outerPad = ' ' * (2 * $Level)
        $lines = New-Object System.Collections.Generic.List[string]
        foreach ($key in $sorted) {
            $rendered = ConvertTo-CanonicalJson -Value $Value[$key] -Level ($Level + 1)
            $lines.Add($innerPad + '"' + (ConvertTo-JsonString $key) + '": ' + $rendered)
        }
        return "{`n" + (($lines.ToArray()) -join ",`n") + "`n" + $outerPad + '}'
    }
    throw ('unsupported JSON value: ' + $Value.GetType().FullName)
}

function Get-RecordData {
    param([string]$Path)
    if (-not [IO.File]::Exists($Path)) {
        return @{ schema = 2; products = @{} }
    }
    try {
        $raw = [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
        $parsed = $raw | ConvertFrom-Json
    } catch {
        Write-SmokeError ('invalid release-smoke.json: ' + $_.Exception.Message)
    }
    $data = ConvertTo-Data $parsed
    if (-not ($data -is [System.Collections.IDictionary])) {
        Write-SmokeError 'release-smoke.json must hold a JSON object'
    }
    if (-not $data.ContainsKey('schema') -or [int]$data['schema'] -ne 2) {
        Write-SmokeError 'release-smoke.json must use schema 2'
    }
    $data['schema'] = 2
    if (-not $data.ContainsKey('products') -or -not ($data['products'] -is [System.Collections.IDictionary])) {
        Write-SmokeError 'release-smoke.json: products must be an object'
    }
    return $data
}

function Save-RecordData {
    param([string]$Path, $Data)
    $canonical = (ConvertTo-CanonicalJson -Value $Data) + "`n"
    $parent = Split-Path -Parent $Path
    if ($parent -and -not [IO.Directory]::Exists($parent)) {
        [void][IO.Directory]::CreateDirectory($parent)
    }
    [IO.File]::WriteAllBytes($Path, [Text.Encoding]::ASCII.GetBytes($canonical))
}

if (-not (Test-Path -LiteralPath $Archives -PathType Container)) {
    Write-SmokeError ('archives directory not found: ' + $Archives)
}
$archivesPath = (Resolve-Path -LiteralPath $Archives).ProviderPath
if ($Record -eq '') {
    $scriptRoot = Split-Path -Parent $PSScriptRoot
    $recordPath = Join-Path $scriptRoot 'release-smoke.json'
} else {
    $recordPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Record)
}

$checksumPath = Join-Path $archivesPath 'SHA256SUMS'
if (-not [IO.File]::Exists($checksumPath)) {
    Write-SmokeError ('missing SHA256SUMS in ' + $archivesPath)
}
$checksumLines = [IO.File]::ReadAllLines($checksumPath, [Text.Encoding]::ASCII)
$checksumProblems = New-Object System.Collections.Generic.List[string]
foreach ($line in $checksumLines) {
    if ($line -eq '') { continue }
    if ($line -notmatch '^([0-9a-fA-F]{64})  (.+)$') {
        $checksumProblems.Add('malformed SHA256SUMS line: ' + $line)
        continue
    }
    $expected = $Matches[1].ToLowerInvariant()
    $filename = $Matches[2]
    $filePath = Join-Path $archivesPath $filename
    if (-not [IO.File]::Exists($filePath)) {
        $checksumProblems.Add('missing archive: ' + $filename)
        continue
    }
    $actual = (Get-FileHash -LiteralPath $filePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected) {
        $checksumProblems.Add('checksum mismatch: ' + $filename)
    }
}
if ($checksumProblems.Count -gt 0) {
    foreach ($problem in $checksumProblems) {
        [Console]::Error.WriteLine('smoke-candidate: ' + $problem)
    }
    exit 1
}

$candidatesPath = Join-Path $archivesPath 'candidates.json'
if (-not [IO.File]::Exists($candidatesPath)) {
    Write-SmokeError ('missing candidates.json in ' + $archivesPath)
}
try {
    $candidates = [IO.File]::ReadAllText($candidatesPath, [Text.Encoding]::UTF8) | ConvertFrom-Json
} catch {
    Write-SmokeError ('invalid candidates.json: ' + $_.Exception.Message)
}
$candidateProducts = @{}
foreach ($property in $candidates.products.PSObject.Properties) {
    $candidateProducts[[string]$property.Name] = [string]$property.Value
}
$candidateNames = Get-SortedKey -Keys @($candidateProducts.Keys)
$arch = 'x86_64'

$recordData = Get-RecordData -Path $recordPath
if ($Product -eq 'all') {
    $selected = $candidateNames
} elseif ($Product -eq 'stale') {
    $selectedList = New-Object System.Collections.Generic.List[string]
    foreach ($name in $candidateNames) {
        $entry = $null
        if ($recordData['products'].ContainsKey($name) -and
            $recordData['products'][$name] -is [System.Collections.IDictionary] -and
            $recordData['products'][$name].ContainsKey($arch) -and
            $recordData['products'][$name][$arch] -is [System.Collections.IDictionary]) {
            $entry = $recordData['products'][$name][$arch]
        }
        $passing = $false
        if ($null -ne $entry -and $entry.ContainsKey('functional_sha256') -and
            [string]$entry['functional_sha256'] -eq $candidateProducts[$name] -and
            $entry.ContainsKey('tests') -and $entry['tests'] -is [System.Collections.IDictionary]) {
            $tests = $entry['tests']
            if ($tests.ContainsKey('setup') -and $tests.ContainsKey('version') -and
                $tests.ContainsKey('session') -and [string]$tests['setup'] -eq 'pass' -and
                [string]$tests['version'] -eq 'pass' -and [string]$tests['session'] -eq 'pass') {
                $passing = $true
            }
        }
        if (-not $passing) {
            $selectedList.Add($name)
        }
    }
    $selected = $selectedList.ToArray()
} else {
    if (-not $candidateProducts.ContainsKey($Product)) {
        Write-SmokeError ('unknown product: ' + $Product)
    }
    $selected = @($Product)
}

if ($selected.Count -eq 0) {
    Write-Output ('smoke-candidate: all products already have passing runs for this ' + $arch + ' digest')
    exit 0
}

$version = [string]$candidates.version
$commit = [string]$candidates.commit
if (-not [string]::IsNullOrEmpty($WorkDir)) {
    $workParent = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($WorkDir)
    if (-not [IO.Directory]::Exists($workParent)) {
        [void][IO.Directory]::CreateDirectory($workParent)
    }
} elseif (([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) -and
        (-not [string]::IsNullOrEmpty($env:USERPROFILE))) {
    $workParent = $env:USERPROFILE
} else {
    $workParent = [IO.Path]::GetTempPath()
}
$tempDirectory = Join-Path $workParent ('hull-smoke-' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($tempDirectory)
$failures = 0
try {
    foreach ($name in $selected) {
        $digest = $candidateProducts[$name]
        $stem = $name + '-v' + $version
        $zipPath = Join-Path $archivesPath ($stem + '.zip')
        if (-not [IO.File]::Exists($zipPath)) {
            Write-SmokeError ('missing archive: ' + $zipPath)
        }
        $extractPath = Join-Path $tempDirectory ('extract-' + $name)
        [void][IO.Directory]::CreateDirectory($extractPath)
        Expand-Archive -LiteralPath $zipPath -DestinationPath $extractPath -Force
        $treePath = Join-Path $extractPath $stem
        if (-not (Test-Path -LiteralPath $treePath -PathType Container)) {
            Write-SmokeError ('archive did not contain ' + $stem)
        }
        $setupStatus = 'not-run'
        $versionStatus = 'not-run'
        $sessionStatus = 'not-run'

        $entryPath = Join-Path $treePath ($name + '.ps1')
        $hostExe = (Get-Process -Id $PID).Path
        $setupCode = 1
        try {
            Push-Location -LiteralPath $treePath
            try {
                & $hostExe -NoProfile -File $entryPath '--hull-install'
                $setupCode = $LASTEXITCODE
            } finally {
                Pop-Location
            }
        } catch {
            $setupCode = 1
        }
        if ($setupCode -eq 0) {
            $setupStatus = 'pass'
        } else {
            $setupStatus = 'fail'
            $failures++
        }

        if ($setupStatus -eq 'pass') {
            $managedDir = Join-Path $env:LOCALAPPDATA 'Programs'
            $managedDir = Join-Path $managedDir $name
            $managed = Join-Path $managedDir ($name + '.ps1')
            $versionOutput = ''
            $versionCode = 1
            if ([IO.File]::Exists($managed)) {
                try {
                    $versionOutput = ((& $hostExe -NoProfile -File $managed '--hull-version' 2>$null) | Out-String).Trim()
                    $versionCode = $LASTEXITCODE
                } catch {
                    $versionCode = 1
                }
            }
            if ($versionCode -eq 0 -and $versionOutput -ceq ($name + ' ' + $version)) {
                $versionStatus = 'pass'
            } else {
                $versionStatus = 'fail'
                $failures++
            }
            $workspace = Join-Path $tempDirectory ('workspace-' + $name)
            [void][IO.Directory]::CreateDirectory($workspace)
            $sessionCode = 1
            if ([IO.File]::Exists($managed)) {
                try {
                    Push-Location -LiteralPath $workspace
                    try {
                        & $hostExe -NoProfile -File $managed '--hull-shell' '-c' 'true' | Out-Null
                        $sessionCode = $LASTEXITCODE
                    } finally {
                        Pop-Location
                    }
                } catch {
                    $sessionCode = 1
                }
            }
            if ($sessionCode -eq 0) {
                $sessionStatus = 'pass'
            } else {
                $sessionStatus = 'fail'
                $failures++
            }
        }

        if ([string]::IsNullOrEmpty($env:HULL_SMOKE_DATE)) {
            $dateValue = Get-Date -Format 'yyyy-MM-dd'
        } else {
            $dateValue = $env:HULL_SMOKE_DATE
        }
        $run = @{
            commit = $commit
            date = $dateValue
            functional_sha256 = $digest
            host = $HostDescription
            operator = $Operator
            tests = @{
                session = $sessionStatus
                setup = $setupStatus
                version = $versionStatus
            }
            version = $version
        }
        if (-not $recordData['products'].ContainsKey($name)) {
            $recordData['products'][$name] = @{}
        }
        $recordData['products'][$name][$arch] = $run
        Save-RecordData -Path $recordPath -Data $recordData
        Write-Output ('smoke-candidate: ' + $name + ' ' + $arch + ': setup=' + $setupStatus +
            ' version=' + $versionStatus + ' session=' + $sessionStatus)
    }
} finally {
    if ([IO.Directory]::Exists($tempDirectory)) {
        $cleanupError = ''
        $removed = $false
        for ($attempt = 1; $attempt -le 5; $attempt++) {
            if (-not [IO.Directory]::Exists($tempDirectory)) {
                $removed = $true
                break
            }
            try {
                Remove-Item -LiteralPath $tempDirectory -Recurse -Force -ErrorAction Stop
                $removed = $true
                break
            } catch {
                $cleanupError = $_.Exception.Message
                if ($attempt -lt 5) {
                    Start-Sleep -Milliseconds 250
                }
            }
        }
        if (-not $removed -and [IO.Directory]::Exists($tempDirectory)) {
            [Console]::Error.WriteLine('smoke-candidate: warning: could not remove temporary work directory ' + $tempDirectory + ': ' + $cleanupError)
        }
    }
}
if ($failures -gt 0) {
    exit 1
}
exit 0
