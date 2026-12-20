"""ESB power-generator attack: native translation of Slapstic bank 1.

$99D7 initialization; $9BE0 scanner update, $9C52 threshold table;
$9CB4 damage fade; bank 0 $90E3 scoring-delay helper. Native host cadence
is calibrated, not the original workload-dependent CPU scheduler.
"""
from dataclasses import dataclass

THRESHOLDS=(150,50,-50,-150)
PERIOD=18.86272/140  # same nominal scanner clock as the approved build
EXIT_DELAY=2.085  # captured interval from first max marker to hideout
MESSAGE_IDS=(0x3f,0x3e,0x40,0x3e,0x3d,0x3e,0x3b,0x3e,0x3d,0x3e,0x3b,0x3e,0x3d,0x3e,0x3b,0x3e,0x3a,0x3e,0x3b,0x3e,0xff)

@dataclass
class Generator:
    remaining:int=4       # $4CA1
    fade:int=0            # $4CA2
    position:int=-400     # $4CA3/4
    reward_delay:int=30   # $4CA5
    hold:int=0            # $4CA6
    active:bool=False     # $4CA7 (nonzero while damage effect active)
    message:int=0x3a      # $4CA8
    counter:int=0xe8      # representative phase from wave-one capture
    accumulator:float=0.
    full_age:float=0.

    def tick(self):
        """One nominal paired scanner/fade update; separate from flight."""
        # $9CB4: fade by 8, saturating at zero. The ROM draws the previous
        # intensity before this update; new damage begins at 127.
        self.fade=max(0,self.fade-8)
        self.active=bool(self.fade)
        # $9BE0: hold counter runs down instead of advancing the scanner.
        if self.hold:
            self.hold-=1
        else:
            self.position=min(400,self.position+(6 if self.counter&3 else 5))
            if self.remaining and self.position>THRESHOLDS[self.remaining-1]:
                self.remaining-=1
                self.fade=127
                self.active=True
        # $9CCE: the original message lookup uses low 5 bits as update
        # gate, upper two bits and remaining module count as index.
        if self.counter&31==0:
            ix=2*self.remaining+(1 if self.counter&32 else 0)+(2 if self.counter&64 else 0)
            self.message=MESSAGE_IDS[ix]
        self.counter=(self.counter+1)&255

    def advance(self,dt):
        self.accumulator+=max(0.,dt)
        while self.accumulator+1e-10>=PERIOD:
            self.accumulator-=PERIOD
            was_full=self.position==400
            self.tick()
            if was_full:self.full_age+=PERIOD

    def reward(self,bonus_pending=True):
        """Bank 0 $90E3/$9100/$911D: add delay, saturate, reduce next delay.
        Call sites in the preview use trick passes and successful walker hits;
        the exact original event routing and $4C53 bonus logic remain open.
        """
        if bonus_pending:
            self.hold=min(255,self.hold+self.reward_delay)
            self.reward_delay=max(15,self.reward_delay-1)

    @property
    def complete(self):return self.position==400 and self.full_age>=EXIT_DELAY
