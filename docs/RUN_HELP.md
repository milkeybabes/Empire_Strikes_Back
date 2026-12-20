# The Empire Strikes Back · Run guide

## First launch

Extract the complete ZIP into a writable folder. Keep `game/` and `assets/` next to `run.py`. Python 3.12 and pygame-ce 2.5.8 were used for the release checks.

**Windows** — Open Command Prompt in the extracted directory and run the following once.

```bat
py -m pip install -r requirements.txt
runme.bat
```

Afterwards, double-click **runme.bat**. If your installation uses the `python` command instead of the Windows launcher, use `python -m pip install -r requirements.txt` and `python run.py`.

**macOS and Linux** — From a terminal in the extracted directory, create a local environment and launch the game.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

On subsequent launches run `.venv/bin/python run.py`.

## A normal game

1. Press **5** to insert a credit. Press **Enter**, **Space** or the left mouse button to start.
2. Aim at a planet and shoot it, or press **1**, **2** or **3**. The books open the instruction screen. Fire again to return to selection.
3. Keep the sight near its neutral position when you want to fly straight. The sight sits a little below the centre of the screen. Move further out to turn or slide faster.

| Selection | First wave | Initial probe target | First completed wave bonus |
| --- | ---: | ---: | ---: |
| 1 · Easy | 1 | 6 | 0 |
| 2 · Moderate | 2 | 8 | 100,000 |
| 3 · Hard | 3 | 10 | 250,000 |

The starting bonus is paid at the first successful tally. Starting directly on wave two gives a different difficulty setting from reaching it through wave one.

## Flight controls

| Input | Action |
| --- | --- |
| Mouse or trackball | Steer and aim. In TIE combat the camera tracks automatically. In the field you steer the Falcon. |
| Left button, Space or Enter | Fire. Hold to repeat during combat. Use separate presses for initials. |
| Right button or Ctrl | Launch a tow cable in the walker section |
| F2 | Open settings. The current flight and audio pause while the panel is open. |
| F3 | Reset, clear credits and reload the saved top ten |
| F5 | Pause or resume gameplay and audio |
| F8 | Toggle AVI and CSV recording |
| F10 | Toggle and save the bezel preference |
| F11 | Toggle fullscreen |
| F12 | Save a uniquely named PNG under `screenshots/` |
| Esc | Exit, or cancel edits in settings |

### Hoth

Shoot the probes and the transmissions they send towards the top of the screen. When the meter fills, the attack moves to the generator. Target the red eye on an AT-AT or send a cable across the legs. Passing between its legs earns a trick bonus. Destroying five AT-STs earns an extra cable at the next walker entry.

### Space

Shoot TIEs and incoming shots. When the fighters withdraw, watch for the Star Destroyer leaving the screen. The Falcon keeps rolling as the rocks approach. A laser hit produces sparks on the surface, so steer around the rock. Survive the field for a letter and the wave tally.

### Shields, JEDI and replay

Zero shields is still playable. The next unprotected damaging hit ends the game. Complete JEDI for 20,000 points and, with the default settings, temporary protection. A JEDI award and a completed wave of at least three can unlock an advanced restart. Shoot the planet with a credit. The offered bonus uses the score at the last completed wave and is paid when the new game clears its first wave.

### Initials

Match or beat the 25th score to qualify. The factory cutoff is **5,490**. Shoot letters one at a time. The underline inserts a space, **RUB** backs up and **END** confirms. After three characters END is selected automatically. Pull the trigger once more. The entry times out after roughly 31 seconds without a save. Move towards the top or bottom of the attract roster to scroll.

END writes the best ten records to `save/esb_scores.json`. Ranks 11–25 remain in memory until reset or exit. The flag beside an entry marks a JEDI Knight. Spare credits remain available after GAME OVER.

## Cabinet settings

![F2 operator panel](images/settings.png)

Use **Up/Down** to select a row, **Left/Right** to change it, **R** to restore the defaults on the panel, and **Enter** or **F2** to save. **Esc** cancels. Gameplay changes take effect on the next flight. Volume and display changes apply when saved.

| Setting | Range | Default |
| --- | --- | --- |
| Starting shields | 2–5 | 4 |
| Difficulty base | 0–3, used by the weapon tables | 2 |
| JEDI letters | Sequential or tied to each phase | Sequential |
| JEDI protection | On or off. The score award still applies. | On |
| Cabinet bezel | Supplied 16:9 artwork around the 4:3 game | Off |
| Volume | 0–10 | 10 |

Preferences are in `save/cabinet.json`. Back up the **save** directory before switching builds. To restore factory scores, close the game and move the score file to a backup folder. To restore default settings, do the same with the cabinet file.

## Practice and diagnostics

| Key | Shortcut |
| --- | --- |
| H | Hoth probes |
| W | Walker attack |
| T or Y | Single AT-AT, centred or offset |
| J | One walker short of completing JEDI |
| F | Evacuation, TIEs and the asteroid field |
| G | Level entry to asteroid practice |
| K | Interactive initials practice from attract mode |
| B | Toggle forced probe shots during a flight |
| A | Return to attract mode with scores in memory |
| R, S, I, C | Roster, scoring, instructions and credits previews |
| D, E | Selection and intro previews |

Practice shortcuts use a separate score table at game over. **5** inserts coins on the normal cabinet screen. Use **F3** to return there from previews.

## Capture and troubleshooting

- Run `python run.py --bezel` or `python run.py --no-bezel` to override the startup display. F10 saves a new preference.
- Use `python run.py --mute` to disable audio for one launch. If you get silence unexpectedly, check F2 volume and the audio message in the terminal.
- F8 writes video-only 640×480, 60 fps, uncompressed AVI plus a timing CSV under `recordings/`. Allow roughly 3.3 GB per minute. Press F8 again to close the files. The recording contains the playfield. F12 includes the entire window.
- `python run.py --avi flight.avi` starts recording immediately. Choose an unused filename. With `--vector-capture`, F12 during gameplay also saves vector, state and recent sound command data as JSON.
- If scores disappear, check that the game was started with a credit, END was confirmed, the result ranked in the top ten, and the folder is writable. A malformed score file is left untouched. Check terminal messages before moving that file aside.
