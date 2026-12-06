"""Small synthesized sound engine; silently disables itself without audio hardware."""

from __future__ import annotations

import math
import random
from array import array

import pygame

SOUND_SPECS = {
    "shoot": (0.055, 880.0, 880.0, 0.20, False),
    "enemyShoot": (0.05, 420.0, 330.0, 0.15, False),
    "brick": (0.055, 180.0, 90.0, 0.22, True),
    "steel": (0.035, 1400.0, 1100.0, 0.18, False),
    "explosion": (0.26, 120.0, 45.0, 0.30, True),
    "spawn": (0.20, 300.0, 900.0, 0.18, False),
    "menu": (0.035, 660.0, 660.0, 0.12, False),
    "select": (0.10, 520.0, 1040.0, 0.18, False),
    "pause": (0.09, 500.0, 260.0, 0.15, False),
    "powerup": (0.13, 620.0, 1240.0, 0.20, False),
    "freeze": (0.18, 1200.0, 480.0, 0.16, False),
    "shovel": (0.13, 360.0, 720.0, 0.17, False),
    "life": (0.18, 660.0, 1320.0, 0.20, False),
    "stageStart": (0.35, 220.0, 660.0, 0.18, False),
    "stageClear": (0.50, 440.0, 1320.0, 0.20, False),
    "gameOver": (0.60, 300.0, 90.0, 0.20, False),
    "enemyHit": (0.04, 950.0, 600.0, 0.16, False),
    "playerDeath": (0.45, 260.0, 55.0, 0.24, True),
}


class Audio:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.muted = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.rate = 22050
        if not enabled:
            return
        try:
            pygame.mixer.init(frequency=self.rate, size=-16, channels=1, buffer=256)
            for name, spec in SOUND_SPECS.items():
                self.sounds[name] = self._make_sound(*spec)
        except (pygame.error, OSError):
            self.enabled = False

    def _make_sound(
        self,
        duration: float,
        start_freq: float,
        end_freq: float,
        volume: float,
        noisy: bool,
    ) -> pygame.mixer.Sound:
        count = max(1, int(self.rate * duration))
        samples = array("h")
        rng = random.Random(int(start_freq * 17 + end_freq))
        phase = 0.0
        last_noise = 0
        for index in range(count):
            progress = index / count
            freq = start_freq + (end_freq - start_freq) * progress
            phase += freq / self.rate
            if noisy:
                if index % 17 == 0:
                    last_noise = rng.randint(-32767, 32767)
                sample = last_noise
            else:
                sample = 32767 if phase % 1.0 < 0.5 else -32767
            envelope = (1.0 - progress) ** 1.6
            samples.append(int(sample * volume * envelope))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play(self, name: str) -> None:
        if not self.enabled or self.muted:
            return
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted
