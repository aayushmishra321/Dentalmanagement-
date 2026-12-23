param([switch]$DatabaseOnly)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$postgres = 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe'
$database = Join-Path $PSScriptRoot '.local-postgres'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $postgres)) { throw 'PostgreSQL 18 is not installed at the expected location.' }
if (-not (Test-Path -LiteralPath (Join-Path $database 'PG_VERSION'))) { throw 'The local PostgreSQL database has not been initialized.' }
if (-not (Test-Path -LiteralPath $python)) { throw 'The project virtual environment is missing.' }
& (Join-Path (Split-Path $postgres) 'pg_isready.exe') -h 127.0.0.1 -p 55433 -U dental -d dental *> $null
if ($LASTEXITCODE -ne 0) {
    & $postgres -D $database -l (Join-Path $database 'server.log') -o '-h 127.0.0.1 -p 55433' start -w
    if ($LASTEXITCODE -ne 0) { throw 'Unable to start local PostgreSQL.' }
}
& $python manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) { throw 'Django migrations failed.' }
if ($DatabaseOnly) {
    Write-Output 'Local PostgreSQL is ready on port 55433.'
    return
}
& $python manage.py runserver 127.0.0.1:8000
