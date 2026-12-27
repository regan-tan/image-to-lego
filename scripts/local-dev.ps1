param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('setup', 'start', 'status', 'stop', 'verify')]
    [string] $Action
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$state = Join-Path $root '.local-dev'
$compose = Join-Path $PSScriptRoot 'local-dev/compose.yaml'
$localEnvironment = Join-Path $state 'runtime.env'
$cliVersion = '2.122.1'
$cli = Join-Path $state 'cli/node_modules/.bin/supabase.cmd'
$frontend = Join-Path $root 'frontend'
$frontendState = Join-Path $state 'vite-process.json'
$frontendUrl = 'http://127.0.0.1:5173'

function Invoke-Checked {
    $Program = $args[0]
    $Arguments = @($args | Select-Object -Skip 1)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program failed (exit $LASTEXITCODE)."
    }
}

function Invoke-Compose {
    Invoke-Checked docker.exe --context desktop-linux compose --env-file $localEnvironment -f $compose @args
}

function Invoke-LocalPython {
    Invoke-Checked uv.exe run --offline --locked --no-sync --directory (Join-Path $root 'backend') -m app.local_dev.tools @args
}


function Get-LocalFrontend {
    if (-not (Test-Path -LiteralPath $frontendState)) { return }
    $record = Get-Content -LiteralPath $frontendState -Raw | ConvertFrom-Json
    $running = Get-Process -Id $record.processId -ErrorAction SilentlyContinue
    if ($running -and $running.ProcessName -eq 'node' -and
        $running.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.started) {
        return $running
    }
}

function Stop-LocalFrontend {
    $running = Get-LocalFrontend
    if ($running) {
        Stop-Process -Id $running.Id
        if (-not $running.WaitForExit(5000)) { throw 'The local Vite process did not stop.' }
    }
    if (Test-Path -LiteralPath $frontendState) { Remove-Item -LiteralPath $frontendState }
}

function Wait-LocalFrontend {
    $lastProbeFailure = ''
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        if (-not (Get-LocalFrontend)) { throw 'Local Vite exited. Check .local-dev/vite.stderr.log.' }
        try {
            $response = Invoke-WebRequest -Uri $frontendUrl -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200 -and $response.Headers['X-Image-To-Lego-Local'] -eq '1') {
                return
            }
        } catch {
            $lastProbeFailure = $_.Exception.Message
        }
        Start-Sleep -Seconds 1
    }
    throw "Local Vite did not become ready. $lastProbeFailure Check .local-dev/vite.stderr.log."
}

function Start-LocalFrontend {
    if (-not (Get-LocalFrontend)) {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, ([uri]$frontendUrl).Port)
        try {
            $listener.Start()
        } catch [Net.Sockets.SocketException] {
            throw "Port 5173 is unavailable. Close the process using it before starting local Vite."
        } finally {
            $listener.Stop()
        }
        $node = (Get-Command node.exe).Source
        $vite = Join-Path $frontend 'node_modules/vite/bin/vite.js'
        if (-not (Test-Path -LiteralPath $vite)) { throw 'Run local-dev setup to install frontend dependencies.' }
        $running = Start-Process -FilePath $node -WorkingDirectory $frontend -WindowStyle Hidden -PassThru `
            -ArgumentList 'node_modules/vite/bin/vite.js --config vite.local.config.ts --mode isolated' `
            -RedirectStandardOutput (Join-Path $state 'vite.stdout.log') `
            -RedirectStandardError (Join-Path $state 'vite.stderr.log')
        @{
            processId = $running.Id
            started = $running.StartTime.ToUniversalTime().Ticks.ToString()
        } | ConvertTo-Json | Set-Content -LiteralPath $frontendState -Encoding ascii
    }
    try {
        Wait-LocalFrontend
    } catch {
        Stop-LocalFrontend
        throw
    }
    Write-Host "Local application ready at $frontendUrl"
}

Push-Location $root
try {
    $overrides = Get-ChildItem Env: | Where-Object Name -Match '^(ITL_|COMPOSE_|DOCKER_HOST$|DOCKER_CONTEXT$)'
    if ($overrides) {
        throw 'Remove ITL_, COMPOSE_, DOCKER_HOST or DOCKER_CONTEXT overrides from this shell.'
    }
    $endpoint = & docker.exe context inspect desktop-linux --format '{{.Endpoints.docker.Host}}' 2>$null
    if ($LASTEXITCODE -ne 0 -or $endpoint -ne 'npipe:////./pipe/dockerDesktopLinuxEngine') {
        throw 'The desktop-linux context must use the local Docker Desktop Linux named pipe.'
    }
    $engine = & docker.exe --context desktop-linux info --format '{{.OSType}}' 2>$null
    if ($LASTEXITCODE -ne 0 -or $engine -ne 'linux') {
        throw 'Docker Desktop Linux engine is unavailable. Start Docker Desktop and run from a shell with Docker pipe access.'
    }
    Invoke-Checked docker.exe compose version --short
    if ($Action -eq 'setup') {
        $wsl = (& wsl.exe --list --verbose | Out-String) -replace '\x00', ''
        if ($LASTEXITCODE -ne 0 -or $wsl -notmatch '(?m)^[^\r\n]*\bdocker-desktop[ \t]+[^\r\n]+[ \t]+2[ \t\r]*$') {
            throw 'Docker Desktop must be running on WSL 2. Check wsl --list --verbose from your normal Windows shell.'
        }
        New-Item -ItemType Directory -Force $state | Out-Null
        Invoke-Checked uv.exe sync --locked --project backend
        Invoke-Checked npm.cmd --prefix $frontend ci
        Invoke-LocalPython credentials
        $env:SUPABASE_TELEMETRY_DISABLED = '1'
        Invoke-Checked npm.cmd install --prefix (Join-Path $state 'cli') --no-save --no-package-lock "supabase@$cliVersion"
        Invoke-Compose pull db auth blob gateway
        Invoke-Compose build api
        Write-Host 'Setup complete. Start runs from cached images and locked dependencies.'
        exit 0
    }

    if (-not (Test-Path -LiteralPath $localEnvironment)) {
        throw 'Run scripts\local-dev.cmd setup first.'
    }
    switch ($Action) {
        'start' {
            Invoke-Compose up --detach --no-build --pull never --wait db blob gateway
            Invoke-LocalPython provision $cli
            Invoke-Compose up --detach --no-build --pull never auth
            Invoke-LocalPython ready auth
            Invoke-Compose up --detach --no-build --pull never api
            Invoke-LocalPython ready api
            Invoke-Compose up --detach --no-build --pull never conversion-worker dispatcher
            Start-LocalFrontend
        }
        'status' {
            Invoke-Compose ps -a
            $running = Get-LocalFrontend
            if ($running) {
                Write-Host "Local Vite running at $frontendUrl (PID $($running.Id))."
            } else {
                Write-Host 'Local Vite stopped.'
            }
        }
        'stop' {
            Stop-LocalFrontend
            Invoke-Compose stop dispatcher conversion-worker
            Invoke-Compose stop
        }
        'verify' {
            Wait-LocalFrontend
            Invoke-LocalPython verify
            $network = & docker.exe --context desktop-linux network inspect image-to-lego-local-m1_default --format '{{.Internal}}'
            if ($LASTEXITCODE -ne 0 -or $network -ne 'true') {
                throw 'The dedicated runtime network is not internal.'
            }
            foreach ($service in @('db', 'auth', 'blob', 'gateway', 'api', 'conversion-worker', 'dispatcher')) {
                $routes = Invoke-Compose exec -T $service cat /proc/net/route
                if ($routes -match '^\S+\s+00000000\s') {
                    throw "Local $service has an IPv4 default route."
                }
            }
            Write-Host 'All dedicated services have no IPv4 default route.'
            Invoke-Compose exec -T api /app/.venv/bin/python -m app.local_dev.tools egress
            foreach ($service in @('conversion-worker', 'dispatcher')) {
                Invoke-Compose exec -T $service /app/.venv/bin/python -m app.local_dev.tools isolation
            }
        }
    }
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
} finally {
    Pop-Location
}
