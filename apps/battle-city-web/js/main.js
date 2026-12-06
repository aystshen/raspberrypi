import { AudioEngine } from "./audio.js";
import { TICK_SECONDS } from "./config.js";
import { Game, GameMode } from "./game.js";

const GAME_KEYS = new Set([
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
  "Space",
  "Enter",
  "NumpadEnter",
  "Escape",
  "KeyW",
  "KeyA",
  "KeyS",
  "KeyD",
  "KeyF",
  "KeyJ",
  "KeyP",
  "ShiftLeft",
  "ShiftRight",
]);

const MUTE_KEY = "battleCityLan.muted";
const CRT_KEY = "battleCityLan.crt";

class InputManager {
  constructor() {
    this.held = new Set();
    this.justPressed = new Set();
    this.order = new Map();
    this.nextOrder = 1;
  }

  press(code) {
    if (this.held.has(code)) return;
    this.held.add(code);
    this.justPressed.add(code);
    this.order.set(code, this.nextOrder);
    this.nextOrder += 1;
  }

  release(code) {
    this.held.delete(code);
  }

  wasPressed(code) {
    return this.justPressed.has(code);
  }

  isHeld(code) {
    return this.held.has(code);
  }

  direction(codeGroups) {
    let result = null;
    let latest = -1;
    codeGroups.forEach((codes, direction) => {
      codes.forEach((code) => {
        if (!this.held.has(code)) return;
        const order = this.order.get(code) || 0;
        if (order > latest) {
          latest = order;
          result = direction;
        }
      });
    });
    return result;
  }

  endTick() {
    this.justPressed.clear();
  }

  clear() {
    this.held.clear();
    this.justPressed.clear();
    this.order.clear();
  }
}

function readBoolean(key, fallback) {
  try {
    const value = globalThis.localStorage?.getItem(key);
    return value === null ? fallback : value === "1";
  } catch {
    return fallback;
  }
}

function writeBoolean(key, value) {
  try {
    globalThis.localStorage?.setItem(key, value ? "1" : "0");
  } catch {
    return;
  }
}

const canvas = document.querySelector("#game");
const context = canvas.getContext("2d", { alpha: false });
context.imageSmoothingEnabled = false;

const muted = readBoolean(MUTE_KEY, false);
const audio = new AudioEngine(muted);
const query = new URLSearchParams(window.location.search);
const requestedStage = Math.max(1, Math.min(35, Number(query.get("stage")) || 1));
const game = new Game(audio, { startStage: requestedStage });
const input = new InputManager();

const soundButton = document.querySelector("#sound-toggle");
const crtButton = document.querySelector("#crt-toggle");
const fullscreenButton = document.querySelector("#fullscreen-toggle");
const connectionLabel = document.querySelector("#connection-label");
const lanAddress = document.querySelector("#lan-address");

function updateSoundButton() {
  soundButton.textContent = audio.muted ? "SOUND OFF" : "SOUND ON";
  soundButton.setAttribute("aria-pressed", String(!audio.muted));
}

function toggleSound() {
  audio.setMuted(!audio.muted);
  writeBoolean(MUTE_KEY, audio.muted);
  updateSoundButton();
}

function syncAmbientAudio() {
  const playing = game.mode === GameMode.PLAY;
  const engine = playing && !game.ending && game.players.some((player) => player.active && player.moving);
  const alarm = playing && game.ending?.reason === "base";
  audio.setAmbient(engine, alarm);
}

function updateCrtButton() {
  crtButton.textContent = document.body.classList.contains("crt-on") ? "CRT ON" : "CRT OFF";
  crtButton.setAttribute("aria-pressed", String(document.body.classList.contains("crt-on")));
}

function toggleCrt() {
  const enabled = !document.body.classList.contains("crt-on");
  document.body.classList.toggle("crt-on", enabled);
  writeBoolean(CRT_KEY, enabled);
  updateCrtButton();
}

function isTouchLayout() {
  return window.matchMedia("(pointer: coarse)").matches || navigator.maxTouchPoints > 0;
}

function updateLayoutMode() {
  document.body.classList.toggle("touch-mode", isTouchLayout() && window.innerWidth < 1000);
  resizeCanvas();
}

function resizeCanvas() {
  const touch = document.body.classList.contains("touch-mode");
  const horizontalPadding = touch ? 18 : 48;
  const verticalReserve = touch ? 356 : 196;
  const availableWidth = Math.max(180, window.innerWidth - horizontalPadding);
  const availableHeight = Math.max(180, window.innerHeight - verticalReserve);
  const fit = Math.min(availableWidth / 256, availableHeight / 240);
  const scale = Math.max(0.75, Math.floor(Math.min(fit, 4) * 20) / 20);
  canvas.style.width = `${Math.round(256 * scale)}px`;
  canvas.style.height = `${Math.round(240 * scale)}px`;
}

document.body.classList.toggle("crt-on", readBoolean(CRT_KEY, true));
updateCrtButton();
updateSoundButton();
updateLayoutMode();

if (window.location.protocol === "file:") {
  connectionLabel.textContent = "LOCAL FILE";
} else if (["localhost", "127.0.0.1"].includes(window.location.hostname)) {
  connectionLabel.textContent = "LOCAL DEV";
} else {
  connectionLabel.textContent = "LAN READY";
}
lanAddress.textContent =
  window.location.protocol === "file:"
    ? "请通过树莓派的局域网地址打开"
    : `局域网地址：${window.location.origin}`;

window.addEventListener("keydown", (event) => {
  if (event.code === "KeyM" && !event.repeat) {
    event.preventDefault();
    audio.unlock();
    toggleSound();
    return;
  }
  if (!GAME_KEYS.has(event.code)) return;
  event.preventDefault();
  audio.unlock();
  if (event.repeat) return;
  input.press(event.code);
});

window.addEventListener("keyup", (event) => {
  if (!GAME_KEYS.has(event.code)) return;
  event.preventDefault();
  input.release(event.code);
});

window.addEventListener("blur", () => input.clear());

const pointerKeys = new Map();

function startActionCode(action) {
  if (action === "start") {
    return game.mode === GameMode.PLAY || game.mode === GameMode.PAUSE ? "KeyP" : "Enter";
  }
  if (action === "fire") return "Space";
  return {
    up: "ArrowUp",
    down: "ArrowDown",
    left: "ArrowLeft",
    right: "ArrowRight",
  }[action];
}

function releasePointer(event) {
  const record = pointerKeys.get(event.pointerId);
  if (!record) return;
  input.release(record.code);
  record.element.classList.remove("is-active");
  pointerKeys.delete(event.pointerId);
}

document.querySelectorAll("[data-action]").forEach((button) => {
  button.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    audio.unlock();
    const code = startActionCode(button.dataset.action);
    if (!code) return;
    audio.unlock();
    input.press(code);
    pointerKeys.set(event.pointerId, { code, element: button });
    button.classList.add("is-active");
    button.setPointerCapture?.(event.pointerId);
  });
  button.addEventListener("pointerup", releasePointer);
  button.addEventListener("pointercancel", releasePointer);
  button.addEventListener("lostpointercapture", releasePointer);
});

soundButton.addEventListener("click", () => {
  audio.unlock();
  toggleSound();
});

crtButton.addEventListener("click", toggleCrt);

fullscreenButton.addEventListener("click", async () => {
  audio.unlock();
  try {
    if (!document.fullscreenElement) {
      await document.documentElement.requestFullscreen();
    } else {
      await document.exitFullscreen();
    }
  } catch {
    fullscreenButton.textContent = "FULLSCREEN N/A";
  }
});

document.addEventListener("fullscreenchange", () => {
  fullscreenButton.textContent = document.fullscreenElement ? "EXIT FULLSCREEN" : "FULLSCREEN";
  resizeCanvas();
});

document.addEventListener("visibilitychange", () => {
  if (document.hidden && game.mode === GameMode.PLAY) {
    game.mode = GameMode.PAUSE;
    input.clear();
  }
});

document.querySelector(".screen-frame").addEventListener("contextmenu", (event) => {
  event.preventDefault();
});

window.addEventListener("resize", resizeCanvas);
window.addEventListener("orientationchange", () => window.setTimeout(resizeCanvas, 80));

if (query.get("autostart") === "1") {
  game.startGame(Number(query.get("players")) === 2 ? 2 : 1);
}

let previous = performance.now();
let accumulator = 0;

function frame(now) {
  const elapsed = Math.min(0.12, Math.max(0, (now - previous) / 1000));
  previous = now;
  accumulator += elapsed;
  let steps = 0;
  while (accumulator >= TICK_SECONDS && steps < 6) {
    game.update(input);
    audio.tick();
    syncAmbientAudio();
    input.endTick();
    accumulator -= TICK_SECONDS;
    steps += 1;
  }
  if (steps === 6) accumulator = 0;
  syncAmbientAudio();

  context.imageSmoothingEnabled = false;
  context.globalAlpha = 1;
  context.globalCompositeOperation = "source-over";
  game.render(context);
  window.requestAnimationFrame(frame);
}

window.requestAnimationFrame(frame);
