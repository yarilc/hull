# Offline logic tests for tools/smoke-candidate.ps1 against stub archives.
Set-StrictMode -Version 3
$ErrorActionPreference = 'Stop'

$script:Failures = 0
$script:Cases = 0
$script:HostExe = (Get-Process -Id $PID).Path
$script:RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$script:Helper = Join-Path (Join-Path $script:RepoRoot 'tools') 'smoke-candidate.ps1'
$script:Fixtures = Join-Path (Join-Path $script:RepoRoot 'tests') 'fixtures/smoke'
$script:Location = Get-Location

function Assert-True {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) { throw $Message }
}

function Assert-Equal {
    param($Expected, $Actual, [string]$Message)
    if ($Expected -cne $Actual) { throw ($Message + ': expected ' + $Expected + ', got ' + $Actual) }
}

function Test-Case {
    param([string]$Name, [scriptblock]$Body)
    $script:Cases++
    try {
        & $Body
        Write-Output ('PASS ' + $Name)
    } catch {
        $script:Failures++
        Write-Output ('FAIL ' + $Name + ': ' + $_.Exception.Message)
    }
}

function Get-TestCase {
    param([string]$Root, [string]$Name)
    $case = Join-Path $Root $Name
    [void][IO.Directory]::CreateDirectory($case)
    $archives = Join-Path $case 'archives'
    Copy-Item -LiteralPath (Join-Path $script:Fixtures 'archives') -Destination $archives -Recurse
    $local = Join-Path $case 'localappdata'
    Copy-Item -LiteralPath (Join-Path $script:Fixtures 'localappdata') -Destination $local -Recurse
    $homeDir = Join-Path $case 'home'
    Copy-Item -LiteralPath (Join-Path $script:Fixtures 'home') -Destination $homeDir -Recurse
    return @{
        Archives = $archives
        LocalAppData = $local
        Home = $homeDir
        Record = (Join-Path $case 'release-smoke.json')
    }
}

function Invoke-SmokeHelper {
    param([string]$Archives, [string]$Record, [string]$Product,
          [string]$LocalAppData, [string]$HomeDir, [string]$WorkDir = '')
    $oldLocal = $env:LOCALAPPDATA
    $oldHome = $env:HOME
    $oldDate = $env:HULL_SMOKE_DATE
    try {
        $env:LOCALAPPDATA = $LocalAppData
        $env:HOME = $HomeDir
        $env:HULL_SMOKE_DATE = '2026-12-29'
        $arguments = @('-NoProfile', '-File', $script:Helper, '-Archives', $Archives,
                       '-Operator', 'operator', '-HostDescription', 'smoke host',
                       '-Product', $Product, '-Record', $Record)
        if (-not [string]::IsNullOrEmpty($WorkDir)) {
            $arguments += @('-WorkDir', $WorkDir)
        }
        $output = (& $script:HostExe @arguments 2>&1 | Out-String)
        $code = $LASTEXITCODE
        return @{ Code = $code; Output = $output }
    } finally {
        $env:LOCALAPPDATA = $oldLocal
        $env:HOME = $oldHome
        $env:HULL_SMOKE_DATE = $oldDate
    }
}

function Get-BytesBase64 {
    param([string]$Path)
    return [Convert]::ToBase64String([IO.File]::ReadAllBytes($Path))
}

$work = Join-Path ([IO.Path]::GetTempPath()) ('hull-smoke-tests-' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($work)
try {
    Test-Case 'all products match the golden record' {
        $case = Get-TestCase $work 'all'
        $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'all' `
            -LocalAppData $case.LocalAppData -HomeDir $case.Home
        Assert-Equal 0 $result.Code ('exit status: ' + $result.Output)
        Assert-True ($result.Output -match 'hull-amber x86_64: setup=pass version=pass session=pass') 'amber summary'
        Assert-True ($result.Output -match 'hull-jade x86_64: setup=pass version=pass session=pass') 'jade summary'
        $expected = Join-Path (Join-Path $script:Fixtures 'golden') 'all-pass.json'
        Assert-Equal (Get-BytesBase64 $expected) (Get-BytesBase64 $case.Record) 'byte equality'
        Assert-True (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-amber/hull-amber.ps1')) 'amber installed'
        Assert-True (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-jade/hull-jade.ps1')) 'jade installed'
    }

    Test-Case 'one product selection matches the golden record' {
        $case = Get-TestCase $work 'one'
        $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'hull-amber' `
            -LocalAppData $case.LocalAppData -HomeDir $case.Home
        Assert-Equal 0 $result.Code ('exit status: ' + $result.Output)
        $expected = Join-Path (Join-Path $script:Fixtures 'golden') 'one-product.json'
        Assert-Equal (Get-BytesBase64 $expected) (Get-BytesBase64 $case.Record) 'byte equality'
        Assert-True (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-amber/hull-amber.ps1')) 'amber installed'
    }

    Test-Case 'earlier installation refreshed' {
        $case = Get-TestCase $work 'refresh'
        $managedDir = Join-Path $case.LocalAppData 'Programs/hull-amber'
        [void][IO.Directory]::CreateDirectory($managedDir)
        $oldManaged = @'
$ErrorActionPreference = 'Stop'
if ($args -contains '--hull-version') {
    Write-Output 'hull-amber 1.2.0'
    exit 0
}
exit 2
'@
        [IO.File]::WriteAllText((Join-Path $managedDir 'hull-amber.ps1'), $oldManaged, [Text.Encoding]::ASCII)
        $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'hull-amber' `
            -LocalAppData $case.LocalAppData -HomeDir $case.Home
        Assert-Equal 0 $result.Code ('exit status: ' + $result.Output)
        Assert-True ($result.Output -match 'hull-amber x86_64: setup=pass version=pass session=pass') 'amber refreshed'
        $expected = Join-Path (Join-Path $script:Fixtures 'golden') 'one-product.json'
        Assert-Equal (Get-BytesBase64 $expected) (Get-BytesBase64 $case.Record) 'byte equality'
        Assert-True (Test-Path -LiteralPath (Join-Path $managedDir 'hull-amber.ps1')) 'amber installed'
    }

    Test-Case 'stale selection runs only missing products' {
        $case = Get-TestCase $work 'stale'
        $expectedOne = Join-Path (Join-Path $script:Fixtures 'golden') 'one-product.json'
        Copy-Item -LiteralPath $expectedOne -Destination $case.Record
        $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'stale' `
            -LocalAppData $case.LocalAppData -HomeDir $case.Home
        Assert-Equal 0 $result.Code ('exit status: ' + $result.Output)
        $expectedAll = Join-Path (Join-Path $script:Fixtures 'golden') 'all-pass.json'
        Assert-Equal (Get-BytesBase64 $expectedAll) (Get-BytesBase64 $case.Record) 'byte equality'
        Assert-True ($result.Output -notmatch 'hull-amber x86_64:') 'hull-amber not rerun'
        Assert-True ($result.Output -match 'hull-jade x86_64:') 'hull-jade rerun'
        Assert-True (-not (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-amber'))) 'amber not installed'
        Assert-True (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-jade/hull-jade.ps1')) 'jade installed'
    }

    Test-Case 'failed version check is recorded' {
        $case = Get-TestCase $work 'version-fail'
        [IO.File]::WriteAllText((Join-Path $case.LocalAppData 'fail-version-hull-amber'), 'fail')
        $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'all' `
            -LocalAppData $case.LocalAppData -HomeDir $case.Home
        Assert-True ($result.Code -ne 0) 'exit nonzero'
        Assert-True ($result.Output -match 'hull-amber x86_64: setup=pass version=fail session=pass') 'failure summary'
        $expected = Join-Path (Join-Path $script:Fixtures 'golden') 'version-fail.json'
        Assert-Equal (Get-BytesBase64 $expected) (Get-BytesBase64 $case.Record) 'byte equality'
        Assert-True (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-amber/hull-amber.ps1')) 'amber installed'
        Assert-True (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs/hull-jade/hull-jade.ps1')) 'jade installed'
    }

    Test-Case 'checksum mismatch refuses before extraction' {
        $case = Get-TestCase $work 'checksum'
        $archive = Join-Path $case.Archives 'hull-amber-v1.3.0.zip'
        $stream = [IO.File]::Open($archive, [IO.FileMode]::Append)
        try { $stream.WriteByte(0) } finally { $stream.Dispose() }
        $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'all' `
            -LocalAppData $case.LocalAppData -HomeDir $case.Home
        Assert-True ($result.Code -ne 0) 'exit nonzero'
        Assert-True ($result.Output -match 'checksum mismatch: hull-amber-v1\.3\.0\.zip') 'archive named'
        Assert-True (-not (Test-Path -LiteralPath $case.Record)) 'record not written'
        Assert-True (-not (Test-Path -LiteralPath (Join-Path $case.LocalAppData 'Programs'))) 'nothing installed'
    }

    Test-Case 'custom work directory is created and cleaned of smoke subdirectories' {
        $case = Get-TestCase $work 'workdir'
        $customWork = Join-Path $work 'custom-workdir'
        $blockedTemp = Join-Path (Split-Path -Parent $case.Record) 'tmpdir-file'
        [IO.File]::WriteAllText($blockedTemp, 'not a directory', [Text.Encoding]::ASCII)
        $oldTmpDir = $env:TMPDIR
        try {
            $env:TMPDIR = $blockedTemp
            $result = Invoke-SmokeHelper -Archives $case.Archives -Record $case.Record -Product 'hull-amber' `
                -LocalAppData $case.LocalAppData -HomeDir $case.Home -WorkDir $customWork
        } finally {
            $env:TMPDIR = $oldTmpDir
        }
        Assert-Equal 0 $result.Code ('exit status: ' + $result.Output)
        $expected = Join-Path (Join-Path $script:Fixtures 'golden') 'one-product.json'
        Assert-Equal (Get-BytesBase64 $expected) (Get-BytesBase64 $case.Record) 'byte equality'
        Assert-True (Test-Path -LiteralPath $customWork -PathType Container) 'custom workdir exists'
        $leftovers = @(Get-ChildItem -LiteralPath $customWork -Filter 'hull-smoke-*')
        Assert-Equal 0 $leftovers.Count 'no leftover hull-smoke-* directory'
    }
} finally {
    Set-Location -LiteralPath $script:Location
    if (Test-Path -LiteralPath $work) {
        Remove-Item -LiteralPath $work -Recurse -Force
    }
}

Write-Output ('{0} cases, {1} failed' -f $script:Cases, $script:Failures)
if ($script:Failures -gt 0) { exit 1 }
exit 0
