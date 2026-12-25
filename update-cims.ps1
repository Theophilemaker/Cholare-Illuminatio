# Installs a new version of CIMS: checks it, copies the files, updates the database and sends it to GitHub.
# Start it with a double click on "Update CIMS.cmd".
param([string]$From = "$HOME\Downloads", [string]$Zip = "", [switch]$NoPush)
$ErrorActionPreference = "Continue"
$root = $PSScriptRoot
function Stop-Here($text) { Write-Host "STOP: $text" -ForegroundColor Red; Write-Host "Nothing more was changed. Send this text to your helper." ; exit 1 }
function Step($text) { Write-Host "`n$text" -ForegroundColor Cyan }

Step "1 of 6  Looking for the new version"
if ($Zip) { $file = Get-Item $Zip -ErrorAction SilentlyContinue }
else {
  $file = Get-ChildItem $From -Filter "CIMS-v*.zip" -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^CIMS-v(\d+(\.\d+)?)' } |
    Sort-Object { $null = $_.Name -match '^CIMS-v(\d+)(\.(\d+))?'; [int]$Matches[1] * 1000 + [int]("0" + $Matches[3]) }, LastWriteTime -Descending | Select-Object -First 1
}
if (-not $file) { Stop-Here "There is no file with the name CIMS-v....zip in $From" }
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("cims-" + [Guid]::NewGuid().ToString("N"))
Add-Type -AssemblyName System.IO.Compression.FileSystem
try { [IO.Compression.ZipFile]::ExtractToDirectory($file.FullName, $tmp) } catch { Stop-Here "The file $($file.Name) is damaged. Download it again." }
$new = Join-Path $tmp "Cholare-Illuminatio"
if (-not (Test-Path (Join-Path $new "update.json"))) { Stop-Here "$($file.Name) is not an update of CIMS that this program knows." }
$info = Get-Content (Join-Path $new "update.json") -Raw | ConvertFrom-Json
Write-Host "Found: CIMS $($info.version) in $($file.Name)"

Step "2 of 6  Checking your folder"
$git = Join-Path $root ".git"
if (-not (Test-Path $git)) { Stop-Here "This folder is not the CIMS project: $root" }
$py = Join-Path $root "backend/.venv/Scripts/python.exe"
if (-not (Test-Path $py)) { $py = Join-Path $root "backend/.venv/bin/python" }
if (-not (Test-Path $py)) { Stop-Here "Python of CIMS is missing. Follow docs\1-setup-windows.md once more." }
if ($info.needs -and -not (Test-Path (Join-Path $root $info.needs))) { Stop-Here "Version $($info.before) must be installed first." }
$secret = '(^|/)\.env($|\.local$|\.vercel$)|staff-accounts\.txt$|\.zip$|\.dump$'
if (Get-ChildItem $new -Recurse -File -Force | Where-Object { $_.FullName.Replace('\', '/') -match $secret }) { Stop-Here "The new version contains a secret file. Do not install it." }

Step "3 of 6  Copying the new files"
$bad = $null
if (Get-Command robocopy -ErrorAction SilentlyContinue) { robocopy $new $root /E /NFL /NDL /NJH /NJS /NP | Out-Null; if ($LASTEXITCODE -ge 8) { $bad = @("robocopy $LASTEXITCODE") } }
else { Copy-Item -Path (Join-Path $new "*") -Destination $root -Recurse -Force -ErrorAction SilentlyContinue -ErrorVariable bad }
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
if ($bad) { Stop-Here "Copying failed: $($bad[0])" }

Step "4 of 6  Installing parts and updating the database"
Push-Location (Join-Path $root "backend")
& $py -m pip install -q --disable-pip-version-check -r requirements.txt
if ($LASTEXITCODE -ne 0) { Pop-Location; Stop-Here "Installing failed. Check your internet and start again." }
& $py -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { Pop-Location; Stop-Here "The database could not be updated. The website still runs with the old version." }
& $py -m app.cli seed
if ($LASTEXITCODE -ne 0) { Pop-Location; Stop-Here "Preparing the data failed." }
Pop-Location

Step "5 of 6  Saving the version"
Push-Location $root
$test = git status --porcelain 2>&1 | Out-String
if ($LASTEXITCODE -ne 0 -and $test -match "dubious ownership") {
  # The folder belongs to another account of this computer. Git may trust this one folder.
  git config --global --add safe.directory ($root.Replace("\", "/"))
  git status --porcelain 2>&1 | Out-Null
}
if ($LASTEXITCODE -ne 0) { Pop-Location; Stop-Here "Git does not work in this folder. $test" }
git add -A
$found = git diff --cached --name-only | Select-String -Pattern $secret
if ($found) { git reset -q; Pop-Location; Stop-Here "A secret file must not go to GitHub: $found" }
git diff --cached --quiet
if ($LASTEXITCODE -eq 0) { Write-Host "This version was already saved." }
else { git commit -q -m "CIMS $($info.version): $($info.message)"; if ($LASTEXITCODE -ne 0) { Pop-Location; Stop-Here "Saving in git failed." } }

Step "6 of 6  Sending it to GitHub"
if ($NoPush) { Write-Host "Not sent, because of -NoPush." }
else { git push; if ($LASTEXITCODE -ne 0) { Pop-Location; Stop-Here "GitHub did not accept it. Check your internet and start again." } }
Pop-Location
Write-Host "`nDONE. CIMS $($info.version) is on its way. The website is new in about 3 minutes." -ForegroundColor Green
