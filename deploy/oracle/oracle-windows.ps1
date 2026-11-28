param(
    [string]$KeyPath = (Join-Path $env:USERPROFILE 'Downloads\ssh-key-2026-11-26.key'),
    [ValidateSet('Check', 'Install', 'Upgrade', 'Tunnel')]
    [string]$Mode = 'Check',
    [string]$ApprovedBundle,
    [string]$CertificatePath,
    [switch]$FreeQuotaChecked
)
$ErrorActionPreference = 'Stop'
$target = 'ubuntu@152.70.62.56'
$key = (Resolve-Path -LiteralPath $KeyPath).Path
$folder = Join-Path ([IO.Path]::GetTempPath()) ('aisirket-ssh-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $folder | Out-Null
$pushed = $false
try {
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
    $acl = Get-Acl -LiteralPath $folder
    $acl.SetAccessRuleProtection($true, $false)
    $rule = [Security.AccessControl.FileSystemAccessRule]::new(
        $sid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
    $acl.SetAccessRule($rule)
    Set-Acl -LiteralPath $folder -AclObject $acl
    Copy-Item -LiteralPath $key -Destination (Join-Path $folder 'identity')
    $known = '152.70.62.56 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAAme2dkza+ZCqYSKgBLn3D6r4MR8Fvv3T0PINzntFy2'
    [IO.File]::WriteAllText((Join-Path $folder 'known_hosts'), $known + [char]10, [Text.Encoding]::ASCII)
    $bootstrap = Join-Path $folder 'bootstrap.sh'
    $script = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'oracle-windows-bootstrap.sh')).Replace([string][char]13, '')
    [IO.File]::WriteAllText($bootstrap, $script, [Text.UTF8Encoding]::new($false))
    Push-Location -LiteralPath $folder
    $pushed = $true
    $fingerprint = & ssh-keygen.exe -E sha256 -lf known_hosts
    if ($LASTEXITCODE -ne 0 -or $fingerprint -notmatch 'SHA256:RTrudftJ3xnbGdZsBAnRs8JDB1JS\+sAcvn2M\+sH3I\+U\s') {
        throw 'Sabit host anahtarı parmak iziyle eşleşmedi.'
    }
    $sshOptions = @('-F', 'NUL', '-i', 'identity', '-o', 'StrictHostKeyChecking=yes',
        '-o', 'UserKnownHostsFile=known_hosts', '-o', 'GlobalKnownHostsFile=NUL',
        '-o', 'HostKeyAlgorithms=ssh-ed25519', '-o', 'IdentitiesOnly=yes',
        '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', '-o', 'ConnectionAttempts=3',
        '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3')
    # Send the UTF-8 script without PowerShell pipeline CRLF or character conversion.
    $sshLine = ($sshOptions -join ' ') + " $target"
    function Invoke-Bootstrap([string]$RemoteCommand) {
        $arguments = $sshLine + ' "' + $RemoteCommand + '"'
        $result = Start-Process -FilePath 'ssh.exe' -ArgumentList $arguments -WorkingDirectory $folder -NoNewWindow -Wait -PassThru -RedirectStandardInput $bootstrap
        if ($result.ExitCode -ne 0) { throw "Sunucu denetimi/kurulumu durdu. SSH kodu: $($result.ExitCode)" }
    }
    if ($Mode -eq 'Check') {
        Invoke-Bootstrap 'bash -s -- check'
    } elseif ($Mode -eq 'Tunnel') {
        if ($CertificatePath) {
            if (Test-Path -LiteralPath $CertificatePath) { throw 'Sertifika hedefi zaten var.' }
            & scp.exe @sshOptions "${target}:/etc/aisirket/tunnel.pem" $CertificatePath
            if ($LASTEXITCODE -ne 0) { throw 'Genel TLS sertifikası alınamadı.' }
        }
        Write-Host 'Tünel: https://localhost:8443/health'
        & ssh.exe @sshOptions -o ExitOnForwardFailure=yes -N -L '127.0.0.1:8443:127.0.0.1:8443' $target
        if ($LASTEXITCODE -ne 0) { throw 'SSH tüneli kapanma hatası.' }
    } else {
        if (-not $FreeQuotaChecked -or -not $ApprovedBundle) {
            throw 'Onaylı paket ve Oracle ücretsiz kota teyidi gerekli.'
        }
        $bundle = (Resolve-Path -LiteralPath $ApprovedBundle).Path
        $commit = [IO.File]::ReadAllText((Join-Path $bundle 'COMMIT')).Trim()
        if ($commit -cnotmatch '^[a-f0-9]{40}$') { throw 'Paket COMMIT biçimi geçersiz.' }
        Invoke-Bootstrap "bash -s -- install-check $commit FREE_QUOTA_CHECKED"
        $folderName = ".aisirket-release-$commit"
        & ssh.exe @sshOptions $target "umask 077; mkdir -p -- $folderName"
        if ($LASTEXITCODE -ne 0) { throw 'Paket dizini hazırlanamadı.' }
        $files = @('COMMIT', 'SHA256SUMS', 'image.tar.gz') | ForEach-Object { Join-Path $bundle $_ }
        & scp.exe @sshOptions @files "${target}:$folderName/"
        if ($LASTEXITCODE -ne 0) { throw 'Paket aktarımı başarısız.' }
        $operation = $Mode.ToLowerInvariant()
        Invoke-Bootstrap "bash -s -- $operation $commit FREE_QUOTA_CHECKED"
    }
} finally {
    if ($pushed) { Pop-Location }
    Remove-Item -LiteralPath $folder -Recurse -Force
}
