"""Atari Star Wars / ESB hardware PRNG, reconstructed from SP-225 sheet 8B.

Bit 0 is the newest stage (QA of first LS164). The LS299 connects its
QA..QH stages to DB7..DB0, so the middle eight stages are bit-reversed
when expressed using this convention. The register is cleared while
PRNGCLR is low. No clock is consumed by a CPU read.
"""
MASK = (1 << 23) - 1
PERIOD = MASK
CLOCK_HZ = 12_096_000 // 4  # schematic's nominal 3 MHz
CPU_HZ = CLOCK_HZ // 2


def step(state):
    return ((state << 1) & MASK) | (1 ^ ((state >> 4) & 1) ^ ((state >> 22) & 1))


def _linear(state):
    # Complementing all 23 bits converts XNOR feedback to XOR.
    return ((state << 1) & MASK) | (((state >> 4) ^ (state >> 22)) & 1)


def _apply(columns, value):
    out = 0
    while value:
        bit = value & -value
        out ^= columns[bit.bit_length() - 1]
        value ^= bit
    return out


def _powers():
    cols = tuple(_linear(1 << i) for i in range(23))
    result = [cols]
    for _ in range(22):
        cols = tuple(_apply(cols, c) for c in cols)
        result.append(cols)
    return tuple(result)


POWERS = _powers()
REVERSE = tuple(int(f'{i:08b}'[::-1], 2) for i in range(256))


def advance(state, clocks):
    if not 0 <= state <= MASK or clocks < 0:
        raise ValueError('invalid state or negative clock count')
    value = state ^ MASK
    # All nonzero complemented states are on the maximal-length cycle.
    clocks %= PERIOD
    i = 0
    while clocks:
        if clocks & 1:
            value = _apply(POWERS[i], value)
        clocks >>= 1
        i += 1
    return value ^ MASK


def output(state):
    return REVERSE[(state >> 8) & 0xff]


def clock_at_ns(ns):
    if ns < 0:
        raise ValueError('negative time')
    return ns * CLOCK_HZ // 1_000_000_000


class HardwareRNG:
    def __init__(self):
        self.state = 0
        self.clock = 0
        self.held = True

    def advance_to(self, clock):
        if clock < self.clock:
            raise ValueError('clock cannot run backwards')
        if not self.held:
            self.state = advance(self.state, clock - self.clock)
        self.clock = clock

    def write_reset(self, data, clock):
        self.advance_to(clock)
        self.held = not bool(data & 0x80)
        if self.held:
            self.state = 0

    def read(self, clock):
        self.advance_to(clock)
        return output(self.state)


# ESB bank latch 1, $7AAD-$7AC7. Relative clock offsets at each
# LDA/LDB extended read, calculated from 6809 instruction cycle counts.
STAR_READ_CLOCKS = (0, 10, 52, 96)
STAR_RECORD_CLOCKS = 142


def star_words(a, b, c, d):
    """Three words written at X+0,+2,+4 by the original initializer."""
    low = (a * b) & 255
    w1 = (a << 8) | b
    w2 = (c << 8) | low
    w3 = (d << 8) | ((c * low) & 255)
    return w1, w2, w3


def sample_star(rng, first_clock):
    return star_words(*(rng.read(first_clock + offset) for offset in STAR_READ_CLOCKS))


def initial_words(rng, first_clock):
    """50 translated RAM records; caller supplies actual first-read time."""
    return tuple(sample_star(rng, first_clock + i * STAR_RECORD_CLOCKS) for i in range(50))
