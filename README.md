# The Empire Strikes Back

A native Python translation of Atari’s 1985 vector arcade game. Fly the snowspeeder on Hoth, bring down walkers with a tow cable, fight TIEs and steer the Falcon through the asteroid field. Survive the tally and the next wave starts with the shields you have left.

[Run guide](docs/RUN_HELP.md) · [Technical deep dive](docs/TECHNICAL_REVIEW.md) · [Sound command inventory](docs/reference/audio_commands.csv)

![The title screen with the optional cabinet bezel](docs/images/cabinet.png)

## Play

Extract the full directory. Install pygame-ce once, then launch from the project root.

```sh
python -m pip install -r requirements.txt
python run.py
```

On Windows, use `py` in place of `python` or launch **runme.bat** after installation. The game loads its models, tables, vector artwork and sound clips locally. No emulator, ROM set or network connection is required to play.

Press **5** for a credit, then **Enter**. Shoot a planet or press **1**, **2** or **3** to select the starting wave. Move the mouse to steer and aim, left-click to fire and right-click to launch a cable.

| Key | Function |
| --- | --- |
| F2 | Cabinet settings |
| F3 | Reset the cabinet |
| F5 | Pause or resume a flight |
| F8 | Start or finish video and timing capture |
| F10 | Toggle the optional vector bezel |
| F11 | Toggle fullscreen |
| F12 | Save a screenshot |

## Inside the project

The native game lives in `game/` and the decoded data in `assets/`. Runtime and comparison tools are separate. Run `python -m unittest discover -q` for the regression suite. The [technical review](docs/TECHNICAL_REVIEW.md) explains what was checked against the 6809 program, which timings come from captures and where the desktop version still differs.

The optional bezel is the supplied 1920×1080 artwork, displayed with its original transparency. Original game artwork, recordings, names and trademarks belong to their respective owners. No licence for those materials is granted here.
