# Prepara los iPhone de prueba de OMBRAK. Se corre UNA vez: powershell -ExecutionPolicy Bypass -File .\empezar.ps1
# Las claves se pegan aquí, ocultas, y van directo a GitHub. No lanza ninguna prueba.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
function Stop-Paso($t) { Write-Host $t -ForegroundColor Red; exit 1 }

Write-Host "`n1 de 4 · Programa de GitHub" -ForegroundColor Cyan
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  winget install --id GitHub.cli --exact --source winget
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
  if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { Stop-Paso "Cierra esta ventana, abre otra y corre el script de nuevo." }
}
gh auth status --hostname github.com *> $null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Se abrirá GitHub en tu navegador para que entres."
  gh auth login --hostname github.com --git-protocol https --web --scopes workflow
  if ($LASTEXITCODE -ne 0) { Stop-Paso "No se pudo entrar a GitHub." }
}

Write-Host "`n2 de 4 · Repositorio público de pruebas" -ForegroundColor Cyan
$origen = git remote
if ($origen -notcontains "origin") {
  do { $r = (Read-Host "Se creará 'ombrak-probadores', PÚBLICO y sin tu código. Escribe SI para crearlo, o NO para salir").Trim() } while (-not $r)
  if ($r -notin @("SI", "si", "Si", "sí", "Sí", "SÍ")) { Stop-Paso "No se creó nada." }
  gh repo create ombrak-probadores --public --source . --remote origin --push
  if ($LASTEXITCODE -ne 0) { Stop-Paso "No se pudo crear." }
}

Write-Host "`n3 de 4 · Permiso para leer OMBRAK" -ForegroundColor Cyan
$secretos = (gh secret list --json name -q ".[].name") -split "`n"
if ($secretos -notcontains "SOURCE_REPO_TOKEN") {
  Write-Host "En la página que se abre:"
  Write-Host "  - Repository access: 'Only select repositories' y elige SOLO ombrak-finanzas"
  Write-Host "  - Permissions: Contents en 'Read-only'. Nada más."
  Write-Host "  - Botón verde de abajo, y copia la clave."
  Start-Process "https://github.com/settings/personal-access-tokens/new?name=ombrak-probadores&description=Solo+lectura+para+las+pruebas&expires_in=30&contents=read"
  gh secret set SOURCE_REPO_TOKEN
  if ($LASTEXITCODE -ne 0) { Stop-Paso "No se guardó la clave." }
}

Write-Host "`n4 de 4 · Tu plan de Claude" -ForegroundColor Cyan
Write-Host "Abre OTRA ventana de PowerShell, escribe:  claude setup-token  y copia lo que te dé."
Write-Host "Aquí abajo elige 1 y pégalo."
& "$PSScriptRoot\setup.ps1"
Write-Host "`nListo. No se lanzó ninguna prueba: vuelve con Claude y dile 'ya quedó'." -ForegroundColor Green
