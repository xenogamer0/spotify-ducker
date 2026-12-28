# Installs Spotify Ducker for the current user. No administrator rights needed.
# Needs Python 3 on the PATH: winget install Python.Python.3.13
$ErrorActionPreference = 'Stop'
$dir = "$env:LOCALAPPDATA\SpotifyDucker"
$task = 'SpotifyDucker'

# Stop a copy that is already running, so its files can be replaced
if (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $task
}

New-Item -ItemType Directory -Force -Path $dir | Out-Null
Copy-Item "$PSScriptRoot\spotify_duck.py", "$PSScriptRoot\requirements.txt" $dir -Force

python -m venv "$dir\venv"
if ($LASTEXITCODE) { throw 'Could not create the Python environment.' }
& "$dir\venv\Scripts\python.exe" -m pip install --quiet -r "$dir\requirements.txt"
if ($LASTEXITCODE) { throw 'Could not install the Python packages.' }

# Starts at logon, without a window
$action = New-ScheduledTaskAction -Execute "$dir\venv\Scripts\pythonw.exe" -Argument "`"$dir\spotify_duck.py`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $task

Write-Host "Installed in $dir and running."
