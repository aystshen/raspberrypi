"""Direct Linux framebuffer output for SPI panels that do not support SDL KMS."""

from __future__ import annotations

import mmap
import os
from pathlib import Path

import pygame


class FramebufferError(RuntimeError):
    pass


class Framebuffer:
    def __init__(self, path: Path | str = "/dev/fb0") -> None:
        self.path = Path(path)
        graphics = Path("/sys/class/graphics") / self.path.name
        try:
            virtual_size = (graphics / "virtual_size").read_text().strip()
            self.width, self.height = (int(value) for value in virtual_size.split(","))
            self.bits_per_pixel = int((graphics / "bits_per_pixel").read_text())
            stride_path = graphics / "stride"
            self.stride = (
                int(stride_path.read_text())
                if stride_path.exists()
                else self.width * self.bits_per_pixel // 8
            )
        except (OSError, ValueError) as exc:
            raise FramebufferError(f"Cannot read framebuffer geometry: {exc}") from exc

        if self.bits_per_pixel != 16:
            raise FramebufferError(
                f"Unsupported framebuffer depth: {self.bits_per_pixel} bpp"
            )
        self.bytes_per_pixel = 2
        if self.stride < self.width * self.bytes_per_pixel:
            raise FramebufferError("Framebuffer stride is smaller than the visible width")

        try:
            self._fd = os.open(self.path, os.O_RDWR | os.O_CLOEXEC)
            self._buffer = mmap.mmap(
                self._fd,
                self.stride * self.height,
                mmap.MAP_SHARED,
                mmap.PROT_READ | mmap.PROT_WRITE,
            )
        except OSError as exc:
            raise FramebufferError(f"Cannot open {self.path}: {exc}") from exc

        self._surface = pygame.Surface((self.width, self.height), depth=16)
        if self._surface.get_masks()[:3] != (0xF800, 0x07E0, 0x001F):
            self.close()
            raise FramebufferError("Framebuffer requires RGB565 pixel format")

    def present(self, canvas: pygame.Surface) -> None:
        if canvas.get_size() != (self.width, self.height):
            canvas = pygame.transform.scale(canvas, (self.width, self.height))
        self._surface.blit(canvas, (0, 0))
        raw = self._surface.get_buffer().raw
        row_bytes = self.width * self.bytes_per_pixel
        if self.stride == row_bytes:
            self._buffer[:] = raw
            return
        for row in range(self.height):
            source = row * row_bytes
            target = row * self.stride
            self._buffer[target : target + row_bytes] = raw[source : source + row_bytes]

    def close(self) -> None:
        if getattr(self, "_buffer", None) is not None:
            self._buffer.flush()
            self._buffer.close()
            self._buffer = None
        if getattr(self, "_fd", None) is not None:
            os.close(self._fd)
            self._fd = None

