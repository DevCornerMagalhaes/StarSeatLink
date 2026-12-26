$ErrorActionPreference = 'Stop'
Push-Location "$PSScriptRoot\.."
$oldRoll = $env:DOTNET_ROLL_FORWARD
try {
    $info = (Get-Item StarSeatLink.exe).VersionInfo
    $patch = $info.FileBuildPart * 100 + $info.FilePrivatePart
    if ($info.FilePrivatePart -ge 100 -or $patch -gt 65535) { throw 'Version exceeds MSI limits' }
    $version = "$($info.FileMajorPart).$($info.FileMinorPart).$patch"
    $product = [guid]::NewGuid().ToString('B').ToUpperInvariant()
    New-Item -ItemType Directory -Force build | Out-Null
    if (!(Test-Path build\wix\wix.exe)) {
        dotnet tool install wix --tool-path build\wix --version 4.0.6
        if ($LASTEXITCODE) { throw 'WiX tool installation failed' }
    }
    $env:DOTNET_ROLL_FORWARD = 'Major'
    .\build\wix\wix.exe build installer\Package.wxs -arch x64 -d "Version=$version" -d "Product=$product" -o build\SeatLink.msi
    if ($LASTEXITCODE) { throw 'MSI build failed' }
    .\.venv\Scripts\python.exe installer\art.py
    if ($LASTEXITCODE) { throw 'Artwork render failed' }
    @"
using System.Reflection;
[assembly: AssemblyTitle("Star Seat Link Setup")]
[assembly: AssemblyProduct("Star Seat Link")]
[assembly: AssemblyVersion("$version.0")]
[assembly: AssemblyInformationalVersion("$($info.ProductVersion)")]
internal static class Build {
    public const string Product = "$product";
    public const string Version = "$version";
    public const string Label = "$($info.ProductVersion)";
}
"@ | Set-Content build\SetupVersion.cs -Encoding ASCII
    $fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
    $refs = 'PresentationFramework','PresentationCore','WindowsBase' | ForEach-Object { "/r:$fx\WPF\$_.dll" }
    $sources = (Get-ChildItem installer\*.cs).FullName
    $options = @('/nologo','/platform:x64','/optimize+','/codepage:65001','/r:System.Xaml.dll','/r:System.Windows.Forms.dll',
        '/win32icon:SeatLink\web\icon.ico','/resource:build\SeatLink.msi,payload','/resource:build\sticks.png,art',
        '/resource:installer\Setup.xaml,ui','/resource:SeatLink\web\icon.ico,icon','build\SetupVersion.cs')
    & "$fx\csc.exe" /target:winexe /out:StarSeatLink-Setup.exe @refs @options @sources
    if ($LASTEXITCODE) { throw 'Setup compilation failed' }
    Get-FileHash StarSeatLink.exe,StarSeatLink-Setup.exe | ForEach-Object { "$($_.Hash.ToLowerInvariant())  $(Split-Path $_.Path -Leaf)" } | Set-Content build\SHA256SUMS.txt -Encoding ASCII
    Get-Content build\SHA256SUMS.txt
} finally {
    $env:DOTNET_ROLL_FORWARD = $oldRoll
    Pop-Location
}
