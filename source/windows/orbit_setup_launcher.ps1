# Windows setup launcher. No py.exe, where.exe, or PATH command shims.
param([switch] $CheckPython)
$ErrorActionPreference = 'Stop'
$callerRoot = $PWD.ProviderPath
$packageRoot = [IO.Path]::GetFullPath([IO.Path]::Combine($PSScriptRoot, '..\..'))
$systemDirectory = [Environment]::SystemDirectory
$originalPath = $env:Path
Set-Location -LiteralPath $systemDirectory
[Environment]::CurrentDirectory = $systemDirectory
$env:Path = $systemDirectory
$env:PSModulePath = [IO.Path]::Combine($PSHOME, 'Modules')

Add-Type -Namespace Orbit -Name SetupPath -MemberDefinition '[System.Runtime.InteropServices.DllImport("kernel32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)] public static extern uint GetLongPathName(string path, System.Text.StringBuilder result, uint size);'

function Get-LongLocalPath([string] $value) {
    if ($value -notmatch '^[a-zA-Z]:[\\/]' -or $value.Substring(2).Contains(':')) { return }
    try {
        $path = [IO.Path]::GetFullPath($value)
        $root = [IO.Path]::GetPathRoot($path)
        if ([IO.DriveInfo]::new($root).DriveType -ne [IO.DriveType]::Fixed) { return }
        $current = $root
        foreach ($part in $path.Substring($root.Length).Split('\', [StringSplitOptions]::RemoveEmptyEntries)) {
            if ($part.TrimEnd(' ', '.') -cne $part) { return }
            $current = [IO.Path]::Combine($current, $part)
            if ([IO.File]::GetAttributes($current) -band [IO.FileAttributes]::ReparsePoint) { return }
        }
        $buffer = [Text.StringBuilder]::new(32768)
        $length = [Orbit.SetupPath]::GetLongPathName($path, $buffer, $buffer.Capacity)
        if ($length -gt 0 -and $length -lt $buffer.Capacity) { return $buffer.ToString() }
    } catch [System.ArgumentException], [System.IO.IOException], [System.UnauthorizedAccessException] { return }
}

$excludedRoots = @((Get-LongLocalPath $callerRoot), (Get-LongLocalPath $packageRoot))
if (!$excludedRoots[0] -or !$excludedRoots[1]) {
    throw 'Orbit Setup requires a local directory without symlinks or junctions.'
}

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

function Test-SetupPython([string] $candidate) {
    $python = Get-LongLocalPath $candidate
    if (!$python -or $python -match '[\\/]WindowsApps[\\/]' -or
        [IO.Path]::GetExtension($python) -ine '.exe' -or ![IO.File]::Exists($python)) { return }
    if (Test-ExcludedPath $python) { return }
    # Probe from a fixed cwd with a minimal PATH and no ambient Python config.
    $probe = 'import sys, tkinter; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)'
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
    # Read both PEP 514 registry views. Never execute a registry command line.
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
    $python = Test-SetupPython $env:ORBIT_PYTHON
    if (!$python) { throw 'ORBIT_PYTHON must name a working, absolute Python 3.10-3.13 executable outside the workspace, with Tkinter.' }
} else {
    foreach ($directory in $trustedPath) {
        foreach ($name in 'python.exe', 'python3.exe') {
            try { $candidate = [IO.Path]::Combine($directory, $name) }
            catch [System.ArgumentException] { continue }
            $python = Test-SetupPython $candidate
            if ($python) { break }
        }
        if ($python) { break }
    }
    if (!$python) {
        foreach ($candidate in (Get-RegisteredPythons)) {
            $python = Test-SetupPython $candidate
            if ($python) { break }
        }
    }
}
if (!$python) { throw 'Orbit Setup requires Python 3.10-3.13 with Tkinter. No compatible interpreter was found. Install Python from python.org (3.12 recommended).' }
if ($CheckPython) { $python; exit 0 }

# The checksum-verified package supplies the script and its sibling modules.
$env:Path = (@($systemDirectory) + $trustedPath) -join ';'
& $python -E -s ([IO.Path]::Combine($packageRoot, 'orbit_setup.py')) --gui
exit $LASTEXITCODE
