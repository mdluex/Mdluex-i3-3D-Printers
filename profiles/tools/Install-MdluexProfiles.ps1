<#
  Mdluex i3 - slicer profile installer

  Installs the "Mdluex" printer brand (profiles/vendor) into Orca-based slicers:
  Orca Slicer, Bambu Studio, Anycubic Slicer Next, Elegoo Slicer, Snapmaker Orca,
  QIDI Studio, Creality Print 6 and other forks of Orca Slicer / Bambu Studio.

  The brand brings its own printer picture, PEI bed model and logo bed texture,
  2 printers (Klipper / Marlin), 6 process profiles and the tuned PLA profile.

  Usage:   double-click profiles\install_slicer_profiles.bat
           (or)  powershell -ExecutionPolicy Bypass -File Install-MdluexProfiles.ps1 [-Uninstall] [-Targets all|1,2] [-DryRun]
#>
param(
    [switch]$Uninstall,
    [string]$Targets = '',
    [ValidateSet('', 'klipper', 'marlin', 'both')]
    [string]$Firmware = '',
    [switch]$DryRun,
    [switch]$NoPause
)

$ErrorActionPreference = 'Stop'
$VendorName = 'Mdluex'
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VendorRoot = Join-Path (Split-Path -Parent $ScriptDir) 'vendor'
$VendorSrc = Join-Path $VendorRoot 'orca'      # full Orca settings
$VendorBambu = Join-Path $VendorRoot 'bambu'   # settings Bambu Studio can read
$ModelName = 'Mdluex i3'
$PrusaBackup = Join-Path $env:APPDATA 'OrcaSlicer\mdluex_bed\Prusa MK3S_cover.original.png'

function Write-Title($t) { Write-Host ''; Write-Host $t -ForegroundColor Cyan }

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Exit-Script($code) {
    if (-not $NoPause) { Write-Host ''; Read-Host 'Press Enter to close' | Out-Null }
    exit $code
}

# ---- administrator rights: the slicers' own folders are in Program Files ------------
if (-not $DryRun -and -not (Test-Admin)) {
    Write-Host 'Asking for administrator rights (needed to add the printer brand to Program Files)...'
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$($MyInvocation.MyCommand.Path)`"")
    if ($Uninstall) { $argList += '-Uninstall' }
    if ($Targets) { $argList += @('-Targets', $Targets) }
    if ($Firmware) { $argList += @('-Firmware', $Firmware) }
    if ($NoPause) { $argList += '-NoPause' }
    try { Start-Process powershell -Verb RunAs -ArgumentList $argList | Out-Null }
    catch { Write-Host 'Administrator rights were refused. Nothing was installed.' -ForegroundColor Red; Exit-Script 1 }
    exit 0
}

if (-not (Test-Path (Join-Path $VendorSrc "$VendorName.json"))) {
    Write-Host "Vendor files not found in $VendorSrc" -ForegroundColor Red
    Write-Host 'Run profiles\tools\build_vendor.py first.'
    Exit-Script 1
}

# ---- detect slicers -------------------------------------------------------------------
function Get-InstallDirs {
    $keys = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
            'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
            'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    $found = @{}
    foreach ($e in (Get-ItemProperty $keys -ErrorAction SilentlyContinue)) {
        if (-not $e.DisplayName) { continue }
        $cands = @()
        if ($e.InstallLocation) { $cands += $e.InstallLocation.Trim('"') }
        foreach ($v in @($e.DisplayIcon, $e.UninstallString)) {
            if ($v) {
                $p = ($v -replace '^"([^"]+)".*$', '$1') -replace ',\d+$', ''
                if ($p -match '\.exe$') { $cands += (Split-Path -Parent $p) }
            }
        }
        foreach ($c in $cands) {
            if ($c -and (Test-Path (Join-Path $c 'resources\profiles'))) {
                $c = (Resolve-Path $c).Path.TrimEnd('\')
                if (-not $found.ContainsKey($c)) {
                    $found[$c] = [pscustomobject]@{ Name = ($e.DisplayName -replace '\s+v?\d[\d\.]*$', '' -replace 'version.*$', '').Trim(); Version = $e.DisplayVersion; Dir = $c }
                }
                break
            }
        }
    }
    return $found.Values
}

function Get-Kind($installDir) {
    $prof = Join-Path $installDir 'resources\profiles'
    $ext = @(Get-ChildItem -Path $prof -File -ErrorAction SilentlyContinue | ForEach-Object { $_.Extension.ToLower() })
    if ($ext -contains '.ini') { return 'prusa' }                                  # PrusaSlicer and its forks
    if (($ext -contains '.json') -or ($ext -contains '.opc')) { return 'orca' }    # Orca Slicer / Bambu Studio family
    return ''
}

function Find-DataDir($slicer) {
    $names = @(((Split-Path -Leaf $slicer.Dir) -replace '\s', ''), ($slicer.Name -replace '\s', ''))
    foreach ($n in $names) {
        $d = Join-Path $env:APPDATA $n
        if (Test-Path (Join-Path $d 'system')) { return $d }
    }
    # Creality Print keeps one data folder per version: %APPDATA%\Creality\Creality Print\<ver>
    $cp = Join-Path $env:APPDATA ('Creality\' + (Split-Path -Leaf $slicer.Dir))
    if (Test-Path $cp) {
        $v = Get-ChildItem $cp -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'system') } | Sort-Object Name -Descending | Select-Object -First 1
        if ($v) { return $v.FullName }
    }
    return $null
}

# Which settings and bed texture a slicer needs:
#  Values : Bambu Studio and its forks cannot read Orca-only setting values -> vendor\bambu
#  Texture: Orca and its forks map the bed texture onto the printable area; the others
#           (Bambu Studio, Anycubic Slicer Next, ...) stretch it over the whole bed model.
function Get-Family($installDir, $dataDir) {
    $names = @()
    foreach ($p in @($(if ($installDir) { Join-Path $installDir 'resources\profiles' }), $(if ($dataDir) { Join-Path $dataDir 'system' }))) {
        if ($p -and (Test-Path $p)) { $names += @(Get-ChildItem $p -ErrorAction SilentlyContinue | ForEach-Object { $_.BaseName }) }
    }
    $orcaLib = $names -contains 'OrcaFilamentLibrary'
    $bbl = $names -contains 'BBL'
    return [pscustomobject]@{
        # orca: Orca Slicer and its forks | bambu: Bambu Studio and its forks | compat: other Orca-based slicers
        Values  = $(if ($orcaLib) { 'orca' } elseif ($bbl) { 'bambu' } else { 'compat' })
        Texture = $(if ($orcaLib) { 'printable' } else { 'full_bed' })
    }
}

$slicers = @()
$prusaLike = @()
foreach ($s in (Get-InstallDirs | Sort-Object Name)) {
    $kind = Get-Kind $s.Dir
    if ($kind -eq 'orca') {
        $exe = Get-ChildItem $s.Dir -Filter '*.exe' | Where-Object { $_.Name -notmatch 'unins|uninstall|crash|update' } | Select-Object -First 1
        $s | Add-Member Exe ($(if ($exe) { $exe.Name } else { '' }))
        $s | Add-Member Data (Find-DataDir $s)
        $s | Add-Member Family (Get-Family $s.Dir $s.Data)
        $slicers += $s
    } elseif ($kind -eq 'prusa') { $prusaLike += $s }
}
# data folders of Orca-style slicers whose install folder was not found (portable installs)
$known = @($slicers | ForEach-Object { $_.Data } | Where-Object { $_ })
foreach ($d in (Get-ChildItem $env:APPDATA -Directory)) {
    if ((Test-Path (Join-Path $d.FullName 'system')) -and (Test-Path (Join-Path $d.FullName 'user')) -and ($known -notcontains $d.FullName)) {
        $ext = @(Get-ChildItem -Path (Join-Path $d.FullName 'system') -File -ErrorAction SilentlyContinue | ForEach-Object { $_.Extension.ToLower() })
        if (($ext -contains '.json') -or ($ext -contains '.opc')) {
            $slicers += [pscustomobject]@{ Name = $d.Name + ' (data folder only)'; Version = ''; Dir = $null; Exe = ''; Data = $d.FullName; Family = (Get-Family $null $d.FullName) }
        }
    }
}

function Test-Running($s) {
    if (-not $s.Exe) { return $false }
    return [bool](Get-Process -Name ([IO.Path]::GetFileNameWithoutExtension($s.Exe)) -ErrorAction SilentlyContinue)
}
function Test-Installed($s) {
    foreach ($p in @($(if ($s.Dir) { Join-Path $s.Dir 'resources\profiles' }), $(if ($s.Data) { Join-Path $s.Data 'system' }))) {
        if ($p -and (Test-Path (Join-Path $p "$VendorName.json"))) { return $true }
    }
    return $false
}

Write-Title 'Mdluex i3 - slicer profile installer'
if ($slicers.Count -eq 0) {
    Write-Host 'No Orca-based slicer was found (Orca Slicer, Bambu Studio, Anycubic Slicer Next, ...).' -ForegroundColor Yellow
    Exit-Script 1
}
for ($i = 0; $i -lt $slicers.Count; $i++) {
    $s = $slicers[$i]
    $state = @()
    if (Test-Installed $s) { $state += 'Mdluex installed' }
    if (Test-Running $s) { $state += 'RUNNING' }
    $ver = $(if ($s.Version) { " $($s.Version)" } else { '' })
    Write-Host ("  [{0}] {1}{2}  {3}" -f ($i + 1), $s.Name, $ver, ($(if ($state) { '(' + ($state -join ', ') + ')' } else { '' })))
}
foreach ($p in $prusaLike) {
    Write-Host ("  [-] {0} {1}  (not Orca-based: uses a different profile format, not supported)" -f $p.Name, $p.Version) -ForegroundColor DarkGray
}

# ---- choose ---------------------------------------------------------------------------
$action = $(if ($Uninstall) { 'remove' } else { 'install' })
if (-not $Targets) {
    Write-Host ''
    Write-Host "Type the numbers to $action the Mdluex printer in (example: 1,3), A for all, Q to quit."
    if (-not $Uninstall) { Write-Host 'Type U to remove the Mdluex printer instead.' }
    $Targets = Read-Host 'Choice'
}
$Targets = $Targets.Trim()
if ($Targets -match '^[Qq]$' -or $Targets -eq '') { Write-Host 'Nothing changed.'; Exit-Script 0 }
if ($Targets -match '^[Uu]$') {
    $action = 'remove'
    $Targets = Read-Host 'Numbers to remove the Mdluex printer from (A for all)'
}
if ($Targets -match '^[Aa]') { $chosen = $slicers }
else {
    $chosen = @()
    foreach ($n in ($Targets -split '[,\s]+' | Where-Object { $_ })) {
        $k = 0
        if ([int]::TryParse($n, [ref]$k) -and $k -ge 1 -and $k -le $slicers.Count) { $chosen += $slicers[$k - 1] }
        else { Write-Host "Ignoring '$n'" -ForegroundColor Yellow }
    }
}
if ($chosen.Count -eq 0) { Write-Host 'Nothing selected. Nothing changed.'; Exit-Script 0 }

# ---- which firmware: install only the printer(s) the user runs ------------------------
if ($action -eq 'install' -and -not $Firmware) {
    Write-Host ''
    Write-Host 'Which firmware does your Mdluex i3 run?  K = Klipper,  M = Marlin,  B = both'
    $f = (Read-Host 'Firmware').Trim().ToUpper()
    $Firmware = $(switch -Regex ($f) { '^K' { 'klipper' } '^M' { 'marlin' } '^B' { 'both' } default { '' } })
    if (-not $Firmware) { Write-Host 'Nothing changed.'; Exit-Script 0 }
}
$AllModels = @("$ModelName Klipper", "$ModelName Marlin")
$Models = @(switch ($Firmware) { 'klipper' { "$ModelName Klipper" } 'marlin' { "$ModelName Marlin" } default { $AllModels } })

# ---- install / remove -----------------------------------------------------------------
function Copy-Vendor($dest, $family) {
    $src = Join-Path $VendorRoot $family.Values
    $info = "$($family.Values) settings, $($family.Texture -replace '_', ' ') texture"
    if ($DryRun) { Write-Host "    would copy to $dest ($info)"; return }
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Remove-Vendor $dest $true
    Copy-Item (Join-Path $src "$VendorName.json") $dest -Force
    Copy-Item (Join-Path $src $VendorName) $dest -Recurse -Force
    $tex = Join-Path $dest "$VendorName\${ModelName}_texture.svg"
    $full = Join-Path $dest "$VendorName\${ModelName}_texture_full_bed.svg"
    if ($family.Texture -eq 'full_bed') { Copy-Item $full $tex -Force }
    Remove-Item $full -Force
    Remove-Item (Join-Path $dest "$VendorName\${ModelName}_preview_104.png") -Force
    Limit-Models $dest
    Write-Host "    copied to $dest ($info; $($Models -join ', '))"
}

# Keep only the printer model(s) for the chosen firmware.
function Limit-Models($dest) {
    $drop = @($AllModels | Where-Object { $Models -notcontains $_ })
    if ($drop.Count -eq 0) { return }
    $jp = Join-Path $dest "$VendorName.json"
    $j = Get-Content $jp -Raw -Encoding UTF8 | ConvertFrom-Json
    $j.machine_model_list = @($j.machine_model_list | Where-Object { $Models -contains $_.name })
    $j.machine_list = @($j.machine_list | Where-Object { $n = $_.name; @($Models | Where-Object { $n.StartsWith($_ + ' ') }).Count -gt 0 })
    [IO.File]::WriteAllText($jp, ($j | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding $false))
    foreach ($m in $drop) {
        foreach ($f in @("machine\$m.json", "${m}_cover.png")) {
            $p = Join-Path $dest "$VendorName\$f"
            if (Test-Path $p) { Remove-Item $p -Force }
        }
        # every nozzle size of that printer: "<model> 0.25 nozzle.json", "<model> 0.4 nozzle.json", ...
        Get-ChildItem (Join-Path $dest "$VendorName\machine") -Filter "$m * nozzle.json" | Remove-Item -Force
    }
}

# Bambu Studio shows printer pictures from resources\images\printer_preview_<model id>.png
function Set-PreviewImages($installDir) {
    $img = Join-Path $installDir 'resources\images'
    if (-not (Get-ChildItem $img -Filter 'printer_preview_*.png' -ErrorAction SilentlyContinue | Select-Object -First 1)) { return }
    if ($DryRun) { Write-Host ("    would " + $(if ($action -eq 'install') { 'add printer pictures to ' } else { 'remove printer pictures from ' }) + $img); return }
    Get-ChildItem $img -Filter "printer_preview_$VendorName-*.png" | Remove-Item -Force
    if ($action -ne 'install') { Write-Host "    printer pictures removed from $img"; return }
    $src = Join-Path $VendorRoot $s.Family.Values
    foreach ($m in $Models) {
        Copy-Item (Join-Path $src "$VendorName\${ModelName}_preview_104.png") (Join-Path $img ("printer_preview_" + ($m -replace ' ', '-') + ".png")) -Force
    }
    Write-Host "    printer pictures added to $img"
}
function Remove-Vendor($dest, $quiet) {
    $j = Join-Path $dest "$VendorName.json"
    $f = Join-Path $dest $VendorName
    if ($DryRun) { if (-not $quiet) { Write-Host "    would remove from $dest" }; return }
    if (-not (Test-Path $dest)) { return }
    $did = $false
    $opc = Join-Path $dest "$VendorName.opc"      # Orca 2.5 packs loaded brands into <name>.opc
    if (Test-Path $opc) { Remove-Item $opc -Force; $did = $true }
    if (Test-Path $j) { Remove-Item $j -Force; $did = $true }
    if (Test-Path $f) { Remove-Item $f -Recurse -Force; $did = $true }
    if ($did -and -not $quiet) { Write-Host "    removed from $dest" }
}

$failed = $false
foreach ($s in $chosen) {
    Write-Title "$($s.Name)"
    while (-not $DryRun -and (Test-Running $s)) {
        $r = Read-Host "  $($s.Name) is running. Close it, then press Enter (S to skip)"
        if ($r -match '^[Ss]') { break }
    }
    if (-not $DryRun -and (Test-Running $s)) { Write-Host '  skipped' -ForegroundColor Yellow; continue }
    try {
        $places = @()
        if ($s.Dir) { $places += (Join-Path $s.Dir 'resources\profiles') }   # printer list in "Add printer"
        if ($s.Data) { $places += (Join-Path $s.Data 'system') }             # what the slicer loads
        foreach ($p in $places) {
            if ($action -eq 'install') { Copy-Vendor $p $s.Family } else { Remove-Vendor $p $false }
        }
        if ($s.Dir) { Set-PreviewImages $s.Dir }
        # The Prusa MK3S picture was replaced in an older version of these profiles; the
        # Mdluex i3 now has its own picture, so put the original Prusa picture back.
        if ($action -eq 'install' -and $s.Dir -and (Test-Path $PrusaBackup)) {
            $cover = Join-Path $s.Dir 'resources\profiles\Prusa\Prusa MK3S_cover.png'
            if ((Test-Path $cover) -and ((Get-FileHash $cover).Hash -ne (Get-FileHash $PrusaBackup).Hash) -and
                ((Get-FileHash $cover).Hash -eq (Get-FileHash (Join-Path (Split-Path -Parent $ScriptDir) 'bed\Mdluex_i3_cover.png')).Hash)) {
                if ($DryRun) { Write-Host '    would restore the original Prusa MK3S picture' }
                else { Copy-Item $PrusaBackup $cover -Force; Write-Host '    original Prusa MK3S picture restored' }
            }
        }
    } catch {
        $failed = $true
        Write-Host "  ERROR: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Title 'Done'
if ($action -eq 'install') {
    Write-Host 'In each slicer:'
    Write-Host '  1. Open the printer list (printer name at the top left) and click the add / edit printers button.'
    Write-Host ('  2. Find the brand "Mdluex", tick "' + ($Models -join '" and "') + '" with the nozzles you use (0.25 / 0.4 / 0.6 / 0.8), confirm.')
    Write-Host ('  3. Pick "' + $Models[0] + ' 0.4 nozzle", process "0.20mm Speed @Mdluex i3"')
    Write-Host '     and filament "Mdluex PLA @Mdluex i3".'
}
if ($failed) { Exit-Script 1 } else { Exit-Script 0 }
