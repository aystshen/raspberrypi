"""Entry point and display loop for the native edition."""

from __future__ import annotations

import argparse
import glob
import os
import sys
from pathlib import Path

import pygame

from .audio import Audio
from .config import TICK_RATE, WINDOW_HEIGHT, WINDOW_WIDTH
from .framebuffer import Framebuffer, FramebufferError
from .game import CLEAR, GAME_OVER, PAUSE, PLAY, TITLE, Game, HighScoreStore, InputSnapshot
from .input import InputController
from .render import Renderer
from .touch_input import (
    EXIT_RECT,
    FIELD_RECT,
    ONE_PLAYER_RECT,
    PAUSE_RECT,
    TWO_PLAYERS_RECT,
    contains,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Battle City native 480x320 edition")
    parser.add_argument("--windowed", action="store_true", help="run in a 480x320 window")
    parser.add_argument(
        "--driver",
        choices=("wayland", "x11", "kmsdrm", "fbcon", "dummy", "auto"),
        default="auto",
    )
    parser.add_argument("--device", help="KMS device such as /dev/dri/card1")
    parser.add_argument("--framebuffer", type=Path, help="render directly to a framebuffer")
    parser.add_argument("--stage", type=int, default=1)
    parser.add_argument("--screenshot", type=Path, help="render a frame and exit")
    parser.add_argument("--scene", choices=("title", "play", "clear", "gameover"), default="play")
    parser.add_argument("--frames", type=int, default=300)
    parser.add_argument("--no-audio", action="store_true")
    parser.add_argument("--highscore", type=Path, help="override the high-score file")
    return parser.parse_args(argv)


def resolve_framebuffer(args: argparse.Namespace) -> Path | None:
    if args.framebuffer:
        return args.framebuffer
    if args.driver != "auto":
        return None
    if os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY"):
        return None
    for path in sorted(glob.glob("/dev/fb*")):
        name_path = Path("/sys/class/graphics") / Path(path).name / "name"
        try:
            name = name_path.read_text().strip().lower()
        except OSError:
            continue
        if "ili9486" in name:
            return Path(path)
    return None


def configure_sdl(
    args: argparse.Namespace, framebuffer: Path | None = None
) -> str | None:
    driver = args.driver
    if args.screenshot:
        driver = "dummy"
    elif framebuffer is not None:
        driver = "dummy"
    elif driver == "auto":
        driver = None
    if driver and not os.environ.get("SDL_VIDEODRIVER"):
        os.environ["SDL_VIDEODRIVER"] = driver
    if args.device:
        os.environ["SDL_VIDEO_KMSDRM_DEVICE"] = args.device
    if not os.environ.get("SDL_VIDEODRIVER"):
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            cards = sorted(glob.glob("/dev/dri/card*"))
            if cards:
                os.environ["SDL_VIDEODRIVER"] = "kmsdrm"
                if not args.device:
                    preferred = "/dev/dri/card1" if "/dev/dri/card1" in cards else cards[0]
                    os.environ["SDL_VIDEO_KMSDRM_DEVICE"] = preferred
            elif Path("/dev/fb0").exists():
                os.environ["SDL_VIDEODRIVER"] = "fbcon"
    return os.environ.get("SDL_VIDEODRIVER")


def make_surface(args: argparse.Namespace) -> tuple[pygame.Surface, pygame.Surface]:
    pygame.display.init()
    flags = 0 if args.windowed else pygame.FULLSCREEN
    if args.screenshot:
        pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        return pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)), pygame.display.get_surface()
    try:
        actual = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), flags)
    except pygame.error:
        if not flags:
            raise
        actual = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.mouse.set_visible(False)
    return pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)), actual


def present(canvas: pygame.Surface, screen: pygame.Surface) -> None:
    if screen.get_size() == canvas.get_size():
        screen.blit(canvas, (0, 0))
    else:
        scaled = pygame.transform.scale(canvas, screen.get_size())
        screen.blit(scaled, (0, 0))
    pygame.display.flip()


def sync_ambient_audio(game: Game, audio: Audio) -> None:
    playing = game.mode == PLAY
    engine = playing and not game.ending and any(
        player.active and player.moving for player in game.players
    )
    alarm = playing and bool(game.ending) and game.ending.get("reason") == "base"
    audio.set_ambient(engine, alarm)


def handle_back_button(game: Game, snapshot: InputSnapshot) -> bool:
    if not snapshot.was_pressed("back"):
        return False
    if game.mode in (TITLE, PAUSE):
        return True
    if game.mode == PLAY:
        snapshot.pressed.add("pause")
    return False


def handle_touch_tap(game: Game, snapshot: InputSnapshot) -> bool:
    position = snapshot.tap_position
    if position is None:
        return False
    if game.mode == TITLE:
        if contains(ONE_PLAYER_RECT, position):
            game.menu_index = 0
        elif contains(TWO_PLAYERS_RECT, position):
            game.menu_index = 1
        snapshot.pressed.add("confirm")
    elif game.mode == PLAY:
        if contains(PAUSE_RECT, position):
            snapshot.pressed.add("pause")
        elif contains(FIELD_RECT, position):
            snapshot.pressed.add("p1_fire")
    elif game.mode == PAUSE:
        if contains(EXIT_RECT, position):
            return True
        snapshot.pressed.add("pause")
    elif game.mode == GAME_OVER:
        snapshot.pressed.add("confirm")
    return False


def merge_pending_presses(
    pending: set[str], snapshot: InputSnapshot
) -> InputSnapshot:
    pending.update(snapshot.pressed)
    return InputSnapshot(held=dict(snapshot.held), pressed=set(pending))


def render_screenshot(args: argparse.Namespace) -> int:
    pygame.init()
    pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    store = HighScoreStore(args.highscore)
    game = Game(audio=None, high_score_store=store, start_stage=args.stage)
    if args.scene != "title":
        game.start_game(1)
        for _ in range(max(0, args.frames)):
            game.update(InputSnapshot())
        if args.scene == "clear":
            game.killed = 20
            game.kill_counts = {"basic": 8, "fast": 5, "power": 4, "armor": 3}
            game.score = 12300
            game.mode = CLEAR
            game.clear_ticks = 64
        elif args.scene == "gameover":
            game.mode = GAME_OVER
            game.game_over_ticks = 80
            game.score = 12300
    else:
        game.tick = 48
    Renderer(canvas).render(game)
    args.screenshot.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(canvas, str(args.screenshot))
    print(f"Wrote {args.screenshot}")
    pygame.quit()
    return 0


def run_game(args: argparse.Namespace) -> int:
    framebuffer_path = resolve_framebuffer(args)
    driver = configure_sdl(args, framebuffer_path)
    pygame.init()
    framebuffer = None
    try:
        if framebuffer_path is not None:
            framebuffer = Framebuffer(framebuffer_path)
            canvas = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
            screen = None
        else:
            canvas, screen = make_surface(args)
    except (pygame.error, FramebufferError) as exc:
        print(f"Display initialization failed ({driver or 'auto'}): {exc}", file=sys.stderr)
        pygame.quit()
        return 2
    audio = Audio(enabled=not args.no_audio)
    store = HighScoreStore(args.highscore)
    game = Game(audio=audio, high_score_store=store, start_stage=args.stage)
    renderer = Renderer(canvas)
    controls = InputController(use_evdev=framebuffer is not None)
    clock = pygame.time.Clock()
    running = True
    accumulator = 0.0
    tick_seconds = 1.0 / TICK_RATE
    pending_presses: set[str] = set()

    while running:
        elapsed = clock.tick(60) / 1000.0
        accumulator = min(accumulator + elapsed, 0.1)
        raw_snapshot = controls.snapshot()
        if handle_touch_tap(game, raw_snapshot):
            running = False
            break
        if handle_back_button(game, raw_snapshot):
            running = False
            break
        if raw_snapshot.was_pressed("mute"):
            audio.toggle_mute()
        snapshot = merge_pending_presses(pending_presses, raw_snapshot)
        steps = 0
        while accumulator >= tick_seconds and steps < 6:
            game.update(snapshot)
            accumulator -= tick_seconds
            steps += 1
            pending_presses.clear()
            snapshot = InputSnapshot(held=dict(snapshot.held))
            if controls.quit_requested:
                running = False
                break
        if controls.quit_requested:
            running = False
        sync_ambient_audio(game, audio)
        renderer.render(game)
        if framebuffer is not None:
            framebuffer.present(canvas)
        else:
            present(canvas, screen)

    game.save_high_score()
    if framebuffer is not None:
        framebuffer.close()
    pygame.quit()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    args.stage = max(1, min(35, args.stage))
    if args.screenshot:
        return render_screenshot(args)
    return run_game(args)


if __name__ == "__main__":
    raise SystemExit(main())
