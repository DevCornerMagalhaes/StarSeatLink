param([switch]$ExerciseInstall)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
$assembly = [Reflection.Assembly]::LoadFile((Resolve-Path StarSeatLink-Setup.exe).Path)
$wizard = $assembly.GetType('Wizard')
$ui = [Activator]::CreateInstance($wizard)
$flags = [Reflection.BindingFlags]'NonPublic,Instance'
$window = $wizard.GetField('window',$flags).GetValue($ui)
$window.ShowActivated = $false
$window.ShowInTaskbar = $false
$window.Left = -20000
$window.WindowStartupLocation = 'Manual'
$window.Show()
try {
    foreach ($page in 'Welcome','Check','Preferences','Confirm','Done') {
        $params = @()
        if ($page -eq 'Done') { $params = @($false) }
        $wizard.GetMethod($page,$flags).Invoke($ui,$params)
        $window.FindName('Page').BeginAnimation([Windows.UIElement]::OpacityProperty,$null)
        $window.UpdateLayout()
        $image = New-Object Windows.Media.Imaging.RenderTargetBitmap(840,500,96,96,[Windows.Media.PixelFormats]::Pbgra32)
        $image.Render($window)
        $png = New-Object Windows.Media.Imaging.PngBitmapEncoder
        $png.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($image))
        $out = [IO.File]::Create("$PWD\build\$page.png")
        try { $png.Save($out) } finally { $out.Dispose() }
        if ($window.FindName('Page').DesiredSize.Height -gt 353) { throw "Overflow on $page" }
    }
} finally { $window.Close() }

$runtime = $assembly.GetType('WebRuntime')
if (!$runtime.GetMethod('Present').Invoke($null,$null)) { throw 'Expected WebView2 on test host' }
$trust = $runtime.GetMethod('Trusted',[Reflection.BindingFlags]'Static,NonPublic')
if ($trust.Invoke($null,@("$PWD\StarSeatLink-Setup.exe"))) { throw 'Accepted unsigned file' }
$msi = $assembly.GetManifestResourceStream('payload')
$hash = [Security.Cryptography.SHA256]::Create()
try {
    $digest = [BitConverter]::ToString($hash.ComputeHash($msi)).Replace('-','')
    if ($digest -ne (Get-FileHash build\SeatLink.msi).Hash) { throw 'Embedded MSI mismatch' }
} finally { $msi.Dispose(); $hash.Dispose() }
Write-Host 'Setup screens, runtime detection, signature rejection and payload verified.'
if (!$ExerciseInstall) { return }
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:SETUP_TEST_HOST -ne 'github-hosted') { throw 'Use a disposable GitHub runner.' }

$install = $assembly.GetType('Install')
$job = [Activator]::CreateInstance($install)
if ($job.Installed) { throw 'Expected clean runner' }
$job.Folder = Join-Path $env:RUNNER_TEMP 'Star Seat Link Test'
$job.Desktop = $true
$job.Startup = $true
$notify = [Action[string]]{ param($message) Write-Host $message }
$links = 'DesktopDirectory','Startup','Programs' | ForEach-Object {
    Join-Path ([Environment]::GetFolderPath($_)) 'Star Seat Link.lnk'
}
try {
    $job.Apply($false, $notify)
    $installed = [Activator]::CreateInstance($install)
    if (!$installed.Installed -or !$installed.Startup -or !$installed.Desktop) { throw 'Missing preferences' }
    foreach ($file in $links) { if (!(Test-Path -LiteralPath $file)) { throw "Missing $file" } }
    if ((Get-FileHash $installed.App).Hash -ne (Get-FileHash StarSeatLink.exe).Hash) { throw 'Installed payload mismatch' }
    Remove-Item -LiteralPath $installed.App
    $installed.Apply($false, $notify)
    if ((Get-FileHash $installed.App).Hash -ne (Get-FileHash StarSeatLink.exe).Hash) { throw 'Repair failed' }
} finally {
    $current = [Activator]::CreateInstance($install)
    if ($current.Installed) { $current.Apply($true, $notify) }
}
foreach ($file in @($job.App) + $links) { if (Test-Path -LiteralPath $file) { throw "Leftover $file" } }
Write-Host 'Install, repair and uninstall passed.'

# Use the same payload with an older package version to exercise major upgrades.
$env:DOTNET_ROLL_FORWARD = 'Major'
$old = [guid]::NewGuid().ToString('B').ToUpperInvariant()
.\build\wix\wix.exe build installer\Package.wxs -arch x64 -d Version=0.9.0 -d "Product=$old" -o build\Previous.msi
if ($LASTEXITCODE) { throw 'Could not build upgrade fixture' }
try {
    $result = $install.GetMethod('Run').Invoke($null,@("$env:WINDIR\System32\msiexec.exe",('/i "{0}\build\Previous.msi" INSTALLDIR="{1}" DESKTOPLINK=1 /qn /norestart' -f $PWD,$job.Folder)))
    if ($result) { throw "Fixture failed with code $result" }
    $previous = [Activator]::CreateInstance($install)
    if (!$previous.Older) { throw 'Upgrade not detected' }
    $previous.Apply($false, $notify)
    $updated = [Activator]::CreateInstance($install)
    if ($updated.Older -or !$updated.Desktop -or $updated.Startup -or $updated.Folder -ne $previous.Folder) { throw 'Upgrade preferences changed' }
} finally {
    $current = [Activator]::CreateInstance($install)
    if ($current.Installed) { $current.Apply($true, $notify) }
}
Write-Host 'Upgrade passed.'
