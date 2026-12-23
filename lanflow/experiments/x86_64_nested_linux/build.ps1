param(
    [string]$LanFlow = "",
    [string]$Clang = "clang",
    [ValidateSet("pure", "raw", "both")]
    [string]$Mode = "pure"
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location -LiteralPath $root

if (-not $LanFlow) {
    $candidates = @(
        (Join-Path $root "..\..\build\selfhost\lanflow-native.exe"),
        (Join-Path $root "..\..\build\direct\lanflow-native.exe"),
        "lanflow-native"
    )
    foreach ($cand in $candidates) {
        if ((Test-Path -LiteralPath $cand) -or (Get-Command $cand -ErrorAction SilentlyContinue)) {
            $LanFlow = $cand
            break
        }
    }
}
if (-not $LanFlow) {
    throw "Could not locate lanflow-native. Pass -LanFlow <path-to-lanflow-native.exe>."
}

New-Item -ItemType Directory -Force -Path (Join-Path $root "bin") | Out-Null

if ($Mode -eq "pure" -or $Mode -eq "both") {
    $machine = Get-Content -Raw -Encoding UTF8 "model/machine.lf"
    $execute = Get-Content -Raw -Encoding UTF8 "model/execute.lf"
    [io.file]::WriteAllText(
        (Join-Path $root "model/boot.lf"),
        ($machine + [char]10 + $execute),
        [Text.UTF8Encoding]::new($false)
    )
    & $LanFlow "model/boot.lf" build --clang $Clang --opt 3 -o "bin/boot.exe"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if ($Mode -eq "raw" -or $Mode -eq "both") {
    python -X utf8 -B "model/raw_variant.py"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $LanFlow "model/boot_raw.lf" build --clang $Clang --c-src "model/rawbuf.c" --opt 3 -o "bin/boot_raw.exe"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
