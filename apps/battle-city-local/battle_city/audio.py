"""Original Battle City APU sound effects, synthesized without sampled audio."""

from __future__ import annotations

from array import array
from dataclasses import dataclass, field

import pygame

NES_CPU_CLOCK = 1_789_773.0
FRAME_RATE = 60.0
SAMPLE_RATE = 22_050
NES_PITCH = (2034, 1920, 1812, 1710, 1603, 1524, 1438, 1358, 1282, 1210, 1142, 1078)
NES_NOISE_PERIODS = (4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068)
DUTY_CYCLES = (0.125, 0.25, 0.5, 0.75)

# Register streams recovered from the original game's sound engine. Each stream
# starts with a channel selector, duty/volume, sweep, and timer-high byte.
SOUND_SEQ = (
    (0x02, 0x82, 0x7F, 0x40, 0x64, 0x1B, 0x2B, 0x3B, 0x1C, 0x2C, 0x3C, 0x6C, 0x53, 0xE8),
    (0x01, 0x81, 0x7F, 0x40, 0xEF, 0x68, 0x1B, 0x2B, 0x33, 0xF0, 0x02, 0x06, 0x33, 0x43, 0x53, 0xF0, 0x02, 0x0C, 0x43, 0x53, 0x04, 0xF0, 0x02, 0x12, 0x5B, 0x0C, 0x1C, 0xF0, 0x02, 0x18, 0x78, 0x1C, 0x68, 0x1C, 0x1C, 0x1C, 0x78, 0x1C, 0xE8),
    (0x03, 0x10, 0x7F, 0x08, 0x78, 0x1A, 0x68, 0x1A, 0xF1, 0x03, 0x07, 0x78, 0x32, 0x68, 0x32, 0xF1, 0x03, 0x0E, 0x78, 0x42, 0x68, 0x42, 0xF1, 0x03, 0x15, 0x5A, 0xF1, 0x03, 0x19, 0x0B, 0xF1, 0x03, 0x1D, 0x78, 0x52, 0x68, 0x52, 0xF1, 0x03, 0x24, 0x78, 0x52, 0xE8),
    (0x02, 0x81, 0x7F, 0x40, 0x78, 0x51, 0x68, 0x51, 0xF2, 0x03, 0x07, 0x78, 0x0A, 0x68, 0x0A, 0xF2, 0x03, 0x0E, 0x78, 0x1A, 0x68, 0x1A, 0xF2, 0x03, 0x15, 0x32, 0xF2, 0x03, 0x19, 0x42, 0xF2, 0x03, 0x1D, 0x78, 0x3A, 0x68, 0x3A, 0xF2, 0x03, 0x24, 0x78, 0x3A, 0xE8),
    (0x01, 0xA0, 0x7F, 0x40, 0x66, 0x1C, 0x3C, 0x1C, 0x53, 0x1C, 0x3C, 0x05, 0x72, 0x54, 0xE8),
    (0x02, 0x90, 0x7F, 0x40, 0x62, 0x38, 0x66, 0xEA, 0x20, 0x3B, 0x53, 0x3B, 0x1B, 0x3B, 0x53, 0x1C, 0x6A, 0x14, 0xE8),
    (0x02, 0x80, 0x7F, 0x40, 0x63, 0x52, 0x1B, 0x3B, 0x53, 0x4A, 0x13, 0x33, 0x4B, 0x1B, 0x3B, 0x53, 0x1C, 0x3C, 0xE8),
    (0x04, 0x1F, 0x7F, 0x30, 0x0A, 0x62, 0x49, 0x49, 0xEA, 0x1E, 0x49, 0x49, 0xEA, 0x1D, 0x49, 0x49, 0xEA, 0x1C, 0x49, 0x49, 0xEA, 0x1B, 0x49, 0x49, 0xEA, 0x1A, 0x49, 0xEA, 0x19, 0x49, 0xEA, 0x18, 0x49, 0xE8),
    (0x02, 0x1F, 0x7F, 0x30, 0x62, 0x00, 0x01, 0x00, 0xEA, 0x1E, 0x01, 0x00, 0xEA, 0x1D, 0x01, 0x00, 0x01, 0x00, 0xEA, 0x1C, 0x01, 0xEA, 0x1B, 0x00, 0xEA, 0x1A, 0x01, 0xEA, 0x19, 0x00, 0xE8),
    (0x02, 0x60, 0x7F, 0x40, 0x64, 0x52, 0x3A, 0x52, 0x03, 0x52, 0x03, 0x13, 0x1B, 0xE8),
    (0x04, 0x1F, 0x7F, 0x40, 0x0A, 0x62, 0x51, 0xEA, 0x1E, 0x51, 0xEA, 0x08, 0x6A, 0x51, 0xE8),
    (0x02, 0x20, 0x7F, 0x30, 0x63, 0x1A, 0x12, 0x51, 0x31, 0x19, 0x11, 0x50, 0x30, 0x18, 0xE8),
    (0x03, 0x07, 0x7F, 0x08, 0x61, 0x3A, 0x13, 0x22, 0xE8),
    (0x02, 0xD5, 0x7F, 0x00, 0x62, 0x1C, 0x1D, 0xE8),
    (0x02, 0x40, 0x7F, 0x00, 0x61, 0x3D, 0x62, 0x45, 0xEA, 0x10, 0x28, 0xE8),
    (0x01, 0x8F, 0x82, 0x10, 0x6F, 0x2C, 0xE8),
    (0x01, 0x1F, 0x7F, 0x28, 0x61, 0x22, 0x42, 0x5A, 0x1B, 0xE8),
    (0x02, 0x80, 0x94, 0x48, 0x62, 0x40, 0x48, 0xF9, 0x05, 0xE8),
    (0x02, 0x8C, 0x94, 0x40, 0x61, 0x10, 0x64, 0x18, 0xF9, 0x05, 0xE8),
    (0x02, 0x80, 0x7F, 0x18, 0x61, 0x39, 0xE8),
    (0x04, 0x00, 0x7F, 0x28, 0x0A, 0x61, 0x28, 0xE8),
    (0x01, 0xB8, 0x7F, 0x40, 0xEF, 0x65, 0x0C, 0x53, 0xF0, 0x0C, 0x05, 0x0C, 0x53, 0xF0, 0x0C, 0x0B, 0x34, 0x24, 0xF0, 0x08, 0x10, 0xEA, 0x30, 0xB0, 0x50, 0xEA, 0x20, 0x9C, 0x54, 0xE8),
    (0x02, 0xB8, 0x7F, 0x40, 0x65, 0x43, 0x33, 0xF1, 0x0C, 0x04, 0x43, 0x33, 0xF1, 0x0C, 0x0A, 0x14, 0x4B, 0xF1, 0x08, 0x0F, 0xEA, 0x3A, 0x30, 0x50, 0x09, 0x29, 0x31, 0x51, 0x0A, 0x2A, 0x32, 0x52, 0x0B, 0x2B, 0x33, 0x53, 0x0C, 0x2C, 0x9C, 0xEA, 0x20, 0x2C, 0xE8),
    (0x03, 0x00, 0x7F, 0x08, 0xA1, 0x01, 0x01, 0xEE, 0x15, 0x6A, 0x0B, 0x0B, 0x0B, 0xEE, 0x22, 0x6F, 0x33, 0x65, 0x43, 0x7E, 0xEE, 0x33, 0x53, 0x6A, 0xEE, 0x15, 0x43, 0x33, 0x53, 0x6F, 0xEE, 0x22, 0x13, 0x65, 0x23, 0x7E, 0xEE, 0x33, 0x33, 0x6A, 0xEE, 0x15, 0x23, 0x13, 0x4A, 0x9C, 0xEE, 0xFF, 0x32, 0xE8),
    (0x01, 0x42, 0x7F, 0x40, 0x66, 0x1B, 0x0B, 0x78, 0x1B, 0x68, 0x52, 0x42, 0x32, 0x1A, 0x1A, 0x1A, 0x78, 0x1A, 0xE8),
    (0x02, 0x82, 0x7F, 0x40, 0x66, 0x52, 0x52, 0x78, 0x52, 0x68, 0x32, 0x2A, 0x12, 0x1A, 0x1A, 0x1A, 0x78, 0x1A, 0xE8),
    (0x03, 0x10, 0x7F, 0x08, 0x66, 0x3B, 0x33, 0x78, 0x3B, 0x68, 0x1B, 0x0B, 0x52, 0x52, 0x52, 0x52, 0x78, 0x52, 0xE8),
    (0x02, 0x82, 0x7F, 0x40, 0x63, 0x53, 0x1B, 0x1C, 0x3B, 0x3C, 0x53, 0x6A, 0x54, 0xE8),
)

SOUND_GROUPS = {
    "pause": (0,),
    "stageStart": (1, 2, 3),
    "shoot": (15,),
    "enemyShoot": (16,),
    "brick": (12,),
    "steel": (13,),
    "enemyHit": (14,),
    "armorHit": (14,),
    "entityKill": (10, 7),
    "explosion": (7,),
    "playerDeath": (10, 7),
    "eagleHit": (11,),
    "powerupAppear": (9,),
    "powerup": (6,),
    "life": (4,),
    "life1": (4,),
    "life2": (5,),
    "stageClear": (21, 22, 23),
    "victory": (24, 25, 26),
    "tallyTick": (19, 20),
    "tallyDone": (27,),
}


def _parse_music_events(source: str) -> tuple[tuple[int, ...], ...]:
    return tuple(
        tuple(int(field) for field in line.split(","))
        for line in source.splitlines()
        if line.strip()
    )


# MIDI note, start tick, duration ticks, APU channel, volume, duty.
MUSIC_TRACKS = {
    "gameOver": (
        0.016666,
        _parse_music_events(
            """
72,0,6,0,15,1
67,0,6,1,15,2
64,0,6,2,12,0
70,6,6,0,15,1
67,6,6,1,15,2
63,6,6,2,12,0
72,12,16,0,15,1
67,12,16,1,15,2
64,12,8,2,12,0
67,36,8,0,15,1
63,36,8,1,15,2
60,36,8,2,12,0
65,44,8,0,15,1
62,44,8,1,15,2
58,44,8,2,12,0
63,52,8,0,15,1
59,52,8,1,15,2
55,52,8,2,12,0
60,60,8,0,15,1
60,60,8,1,15,2
55,60,8,2,12,0
60,68,8,0,15,1
60,68,8,1,15,2
55,68,8,2,12,0
60,76,8,0,15,1
60,76,8,1,15,2
55,76,8,2,12,0
60,84,16,0,15,1
60,84,16,1,15,2
55,84,8,2,12,0
"""
        ),
    ),
    "highScore": (
        0.0208325,
        _parse_music_events(
            """
82,0,4,0,8,2
77,0,4,1,8,2
79,4,4,0,8,2
75,4,4,1,8,2
82,8,4,0,8,2
77,8,4,1,8,2
79,12,4,0,8,2
75,12,4,1,8,2
82,16,4,0,8,2
77,16,4,1,8,2
79,20,4,0,8,2
75,20,4,1,8,2
82,24,4,0,8,2
77,24,4,1,8,2
79,28,4,0,8,2
75,28,4,1,8,2
82,32,4,0,8,2
77,32,4,1,8,2
79,36,4,0,8,2
75,36,4,1,8,2
82,40,4,0,8,2
77,40,4,1,8,2
79,44,4,0,8,2
75,44,4,1,8,2
82,48,4,0,8,2
77,48,4,1,8,2
79,52,4,0,8,2
75,52,4,1,8,2
82,56,4,0,8,2
77,56,4,1,8,2
79,60,4,0,8,2
75,60,4,1,8,2
82,64,4,0,8,2
77,64,4,1,8,2
79,68,4,0,8,2
75,68,4,1,8,2
82,72,4,0,8,2
77,72,4,1,8,2
79,76,4,0,8,2
75,76,4,1,8,2
82,80,4,0,8,2
77,80,4,1,8,2
79,84,4,0,8,2
75,84,4,1,8,2
82,88,4,0,8,2
77,88,4,1,8,2
79,92,4,0,8,2
75,92,4,1,8,2
82,96,4,0,8,2
77,96,4,1,8,2
79,100,4,0,8,2
75,100,4,1,8,2
82,104,4,0,8,2
77,104,4,1,8,2
58,104,8,2,12,0
79,108,4,0,8,2
75,108,4,1,8,2
82,112,4,0,8,2
77,112,4,1,8,2
58,112,8,2,12,0
79,116,4,0,8,2
75,116,4,1,8,2
82,120,4,0,8,2
77,120,4,1,8,2
58,120,8,2,12,0
79,124,4,0,8,2
75,124,4,1,8,2
82,128,4,0,8,2
77,128,4,1,8,2
63,128,12,2,12,0
79,132,4,0,8,2
75,132,4,1,8,2
82,136,4,0,8,2
77,136,4,1,8,2
79,140,4,0,8,2
75,140,4,1,8,2
65,140,4,2,12,0
82,144,4,0,8,2
77,144,4,1,8,2
67,144,24,2,12,0
79,148,4,0,8,2
75,148,4,1,8,2
82,152,4,0,8,2
77,152,4,1,8,2
79,156,4,0,8,2
75,156,4,1,8,2
82,160,4,0,8,2
77,160,4,1,8,2
79,164,4,0,8,2
75,164,4,1,8,2
82,168,4,0,8,2
77,168,4,1,8,2
65,168,8,2,12,0
79,172,4,0,8,2
75,172,4,1,8,2
82,176,4,0,8,2
77,176,4,1,8,2
63,176,8,2,12,0
79,180,4,0,8,2
75,180,4,1,8,2
82,184,4,0,8,2
77,184,4,1,8,2
67,184,8,2,12,0
79,188,4,0,8,2
75,188,4,1,8,2
87,192,4,0,8,2
83,192,4,1,8,2
59,192,12,2,12,0
85,196,4,0,8,2
78,196,4,1,8,2
87,200,4,0,8,2
83,200,4,1,8,2
85,204,4,0,8,2
78,204,4,1,8,2
61,204,4,2,12,0
87,208,4,0,8,2
83,208,4,1,8,2
63,208,24,2,12,0
85,212,4,0,8,2
78,212,4,1,8,2
87,216,4,0,8,2
83,216,4,1,8,2
85,220,4,0,8,2
78,220,4,1,8,2
87,224,4,0,8,2
83,224,4,1,8,2
85,228,4,0,8,2
78,228,4,1,8,2
87,232,4,0,8,2
83,232,4,1,8,2
61,232,8,2,12,0
85,236,4,0,8,2
78,236,4,1,8,2
87,240,4,0,8,2
83,240,4,1,8,2
59,240,8,2,12,0
85,244,4,0,8,2
78,244,4,1,8,2
87,248,4,0,8,2
83,248,4,1,8,2
54,248,8,2,12,0
85,252,4,0,8,2
78,252,4,1,8,2
39,256,4,1,10,2
51,256,48,2,12,0
43,260,4,1,10,2
46,264,4,1,10,2
50,268,4,1,10,2
51,272,4,1,10,2
55,276,4,1,10,2
58,280,4,1,10,2
62,284,4,1,10,2
63,288,4,1,10,2
67,292,4,1,10,2
70,296,4,1,10,2
74,300,4,1,10,2
75,304,4,1,10,2
79,308,4,1,10,2
82,312,4,1,10,2
86,316,4,1,10,2
91,320,4,0,15,2
86,320,4,1,15,2
91,324,4,0,15,2
86,324,4,1,15,2
91,328,4,0,15,2
86,328,4,1,15,2
91,332,4,0,15,2
86,332,4,1,15,2
91,336,4,0,15,2
86,336,4,1,15,2
91,340,4,0,15,2
86,340,4,1,15,2
91,344,4,0,15,2
86,344,4,1,15,2
91,348,4,0,15,2
86,348,4,1,15,2
91,352,4,0,15,2
86,352,4,1,15,2
91,356,4,0,15,2
86,356,4,1,15,2
91,360,4,0,15,2
86,360,4,1,15,2
91,364,4,0,15,2
86,364,4,1,15,2
"""
        ),
    ),
}


@dataclass
class _Slot:
    index: int
    sequence: tuple[int, ...]
    channel: int
    vol_byte: int
    pos: int
    active: bool = True
    duration: int = 0
    saved_duration: int = 0
    volume: int = 0
    frequency: float = 0.0
    period: int = 0
    noise_period: int = 0
    duty: int = 2
    loop_counters: list[int] = field(default_factory=lambda: [0, 0, 0])
    needs_write: bool = False
    use_envelope: bool = False
    envelope_volume: int = 15
    envelope_divider: int = 0
    envelope_period: int = 0
    envelope_loop: bool = False
    envelope_start: bool = False
    sweep_enabled: bool = False
    sweep_period: int = 0
    sweep_negate: bool = False
    sweep_shift: int = 0
    sweep_divider: int = 0


def _note_to_period(note: int) -> int:
    semitone = (note >> 3) & 0x0F
    octave = note & 0x07
    if semitone >= len(NES_PITCH):
        return 0
    return NES_PITCH[semitone] >> octave


def _period_to_frequency(period: int, triangle: bool = False) -> float:
    if period <= 0:
        return 440.0
    return NES_CPU_CLOCK / ((32 if triangle else 16) * (period + 1))


def _noise_table() -> tuple[int, ...]:
    values = []
    shift = 1
    for _ in range(32767):
        feedback = (shift & 1) ^ ((shift >> 1) & 1)
        shift = (shift >> 1) | (feedback << 14)
        values.append(-1 if shift & 1 else 1)
    return tuple(values)


class Audio:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.muted = False
        self.rate = SAMPLE_RATE
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.music: dict[str, pygame.mixer.Sound] = {}
        self.loops: dict[str, pygame.mixer.Sound] = {}
        self.channels: list[pygame.mixer.Channel] = []
        self.engine_channel: pygame.mixer.Channel | None = None
        self.alarm_channel: pygame.mixer.Channel | None = None
        self.bgm_channel: pygame.mixer.Channel | None = None
        self.music_channel: pygame.mixer.Channel | None = None
        self.effect_channels: list[pygame.mixer.Channel] = []
        self.effect_cursor = 0
        self.engine_wanted = False
        self.alarm_wanted = False
        self.noise = _noise_table()
        if not enabled:
            return
        try:
            pygame.mixer.init(frequency=self.rate, size=-16, channels=1, buffer=256)
            pygame.mixer.set_num_channels(16)
            self.channels = [pygame.mixer.Channel(index) for index in range(16)]
            self.engine_channel = self.channels[0]
            self.alarm_channel = self.channels[1]
            self.bgm_channel = self.channels[2]
            self.music_channel = self.channels[3]
            self.effect_channels = self.channels[4:]
            for name, indexes in SOUND_GROUPS.items():
                sound = self._render_event(indexes)
                sound.set_volume(0.85)
                self.sounds[name] = sound
            self.loops["engine"] = self._render_loop(17, 136)
            self.loops["alarm"] = self._render_loop(18, 40)
            for sound in self.loops.values():
                sound.set_volume(0.75)
            for name in MUSIC_TRACKS:
                self.music[name] = self._render_music(name)
        except (pygame.error, OSError, ValueError):
            self.enabled = False

    def _start_slot(self, index: int) -> _Slot | None:
        if index < 0 or index >= len(SOUND_SEQ):
            return None
        sequence = SOUND_SEQ[index]
        if len(sequence) < 5:
            return None
        channel = max(0, min(3, sequence[0] - 1))
        slot = _Slot(
            index=index,
            sequence=sequence,
            channel=channel,
            vol_byte=sequence[1],
            pos=5 if sequence[0] == 4 else 4,
        )
        constant = bool(slot.vol_byte & 0x10)
        slot.use_envelope = not constant
        slot.duty = (slot.vol_byte >> 6) & 3
        if constant:
            slot.volume = slot.vol_byte & 0x0F
        else:
            slot.envelope_period = slot.vol_byte & 0x0F
            slot.envelope_loop = bool(slot.vol_byte & 0x20)
            slot.envelope_volume = 15
            slot.envelope_divider = slot.envelope_period
            slot.envelope_start = True
            slot.volume = 15
        if channel < 2 and sequence[2] & 0x80:
            slot.sweep_enabled = True
            slot.sweep_period = (sequence[2] >> 4) & 7
            slot.sweep_negate = bool(sequence[2] & 0x08)
            slot.sweep_shift = sequence[2] & 7
            slot.sweep_divider = slot.sweep_period
        return slot

    def _update_volume_state(self, slot: _Slot) -> None:
        constant = bool(slot.vol_byte & 0x10)
        slot.use_envelope = not constant
        slot.duty = (slot.vol_byte >> 6) & 3
        if constant:
            slot.volume = slot.vol_byte & 0x0F
        else:
            slot.envelope_period = slot.vol_byte & 0x0F
            slot.envelope_loop = bool(slot.vol_byte & 0x20)

    def _process_slot(self, slot: _Slot) -> None:
        if slot.duration > 0:
            slot.duration -= 1
            if slot.duration > 0:
                return
        safety = 40
        sequence = slot.sequence
        while slot.pos < len(sequence) and safety > 0:
            safety -= 1
            byte = sequence[slot.pos]
            slot.pos += 1
            if byte <= 0x5F:
                slot.period = _note_to_period(byte)
                if slot.channel < 2:
                    slot.frequency = _period_to_frequency(slot.period)
                elif slot.channel == 2:
                    slot.frequency = _period_to_frequency(slot.period, triangle=True)
                else:
                    slot.noise_period = byte & 0x0F
                slot.envelope_start = True
                if slot.sweep_enabled:
                    slot.sweep_divider = slot.sweep_period
                slot.needs_write = True
                if slot.saved_duration > 0 and slot.duration == 0:
                    slot.duration = slot.saved_duration
                break
            if byte == 0x60:
                if slot.saved_duration > 0:
                    slot.duration = slot.saved_duration
                break
            if byte <= 0xE7:
                slot.duration = byte - 0x60
                slot.saved_duration = slot.duration
                continue
            if byte == 0xE8:
                slot.active = False
                break
            if byte == 0xE9:
                if slot.pos < len(sequence):
                    slot.vol_byte = (slot.vol_byte & 0x3F) | sequence[slot.pos]
                    slot.pos += 1
                    self._update_volume_state(slot)
            elif byte == 0xEA:
                if slot.pos < len(sequence):
                    slot.vol_byte = (slot.vol_byte & 0xC0) | sequence[slot.pos]
                    slot.pos += 1
                    self._update_volume_state(slot)
            elif byte == 0xEB:
                if slot.pos < len(sequence):
                    slot.vol_byte = (slot.vol_byte & 0xF0) | sequence[slot.pos]
                    slot.pos += 1
                    self._update_volume_state(slot)
            elif byte == 0xEC:
                if slot.pos < len(sequence):
                    sweep = sequence[slot.pos]
                    slot.pos += 1
                    if slot.channel < 2:
                        slot.sweep_enabled = bool(sweep & 0x80)
                        slot.sweep_period = (sweep >> 4) & 7
                        slot.sweep_negate = bool(sweep & 0x08)
                        slot.sweep_shift = sweep & 7
                        slot.sweep_divider = slot.sweep_period
            elif byte == 0xED:
                slot.pos += 1
            elif byte == 0xEE:
                if slot.pos < len(sequence):
                    slot.vol_byte = sequence[slot.pos]
                    slot.pos += 1
                    self._update_volume_state(slot)
            elif byte == 0xEF:
                slot.loop_counters = [0, 0, 0]
            elif 0xF0 <= byte <= 0xF2:
                if slot.pos + 1 < len(sequence):
                    level = byte - 0xF0
                    repeat = sequence[slot.pos]
                    restart = sequence[slot.pos + 1]
                    slot.pos += 2
                    slot.loop_counters[level] += 1
                    if slot.loop_counters[level] >= repeat:
                        slot.loop_counters[level] = 0
                    else:
                        header = 5 if sequence[0] == 4 else 4
                        slot.pos = header + restart
            elif byte == 0xF9:
                if slot.pos < len(sequence):
                    slot.pos = sequence[slot.pos]
            else:
                slot.pos += 1

    @staticmethod
    def _tick_envelope(slot: _Slot) -> None:
        if not slot.use_envelope:
            return
        for _ in range(3):
            if slot.envelope_start:
                slot.envelope_start = False
                slot.envelope_volume = 15
                slot.envelope_divider = slot.envelope_period
            if slot.envelope_divider > 0:
                slot.envelope_divider -= 1
            else:
                slot.envelope_divider = slot.envelope_period
                if slot.envelope_volume > 0:
                    slot.envelope_volume -= 1
                elif slot.envelope_loop:
                    slot.envelope_volume = 15

    @staticmethod
    def _tick_sweep(slot: _Slot) -> None:
        if not slot.sweep_enabled or slot.channel >= 2 or slot.period <= 0:
            return
        for _ in range(2):
            if slot.sweep_divider > 0:
                slot.sweep_divider -= 1
            else:
                slot.sweep_divider = slot.sweep_period
                if slot.sweep_shift > 0:
                    change = slot.period >> slot.sweep_shift
                    if slot.sweep_negate:
                        next_period = slot.period - change - (1 if slot.channel == 0 else 0)
                    else:
                        next_period = slot.period + change
                    if 0 < next_period < 0x800:
                        slot.period = next_period
                        slot.frequency = _period_to_frequency(next_period)
                        slot.needs_write = True
                    elif next_period >= 0x800:
                        slot.period = 0x7FF
                        slot.frequency = _period_to_frequency(slot.period)
                        slot.needs_write = True

    def _render_event(
        self,
        indexes: tuple[int, ...],
        max_frames: int = 900,
        loop_frames: int | None = None,
    ) -> pygame.mixer.Sound:
        slots = {
            index: slot
            for index in indexes
            if (slot := self._start_slot(index)) is not None
        }
        samples = array("h")
        phases = [0.0, 0.0, 0.0, 0.0]
        noise_positions = [0.0, 0.0, 0.0, 0.0]
        total_frames = loop_frames if loop_frames is not None else max_frames
        for frame in range(total_frames):
            for slot in slots.values():
                self._process_slot(slot)
            for slot in slots.values():
                if slot.active:
                    self._tick_envelope(slot)
                    self._tick_sweep(slot)
            slots = {index: slot for index, slot in slots.items() if slot.active}
            if not slots:
                break
            channels: list[_Slot | None] = [None, None, None, None]
            for index in sorted(slots):
                slot = slots[index]
                if channels[slot.channel] is None:
                    channels[slot.channel] = slot
            start = round(frame * self.rate / FRAME_RATE)
            end = round((frame + 1) * self.rate / FRAME_RATE)
            self._render_block(channels, phases, noise_positions, end - start, samples)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _render_block(
        self,
        channels: list[_Slot | None],
        phases: list[float],
        noise_positions: list[float],
        count: int,
        samples: array,
    ) -> None:
        active = []
        for index, slot in enumerate(channels):
            if slot is None:
                continue
            if index == 3:
                frequency = NES_CPU_CLOCK / NES_NOISE_PERIODS[slot.noise_period & 0x0F]
            else:
                frequency = slot.frequency
            if slot.use_envelope:
                volume = slot.envelope_volume / 15.0
            else:
                volume = slot.volume / 15.0
            active.append((index, frequency, volume, slot.duty))
        for _ in range(count):
            mixed = 0.0
            for index, frequency, volume, duty in active:
                if index < 2:
                    mixed += (1.0 if phases[index] < DUTY_CYCLES[duty & 3] else -1.0) * volume * 0.23
                    phases[index] = (phases[index] + frequency / self.rate) % 1.0
                elif index == 2:
                    triangle = 1.0 - 4.0 * abs(phases[index] - 0.5)
                    mixed += triangle * 0.26
                    phases[index] = (phases[index] + frequency / self.rate) % 1.0
                else:
                    noise_index = int(noise_positions[index]) % len(self.noise)
                    mixed += self.noise[noise_index] * volume * 0.22
                    noise_positions[index] += frequency / self.rate
            samples.append(max(-32767, min(32767, int(mixed * 32767))))

    def _render_loop(self, index: int, frames: int) -> pygame.mixer.Sound:
        return self._render_event((index,), max_frames=frames, loop_frames=frames)

    def _render_music(self, name: str) -> pygame.mixer.Sound:
        tick_seconds, events = MUSIC_TRACKS[name]
        total_ticks = max(start + duration for _, start, duration, _, _, _ in events)
        frames = round((total_ticks * tick_seconds + 0.03) * self.rate)
        mixed = array("f", [0.0]) * frames
        for midi, start_tick, duration_ticks, channel, volume, duty in events:
            frequency = 440.0 * 2.0 ** ((midi - 69) / 12.0)
            start = round(start_tick * tick_seconds * self.rate)
            count = max(1, round(duration_ticks * tick_seconds * self.rate))
            attack = max(1, round(0.006 * self.rate))
            release = max(1, min(round(0.025 * self.rate), count // 3))
            level = 0.24 if channel == 2 else (volume / 15.0) * 0.32
            phase = 0.0
            step = frequency / self.rate
            for index in range(count):
                if index < attack:
                    envelope = index / attack
                elif index >= count - release:
                    envelope = (count - index) / release
                else:
                    envelope = 1.0
                if channel < 2:
                    sample = (
                        1.0 if phase < DUTY_CYCLES[duty & 3] else -1.0
                    ) * level * envelope
                else:
                    sample = (1.0 - 4.0 * abs(phase - 0.5)) * level * envelope
                mixed[start + index] += sample
                phase = (phase + step) % 1.0
        samples = array(
            "h",
            (
                max(-32767, min(32767, int(sample * 32767)))
                for sample in mixed
            ),
        )
        sound = pygame.mixer.Sound(buffer=samples.tobytes())
        sound.set_volume(0.9)
        return sound

    def _play_effect(self, name: str) -> None:
        sound = self.sounds.get(name)
        if not sound or not self.effect_channels:
            return
        channel = self.effect_channels[self.effect_cursor]
        self.effect_cursor = (self.effect_cursor + 1) % len(self.effect_channels)
        channel.play(sound)

    def _play_bgm(self) -> None:
        sound = self.sounds.get("stageStart")
        if sound and self.bgm_channel is not None:
            self.bgm_channel.play(sound)

    def _stop_bgm(self) -> None:
        if self.bgm_channel is not None:
            self.bgm_channel.stop()

    def _play_music(self, name: str) -> None:
        sound = self.music.get(name)
        if sound and self.music_channel is not None:
            self.music_channel.play(sound)

    def _stop_music(self) -> None:
        if self.music_channel is not None:
            self.music_channel.stop()

    def _apply_ambient(self) -> None:
        if not self.enabled or self.muted:
            return
        if self.engine_channel is not None:
            if self.engine_wanted:
                if not self.engine_channel.get_busy():
                    self.engine_channel.play(self.loops["engine"], loops=-1)
            else:
                self.engine_channel.stop()
        if self.alarm_channel is not None:
            if self.alarm_wanted:
                if not self.alarm_channel.get_busy():
                    self.alarm_channel.play(self.loops["alarm"], loops=-1)
            else:
                self.alarm_channel.stop()

    def set_ambient(self, engine: bool, alarm: bool) -> None:
        changed = self.engine_wanted != bool(engine) or self.alarm_wanted != bool(alarm)
        self.engine_wanted = bool(engine)
        self.alarm_wanted = bool(alarm)
        if changed:
            self._apply_ambient()

    def play(self, name: str) -> None:
        if not self.enabled or self.muted:
            return
        if name == "title":
            self._stop_music()
            self._stop_bgm()
            self.engine_wanted = False
            self.alarm_wanted = False
            self._apply_ambient()
            return
        if name == "gameOver" or name == "highScore":
            self._stop_music()
            self._stop_bgm()
            self.engine_wanted = False
            self.alarm_wanted = False
            self._apply_ambient()
            self._play_music(name)
            return
        if name == "stageStart":
            self._stop_music()
            self._stop_bgm()
            self.engine_wanted = False
            self.alarm_wanted = False
            self._apply_ambient()
            self._play_bgm()
            return
        if name == "stageClear" or name == "victory":
            self._stop_music()
            self._stop_bgm()
            self.engine_wanted = False
            self._apply_ambient()
        elif name == "eagleHit":
            self.alarm_wanted = True
            self._apply_ambient()
        self._play_effect(name)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.muted:
            for channel in self.channels:
                channel.stop()
        else:
            self._apply_ambient()
        return self.muted
