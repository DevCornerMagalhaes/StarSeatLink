# Sign a copy only. No certificate files, passwords or automatic certificate selection.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{40}$')][string]$Thumbprint,
    [ValidateSet('CurrentUser','LocalMachine')][string]$Store = 'CurrentUser',
    [ValidatePattern('^https?://')][string]$TimestampUrl = 'http://timestamp.digicert.com'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root 'StarSeatLink.exe'
$sdk = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
$tool = Get-ChildItem -Path "$sdk\*\x64\signtool.exe" -File | Sort-Object FullName -Descending | Select-Object -First 1
if (-not $tool) { throw 'Install SignTool with the Windows SDK.' }
$cert = Get-ChildItem -Path "Cert:\$Store\My" -CodeSigningCert |
    Where-Object { $_.Thumbprint -eq $Thumbprint -and $_.HasPrivateKey }
if (-not $cert) { throw 'No matching code signing certificate with a private key.' }
if ($cert.NotBefore -gt (Get-Date) -or $cert.NotAfter -le (Get-Date)) { throw 'Certificate is outside its validity period.' }
$folder = Join-Path $root ('build\signed-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $folder | Out-Null
$target = Join-Path $folder 'StarSeatLink.exe'
Copy-Item -LiteralPath $exe -Destination $target
$flags = @('/s', 'My', '/sha1', $Thumbprint, '/fd', 'SHA256', '/tr', $TimestampUrl, '/td', 'SHA256')
if ($Store -eq 'LocalMachine') { $flags += '/sm' }
& $tool.FullName sign @flags $target
if ($LASTEXITCODE -ne 0) { throw 'Signing failed. Do not distribute this copy.' }
& $tool.FullName verify /pa /all /tw $target
if ($LASTEXITCODE -ne 0) { throw 'Signature verification failed. Do not distribute this copy.' }
$signature = Get-AuthenticodeSignature -LiteralPath $target
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $Thumbprint -or -not $signature.TimeStamperCertificate) {
    throw 'No verified timestamped signature for the requested certificate.'
}
Get-FileHash -LiteralPath $target -Algorithm SHA256 | Format-List Path,Hash
