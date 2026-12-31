# Carica il progetto su GitHub e prepara il PC a leggere GAIA ogni ora
$ErrorActionPreference = "Stop"
$qui = $PSScriptRoot
$progetto = Split-Path $qui -Parent
$repo = "https://github.com/danieledima2/rendiconto-gaia.git"
function Controlla($cosa) { if ($LASTEXITCODE -ne 0) { throw "Passaggio non riuscito: $cosa" } }
function Presente($nome) { [bool](Get-Command $nome -ErrorAction SilentlyContinue) }
function AggiornaPath { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") }

function CaricaProgetto {
    Write-Host "`n[2/5] Carico il progetto su GitHub. Se si apre una finestra, accedi con il tuo account GitHub."
    $copia = Join-Path $env:TEMP ("rendiconto-" + [Guid]::NewGuid().ToString("N"))
    git clone -q --depth 1 --branch main $repo $copia; Controlla "lettura da GitHub"
    # nome, patch, credenziali e ambiente restano solo su questo PC
    robocopy $progetto $copia /E /XD (Join-Path $qui "profilo") (Join-Path $qui "ambiente") __pycache__ stato sito .git /XF registro.txt credenziali_da_rivedere.txt gaia.enc /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Copia dei file non riuscita" }
    git -C $copia config user.name "danieledima2"
    git -C $copia config user.email "danieledima2@users.noreply.github.com"
    git -C $copia config core.safecrlf false
    git -C $copia add -A; Controlla "preparazione dei file"
    $privati = git -C $copia ls-files pc/profilo
    if ($privati) { throw "Mi fermo: la cartella profilo non deve andare su GitHub" }
    git -C $copia diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        git -C $copia commit -q -m "Nuova grafica, schede per anno, scadenze dei corsi, lettura di GAIA dal PC"; Controlla "salvataggio"
        git -C $copia push -q origin main; Controlla "invio a GitHub"
        Write-Host "Progetto caricato su GitHub."
    } else { Write-Host "GitHub ha gia' questa versione." }
    Remove-Item $copia -Recurse -Force -ErrorAction SilentlyContinue
}

try {
    Write-Host "[1/5] Controllo Python e Git..."
    if (-not (Presente py))  { winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements; AggiornaPath }
    if (-not (Presente git)) { winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements; AggiornaPath }
    if (-not (Presente py) -or -not (Presente git)) { throw "Python o Git non trovati: chiudi questa finestra e riapri installa.bat" }

    CaricaProgetto

    Write-Host "`n[3/5] Installo i programmi necessari, qualche minuto..."
    $venv = Join-Path $qui "ambiente"
    $python = Join-Path $venv "Scripts\python.exe"
    if (-not (Test-Path $python)) { py -3 -m venv $venv; Controlla "ambiente Python" }
    & $python -m pip install -q --disable-pip-version-check playwright beautifulsoup4 cryptography keyring tzdata; Controlla "installazione programmi"
    & $python -m playwright install chromium; Controlla "installazione browser"

    Write-Host "`n[4/5] Credenziali"
    & $python (Join-Path $qui "raccogli.py") --imposta; Controlla "credenziali"

    Write-Host "`n[5/5] Prima lettura di GAIA, circa un minuto..."
    & $python (Join-Path $qui "raccogli.py"); Controlla "prima lettura"
    $ultima = Get-Content (Join-Path $qui "registro.txt") -Encoding UTF8 -Tail 1
    if ($ultima -notlike "*Dati inviati*") { throw "Prima lettura non completata: $ultima" }

    $azione = New-ScheduledTaskAction -Execute (Join-Path $venv "Scripts\pythonw.exe") -Argument ('"' + (Join-Path $qui "raccogli.py") + '"') -WorkingDirectory $qui
    $ogniOra = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(60) -RepetitionInterval (New-TimeSpan -Hours 1)
    $opzioni = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
    Register-ScheduledTask -TaskName "Rendiconto GAIA" -Action $azione -Trigger $ogniOra -Settings $opzioni -Force | Out-Null
    Write-Host "`nFATTO. Il PC leggera' GAIA ogni ora quando e' acceso." -ForegroundColor Green
} catch {
    Write-Host "`nERRORE: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Scrivi a Claude questo messaggio, oppure manda una foto della finestra."
}
