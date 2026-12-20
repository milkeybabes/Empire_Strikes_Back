"""Wave counters in main CPU RAM. The public wave number is one based."""
from dataclasses import dataclass


def fold(value):
    """LSLA/ADDA are byte operations before the unsigned comparison at $6C43."""
    value &= 255
    return value if value < 32 else (value & 31) | 16


def display_number(wave):
    # $6B5B increments A before the clamp. $FF therefore produces zero.
    return min(99, wave & 255)


@dataclass(frozen=True)
class Progress:
    wave: int
    base: int             # $4C5A, initially bits 2 and 3 of $4D7B
    step: int = 0         # $4C59, cleared at game start, not derived from wave

    @property
    def index(self):
        return self.wave - 1

    @property
    def displayed(self):
        return display_number(self.wave)

    @property
    def hardness(self):
        return fold(2 * self.index + self.base)

    def following(self):
        # $72C4..$72E3 uses the outgoing index. INC/DEC pins $4C49 at $FF.
        step, base = self.step, self.base
        if self.index <= 2:
            step += 1
            base += step
        return Progress(min(256, self.wave + 1), base, step)


def next_targets(targets):
    # $727D..$72AE. Quota-kill increments are already reflected in RAM.
    return [min(90, n + 1) for n in targets]


def probe_indices(tick, remaining, cannon, signal):
    """$6CA4..$6CEA, called after incrementing the active probe counter."""
    if not remaining or tick >= 100:
        if tick % 32 == 0:
            cannon = fold(cannon + 1)
        if tick % 16 == 0:
            signal = fold(signal + 1)
    return cannon, signal
