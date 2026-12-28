# Spotify Ducker

Lowers Spotify while WhatsApp plays audio on Windows, then brings it back. Only Spotify's own volume changes, not the system volume.

*Abaixa o Spotify enquanto o WhatsApp toca áudio no Windows e depois volta ao volume de antes.*

- Works with WhatsApp Desktop and with WhatsApp Web, for voice messages, calls and videos.
- Lowers Spotify to 20% of the volume it had, and restores it 1.5 seconds after the audio stops.
- If you change Spotify's volume while it is lowered, your change is kept.
- If the script was stopped while Spotify was low, the next start restores the volume.

## Install

You need Windows and Python 3 (`winget install Python.Python.3.13`).

```powershell
git clone https://github.com/xenogamer0/spotify-ducker
cd spotify-ducker
powershell -ExecutionPolicy Bypass -File install.ps1
```

This installs to `%LOCALAPPDATA%\SpotifyDucker` and adds a scheduled task that starts it when you log on.

To run it without installing:

```powershell
pip install -r requirements.txt
python spotify_duck.py
```

## Settings

The first run creates `config.json` next to the script. Changes apply right away.

| Setting | Default | What it does |
| --- | --- | --- |
| `duck_percent` | `20` | Spotify's volume while lowered, as a percentage of the volume it had |
| `target_apps` | `["spotify"]` | Apps to lower |
| `trigger_apps` | `["whatsapp"]` | Desktop apps that trigger it |
| `browser_apps` | Chrome, Edge, Firefox, Brave, Opera, Vivaldi | Browsers checked for WhatsApp Web |
| `browser_title` | `"whatsapp"` | Text to look for in the browser window's title |
| `peak_threshold` | `0.002` | Audio level, from 0 to 1, that counts as playing |
| `release_seconds` | `1.5` | Silence to wait for before restoring |
| `poll_seconds` | `0.15` | Time between checks |

Names match any part of the process name, so `trigger_apps` also takes `"telegram"` or `"discord"`.

## Limits

- WhatsApp Web is found by the window title, so its tab has to be the active one. Any audio from that browser then counts, even from another tab.
- Notification sounds count as audio too.
- Log messages are in Portuguese. The log is `duck.log`, next to the script.

## Uninstall

```powershell
Stop-ScheduledTask -TaskName SpotifyDucker
Unregister-ScheduledTask -TaskName SpotifyDucker -Confirm:$false
Remove-Item -Recurse "$env:LOCALAPPDATA\SpotifyDucker"
```

## Test

`python test/test_duck.py` plays an almost silent tone from two fake apps and checks the volume before, during and after. It needs write access to the Python folder, where it puts the two fake programs while it runs.

## License

MIT
