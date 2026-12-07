# Orbit Core PowerShell CLI launcher (inside the verified Universal Setup ZIP).
# Runs the same Python release-aware CLI as the persistent orbit.cmd launcher.
# No admin privileges, PATH editing, automatic download or host writes here.
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $OrbitArguments
)
$ErrorActionPreference = 'Stop'
$callerRoot = $PWD.ProviderPath
$packageRoot = [IO.Path]::GetFullPath($PSScriptRoot)
$systemDirectory = [Environment]::SystemDirectory
$originalPath = $env:Path

Add-Type -Namespace Orbit -Name CliPath -MemberDefinition '[System.Runtime.InteropServices.DllImport("kernel32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)] public static extern uint GetLongPathName(string path, System.Text.StringBuilder result, uint size);'

function Get-LongLocalPath([string] $value) {
    if ($value -notmatch '^[a-zA-Z]:[\\/]' -or $value.Substring(2).Contains(':')) { return }
    try {
        $path = [IO.Path]::GetFullPath($value)
        $root = [IO.Path]::GetPathRoot($path)
        $drive = [IO.DriveInfo]::new($root)
        if ($drive.DriveType -ne [IO.DriveType]::Fixed -or $drive.DriveFormat -ne 'NTFS') { return }
        $current = $root
        foreach ($part in $path.Substring($root.Length).Split('\', [StringSplitOptions]::RemoveEmptyEntries)) {
            if ($part.TrimEnd(' ', '.') -cne $part) { return }
            $current = [IO.Path]::Combine($current, $part)
            if ([IO.File]::GetAttributes($current) -band [IO.FileAttributes]::ReparsePoint) { return }
        }
        $buffer = [Text.StringBuilder]::new(32768)
        $length = [Orbit.CliPath]::GetLongPathName($path, $buffer, $buffer.Capacity)
        if ($length -gt 0 -and $length -lt $buffer.Capacity) { return $buffer.ToString() }
    } catch [System.ArgumentException], [System.IO.IOException], [System.UnauthorizedAccessException] { return }
}

$safePackageRoot = Get-LongLocalPath $packageRoot
if (!$safePackageRoot) {
    Write-Error 'Orbit CLI requires a local package directory without symlinks or junctions.'
    exit 1
}
$script = [IO.Path]::Combine($safePackageRoot, 'orbit_cli.py')
if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
    Write-Error 'This launcher must be run from the extracted official Orbit Universal Setup ZIP.'
    exit 1
}

$excludedRoots = @($safePackageRoot)
$safeCallerRoot = Get-LongLocalPath $callerRoot
if ($safeCallerRoot) { $excludedRoots += $safeCallerRoot }

function Test-ExcludedPath([string] $path) {
    foreach ($excluded in $excludedRoots) {
        $prefix = $excluded.TrimEnd('\')
        if ($path.TrimEnd('\').Equals($prefix, [StringComparison]::OrdinalIgnoreCase) -or
            $path.StartsWith($prefix + '\', [StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    return $false
}

$trustedPath = @(foreach ($directory in ($originalPath -split ';')) {
    $directory = Get-LongLocalPath ($directory.Trim().Trim('"'))
    if ($directory -and [IO.Directory]::Exists($directory) -and !(Test-ExcludedPath $directory)) { $directory }
})

function Test-OrbitPython([string] $candidate) {
    $python = Get-LongLocalPath $candidate
    if (!$python -or $python -match '[\\/]WindowsApps[\\/]' -or
        [IO.Path]::GetExtension($python) -ine '.exe' -or ![IO.File]::Exists($python)) { return }
    if (Test-ExcludedPath $python) { return }
    $probe = 'import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)'
    try {
        $start = [Diagnostics.ProcessStartInfo]::new($python, ('-I -c "' + $probe + '"'))
        $start.WorkingDirectory = $systemDirectory
        $start.UseShellExecute = $false
        $start.CreateNoWindow = $true
        $start.RedirectStandardInput = $true
        $start.RedirectStandardOutput = $true
        $start.RedirectStandardError = $true
        $start.EnvironmentVariables['PATH'] = $systemDirectory
        $child = [Diagnostics.Process]::Start($start)
        try {
            $child.StandardInput.Close()
            $child.BeginOutputReadLine()
            $child.BeginErrorReadLine()
            if (!$child.WaitForExit(5000)) { $child.Kill(); return }
            if ($child.ExitCode -eq 0) { return $python }
        } finally { $child.Dispose() }
    } catch [System.ComponentModel.Win32Exception], [System.InvalidOperationException] { return }
}

function Get-RegisteredPythons {
    foreach ($hive in 'CurrentUser', 'LocalMachine') {
        foreach ($view in 'Registry64', 'Registry32') {
            $base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($hive, $view)
            try {
                $core = $base.OpenSubKey('Software\Python\PythonCore')
                if (!$core) { continue }
                try {
                    foreach ($version in '3.12', '3.13', '3.11', '3.10') {
                        foreach ($tag in @($version, "${version}-64", "${version}-32", "${version}-arm64")) {
                            $record = $core.OpenSubKey("$tag\InstallPath")
                            if (!$record) { continue }
                            try {
                                $exe = $record.GetValue('ExecutablePath')
                                $install = $record.GetValue('')
                                if ($exe -is [string] -and $exe) { $exe }
                                elseif ($install -is [string] -and $install) { [IO.Path]::Combine($install, 'python.exe') }
                            } finally { $record.Dispose() }
                        }
                    }
                } finally { $core.Dispose() }
            } finally { $base.Dispose() }
        }
    }
}

$python = $null
if ($env:ORBIT_PYTHON) {
    $python = Test-OrbitPython $env:ORBIT_PYTHON
    if (!$python) {
        Write-Error 'ORBIT_PYTHON must name a working, absolute Python 3.10-3.13 executable outside the workspace and WindowsApps.'
        exit 1
    }
} else {
    foreach ($directory in $trustedPath) {
        foreach ($name in 'python.exe', 'python3.exe') {
            try { $candidate = [IO.Path]::Combine($directory, $name) }
            catch [System.ArgumentException] { continue }
            $python = Test-OrbitPython $candidate
            if ($python) { break }
        }
        if ($python) { break }
    }
    if (!$python) {
        foreach ($candidate in (Get-RegisteredPythons)) {
            $python = Test-OrbitPython $candidate
            if ($python) { break }
        }
    }
}

if (!$python) {
    Write-Error 'Python 3.10-3.13 is required; no compatible interpreter was found outside the Microsoft Store WindowsApps alias. Install Python from python.org (3.12 recommended) or set ORBIT_PYTHON.'
    exit 1
}

& $python -E -s $script @OrbitArguments
exit $LASTEXITCODE
