# Sound commands

The 76 Ogg Vorbis clips came from the supplied 48 kHz command recordings. The [capture manifest](manifest.csv) preserves the sample counts, trim points and capture-era notes. For current event mappings, use the [81-command inventory](../../docs/reference/audio_commands.csv). IDs in filenames and the first column of the inventory are hexadecimal.

The five silent commands are handled in code. $0B is a null speech entry, $13 clears queued speech, and $36, $3E and $44 stop effect channels by mask. A command with no reference in the inventory may still have a recording. The scan covers the two main CPU sound dispatch tables, bank calls and two identified indirect tables.

See [Sound and speech](../../docs/TECHNICAL_REVIEW.md#sound-and-speech) for playback and verification details.
