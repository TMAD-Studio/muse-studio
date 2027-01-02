# Windows x64. Create the same optional runtimes in a new Muse Studio copy.
param([switch]$Cuda)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$rt=Join-Path $PSScriptRoot '.runtime'
$env:UV_CACHE_DIR=Join-Path $rt 'uv-cache'
$env:UV_PYTHON_INSTALL_DIR=Join-Path $rt 'python'
function Invoke-MuseUv {
    & uv @args
    if ($LASTEXITCODE -ne 0) { throw "uv failed with exit code $LASTEXITCODE" }
}
function Get-MuseArtifact($Url,$Name,$Hash) {
    $dest=Join-Path $rt $Name
    if (!(Test-Path -LiteralPath $dest)) {
        Invoke-WebRequest -Uri $Url -OutFile "$dest.download" -UseBasicParsing
        if ((Get-FileHash -LiteralPath "$dest.download").Hash -ne $Hash) {throw "Bad checksum for $Name"}
        Move-Item -LiteralPath "$dest.download" -Destination $dest
    }
    if ((Get-FileHash -LiteralPath $dest).Hash -ne $Hash) {throw "Check existing $Name"}
}
foreach ($name in 'tracking','comfy','shape') {
    $venv=Join-Path $rt $name
    $exe=Join-Path $venv 'Scripts/python.exe'
    if (!(Test-Path -LiteralPath $exe)) {
        Invoke-MuseUv venv $venv --python 3.12
    }
    Invoke-MuseUv pip install --python $exe --index https://download.pytorch.org/whl/cpu -r "requirements/$name.txt"
}
if ($Cuda) {
    Invoke-MuseUv pip install --python "$rt/comfy/Scripts/python.exe" --target "$rt/cuda" --no-deps --index-url https://download.pytorch.org/whl/cu128 torch==2.11.0+cu128 torchvision==0.26.0+cu128 torchaudio==2.11.0+cu128
}
Get-MuseArtifact 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task' 'face_landmarker.task' '64184E229B263107BC2B804C6625DB1341FF2BB731874B0BCC2FE6544E0BC9FF'
Get-MuseArtifact 'https://github.com/saturday06/VRM-Addon-for-Blender/releases/download/v4.10.8/VRM_Addon_for_Blender-4_10_8.zip' 'vrm.zip' '79FAC6E19B618A53636E2A1C9B29C7BA4CB2F23FD0E1A12E7D3CE76226056F45'
if (!(Test-Path "$rt/vrm/VRM_Addon_for_Blender-release")) {
    Expand-Archive -LiteralPath "$rt/vrm.zip" -DestinationPath "$rt/vrm"
}
