# The Empire Strikes Back · Technical review

**Atari vector arcade game, 1985 · Native Python translation**

The most revealing part of the program is the moment after the Falcon escapes. At `$7274` the 6809 saves the score and completed wave, raises four targets and changes the difficulty. Control returns to the Hoth dispatcher. That loop explains both the abrupt ending and a less obvious feature of the game. Two players can arrive at the same wave with different firing rates, objectives and cable supplies.

This review follows the supplied program and the implementation packaged here. Addresses are hexadecimal. L0 and L1 identify the main CPU ROM latch. B0–B3 identify the Slapstic bank mapped at `$8000–$9FFF`. The same numerical address can have different meanings in different banks.

## 1. From program to playable cabinet

The project used the supplied 6809 machine code, Mathbox PROMs, decoded AVG data and recorded sound commands. Captures supplied reference frames and timings. Python executes the translated routines directly. An optional 6809 interpreter runs selected original routines for comparison outside the game.

| Layer | Where to start | What it owns |
| --- | --- | --- |
| Cabinet | `game/run.py`, `start_screen.py`, `cabinet.py` | Credits, selection, events, saved preferences and display |
| Flight | `game/hoth.py`, `waves.py`, `jedi.py` | Score, damage, objectives, clock and wave changes |
| Ground | `probe_motion.py`, `walkers.py`, `generator.py`, `bolo.py` | Enemy records, pose, attack eligibility and cable contact |
| Space | `falcon.py`, `falcon_combat.py`, `falcon_patrol.py`, `asteroid_field.py` | Pursuit, formations, rocks, escape and tally |
| Presentation | `vg.py`, `flight_render.py`, `viewport.py`, `bezel.py` | Display lists, interpolation, cropping and mouse registration |
| Return to play | `postgame.py`, `high_scores.py`, `roster.py` | Defeat, initials, persistent ranks and advanced restart |

### Cabinet states

```mermaid
flowchart TD
    A[Attract] -->|Credit and trigger| S[Selection]
    S -->|Planet or timeout| F[Flight]
    F -->|Survive| T[Escape and tally]
    T -->|Next wave| F
    F -->|Fatal hit| D[Game over]
    D -->|Top 25| I[Initials]
    D -->|Below cutoff| C{Advanced start}
    I -->|END or timeout| C
    C -->|Unavailable or expired| A
    C -->|Credit and planet| F
```

The main loop keeps one flight alive across successful waves. It rebuilds phase objects and clears their clocks while retaining the score, remaining shields, JEDI state, random generator, next quotas and eligible AT-ST kills. A paid advanced restart creates a fresh flight with a pending bonus. This distinction prevents a tally from paying the starting bonus twice.

## 2. Vector display, camera and time

### Three coordinate systems

The original models use signed world coordinates. The projection code produces AVG coordinates, and only the display backend converts them to pixels. The logical screen spans 1,024 horizontal and 1,152 vertical units on a 4:3 monitor. A vertical unit occupies two thirds of the pixels of a horizontal unit. The flight sight is centred at Y = −104.

The Mathbox helpers in `hoth_original.py` implement signed 16-bit wrapping and Q14 matrix arithmetic. A unit coefficient is 16,384. Products accumulate before the shift, which matters for small increments. Command $60 transforms with the matrix rows, $50 uses the transpose, and $86 participates in projection and steering. The divider retains the hardware register width. The ground renderer also uses a continuous camera model, so an exact integer calculation alone cannot guarantee identical projected positions.

The display backend consumes lines and points with a colour and intensity. It interpolates eligible adjacent model and camera states before projection. A newly allocated object, a wrapped position or a discrete explosion state needs separate handling. Interpolating two flattened images would cause a distant object wrapping into view to sweep across the screen.

### Frame cadence

| Operation | Nominal interval in this build |
| --- | ---: |
| AVG field used for presentation | 24.38 ms |
| Ground simulation step and Falcon update | 48.76 ms |
| Probe flight commands after the introduction | 85.329 ms |
| Probe flight commands with a full meter | 130.028 ms |
| Walker flight commands | 97.534 ms |
| Hideout flight commands | 73.188 ms |

The desktop presentation loop targets 60 Hz. Ground motion holds a flight command for its phase interval and integrates the remaining fraction of the movement. The original workload varies with the scene. Fixed periods and command interpolation are approximations. F5 and the settings panel pause gameplay. The settings panel also suspends the selection and advanced-start deadlines.

### Randomness

The cabinet generator in `hardware_rng.py` advances a 23-stage register using the nominal 3.024 MHz clock. The implementation accounts for the bit order on the data bus. A read samples the current value. An object consuming another sample can affect every subsequent allocation. The port can compare the result from a given state and clock while still diverging in a long run because the Python scheduler estimates elapsed hardware time.

### The supplied bezel

The 1920×1080 WebP is packaged unmodified. Its centre is transparent and the inner rim is partially opaque. `viewport.layout` fits the entire artwork, then maps the 1,384×1,038 playfield at (265, 21) through the same scale. This keeps the HUD inside the curve. The mouse uses the inverse of the playfield transform, including any letterboxing. The background is black, the vector list is clipped to the playfield, and the original bezel is composited last. The cached image is regenerated only when the display size changes.

F12 records the window. F8 takes the clean viewport before the overlay and scales it to 640×480. The optional vector JSON records the rectangle, camera and attributed drawing groups, so a discrepancy can be located before rasterisation.

## 3. Hoth

### Probes and their transmissions

Bank 2 seeds five probe records at $8634. Entry at $8684 places a record on a world boundary. The state-specific arithmetic then brings it into the encounter. The selection, motion, appendage and view routines are separate so tests can supply known records and random bytes to each.

Probe cannon allocation in bank 1 uses a delay, unsigned random threshold and highest eligible slot. The search runs downwards. Even a rejected attempt writes a cooldown. For example, table index 2 starts with 32 updates, threshold 176 and two candidate slots. At index 10 it uses four updates, threshold 96 and six slots. A random byte equal to the threshold fails. Ignoring this gate or the cooldown can flood the screen.

The shared HUD meter belongs to the mission. A transmission already launched can survive the destruction of its source probe. The player can shoot the leading ring independently for five points. A full meter changes the messages and eventually begins the generator attack.

### Walkers, targeting and cable

Bank 0 $88F1 advances the AT-AT along its world axis. The head routine at $8828 updates yaw and pitch rates. The leg code uses joint tables and phase offsets to construct the pose. The eye test uses four ordered projected detail points. The body and head can block a shot that would otherwise reach another object. The impact code compares candidates before removing any of them.

The $03 speech trigger lives inside the body test. A qualifying body increments $4CD5. An eligible miss clears the unfinished count, while a depth rejection skips the counter. The twentieth pass calls the sound stub, then writes $80 to prevent another warning during this walker mission. The counter is sampled on walker updates and uses the retained laser aim. Re-rendering the same frame cannot advance it.

Cable launch at $95C6 triples the signed sight words. The travelling cable tests the swept knee region. Contact credits the kill immediately. The caught walker stays visible while height falls by $0400 per step from $2000. Underflow dispatches the breakup. A direct eye hit takes a separate destruction path.

The generator scanner starts at −400 and passes thresholds −150, −50, 50 and 150. Reward holds delay its advance. The next walker encounter starts with four cables plus one per five AT-ST kills carried forward, capped at nine. A destroyed AT-AT contributes to the quota but does not earn extra cables.

## 4. The Falcon and the asteroid field

The hideout transition hands the camera to the Falcon. The TIE patrol uses six group orders, nine group definitions and 237 decoded instructions. Up to three fighters occupy the formation. The camera follows a current target and turns forward on withdrawal. The battle window lasts 440 updates, roughly 21.5 seconds, before the retreat and departure logic.

The common projectile system still runs in phase three. The asteroid display at L0 $A5F9 calls $81D2, which dispatches the projectile scan at B1 $922B. The update at $7147 calls $84CC and reaches $9185. Entering the field therefore preserves surviving projectile records. The test for the rare $25 cue seeds a live shot at that boundary. It demonstrates the path under that condition. Ordinary TIE withdrawal may leave every slot empty.

Bank 2 $9561 creates ten rock records. Capacity depends on the wave and launch delay depends on the wave index plus base. The Falcon advances 256 units per update. The two filtered yoke axes are transformed through the rolling camera, so the lateral direction changes with the view. A laser contact produces sparks. A rock hitting the Falcon takes the separate $9AE6 path and plays $3A and $49.

| Segment | Waves 1–2 | Wave 3 onwards |
| --- | ---: | ---: |
| Stop new rock launches | Update 260 | Update 360 |
| Field duration | 301 updates | 401 updates |
| Exit flight | 70 updates | 70 updates |
| Score tally | 128 updates | 128 updates |

## 5. Score, JEDI and the next wave

| Event | Through the quota | After the quota |
| --- | ---: | ---: |
| Probe | 25 | 250 |
| AT-ST | 50 | 500 |
| AT-AT | 75 | 750 |
| TIE | 100 | 1,000 |

The quota kill earns its normal value plus 5,000 and a letter. An intercepted projectile earns three points. A successful pass between walker legs increases the trick award by 5,000 up to 900,000. Completing JEDI pays 20,000. With the default switches it also starts timed protection.

The asteroid caption is misleading. The path at $71CB calls the letter handler without the separate 5,000-point quota award. The original routine adds 20,000 only when the fourth letter completes the set. The tally then pays 2,500 at $723E. At counter 64, $7260 applies any opening bonus. At 128, $726C clears the opening flag.

### Why a direct start plays differently

The entry index comes from twice the zero-based wave index plus the current base, calculated in eight bits. For results of at least 32 the program keeps the low five bits and sets bit 4. Difficulty can fall at the fold. The four phases consult their own tables, so a one-step rise has no universal speed multiplier.

| Start with base 2 | Wave 1 | Wave 2 | Wave 3 | Wave 4 | Wave 5 | Wave 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Easy | 2 | 5 | 9 | 14 | 16 | 18 |
| Moderate | — | 4 | 7 | 11 | 13 | 15 |
| Hard | — | — | 6 | 9 | 11 | 13 |

At $72C4 the outgoing index determines whether the step increases. Completing one of the first three waves increments the step and adds it to the base. An Easy start reaches bases 2, 3, 5 and 8. Starting on Hard skips the first two increments. The internal index saturates at $FF. The original display increments the byte before limiting it to 99, so the final value displays zero.

Objective targets are independent. A successful quota raises its own future target once. Wave completion raises all four targets once more, up to 90. For example, G practice starts with a probe target of six and skips the probe mission. The next target is seven. Meeting the first probe quota on a full Easy run gives eight.

### Operator switches

| Bits of $4D7B | Native meaning |
| --- | --- |
| 0–1 | Add two to get the initial shield count |
| 2–3 | Starting difficulty base |
| 4 | Set to suppress the protection timer |
| 5 | Set for sequential letters, clear for phase-based letters |
| 6–7 | Retained at their captured values |

The default byte is $EA. The operator panel exposes the four gameplay fields above. Bezel and mixer volume are desktop preferences. The fifth pair of shield segments comes from AVG calls $BE21 and $BE4E. The initial four-shield capture omitted those strokes.

## 6. Defeat and the roster

The four defeat paths at $72E4–$7433 dispatch speech at count eight and leave at 40. The GAME OVER zoom stops growing at count 32. The port holds the last world geometry under that zoom. At $7434 the game clears queued speech and asks the second latch to compare the final score.

![Initials practice with the supplied bezel](images/initials.png)

The roster starts at $4B3F and occupies 175 bytes. Each row contains three character codes and four packed-decimal score bytes. Bit 7 of the first character marks a JEDI Knight. L1 $E22D inserts the player before the first equal or lower score. A tie with the factory 25th score of 5,490 qualifies. The comparison also determines the first visible row of the ten-line window.

The keyboard contains 29 targets. Each letter uses strict horizontal and vertical distances below 24 and a combined distance below 32. Once three characters are present, the input scan starts at RUB. END is selected automatically. Confirming it stores the previous name and copies 70 bytes at $E458. The Python equivalent atomically replaces a JSON file containing ten records. The other fifteen live in RAM. Timeout after 640 updates clears the entry pointer without committing to disk.

The advanced start uses the saved completed wave and score. For example, a player finishing wave three at 83,000 and dying on wave four at 90,000 enters the roster at 90,000. With a JEDI award the next paid game can begin on wave four with an 83,000 bonus pending. The program pays that bonus after the first successful tally.

## Sound and speech

The sound command list covers hexadecimal $01–$51. The port uses a music channel, an active speech channel and eight effect channels. Effect masks stop competing sounds. The speech queue follows the original 16-entry ring behaviour. $13 discards waiting phrases while the current phrase finishes.

| Event | Command | Evidence |
| --- | --- | --- |
| First credit, selection | $0A, $0D | L0 $62DF and $677B |
| Twentieth qualifying body check | $03 | B0 $8F5B |
| Ordinary space projectile, repeat hit, phase-three projectile | $1D, $27, $25 | B1 $94A3–$94EB |
| Defeat on Hoth or in space | $1A, $1B | L0 defeat counters |
| Non-qualifying Hoth phrase and result music | $1E, $30 | L0 $7491–$7494 |
| Initials music, letter, RUB, END | $31, $3F, $3B, $38 | L0 $74B6 and L1 $E360, $E325, $E340 |

The [inventory](reference/audio_commands.csv) scans the two dispatch tables at $C4E0 and $6536, absolute call and jump patterns and two identified indirect tables. **72 of 81 commands** have mapped events. The scan found no reference for $01, $02, $0B, $28, $2D, $34, $37, $40 and $42. One is a null speech control. All 76 recordings decoded with the expected durations and nonzero samples. Five IDs are controls. A mapped command can still be interrupted, queued or conditional. The count does not establish that every clip will be heard in a normal game.

## 7. Verification and outstanding fidelity

Run the ROM-free checks from the project root with `python -m unittest discover -q`. These exercise the game, data and display geometry. The optional audits below accept an independently supplied private set. The comparison tools and private data are unnecessary for play. Install the optional dependencies in `tools/requirements.txt` only for research.

| Comparison | Release result |
| --- | --- |
| `tools.audit_waves` | 3,072 wave transitions, 12,288 phase indices, 896 probe index pairs, 51 cable allocations and four survival-score paths matched |
| `tools.audit_high_scores` | 25 factory records, 78 placements, 406 target cases, a correction sequence and all 70 saved bytes matched |
| `tools.audit_cabinet` | Five selection centres, 64 switch combinations, the fifth shield pair, body latch and 48 speech branch cases matched |
| `tools.audit_asteroids` | Assets matched and 2,000 cases passed for each of steering, world, camera, rotation and shaded vertices |
| `tools.audit_audio` | 33 effect descriptors, 51 call sites and the speech skip verified |
| `tools.audit_audio_coverage` | All 81 IDs classified, with 76 OGG recordings decoded |

Example commands for a local comparison set follow.

```sh
python -m tools.audit_waves path/to/esb.zip
python -m tools.audit_high_scores path/to/esb.zip
python -m tools.audit_cabinet path/to/esb.zip
python -m tools.audit_asteroids path/to/esb.zip
python -m tools.audit_audio path/to/esb.zip
python -m tools.audit_audio_coverage path/to/esb.zip --decode
```

The long-run check disabled damage in a test harness and followed four complete waves into wave five. A separate headless pygame run injected final hits at 3,221 and 301,000, confirmed initials and started a third game with spare credits. The framed display was checked at four viewport shapes for every initials target. These are controlled tests. The original and port have not been shown to run in continuous frame lockstep.

| Open area | Current boundary |
| --- | --- |
| Timing and randomness | Phase clocks and random read offsets approximate the changing original workload. |
| Ground flight | Camera transport, altitude, close clipping, some probe state transitions and visibility still use host calculations. |
| Targeting | Projection feeds the recovered tests. Body contact, cable contact scheduling and same-tick collision order need further trace comparison. |
| Presentation | Some scanner and burst timings, palette cycling, rank transitions and the frozen background during defeat need visual comparison. |
| Audio | The rare $25 condition was forced at the handoff. Natural occurrence, indirect references, attract music selection and physical speaker balance remain unconfirmed. |
| Desktop controls | Mouse calibration, held-trigger repeat and host interpolation are adaptations. The F2 menu covers the listed fields only. |
