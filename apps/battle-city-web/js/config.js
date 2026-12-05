export const TICK_RATE = 60;
export const TICK_SECONDS = 1 / TICK_RATE;

export const SCREEN = Object.freeze({
  width: 256,
  height: 240,
  fieldX: 24,
  fieldY: 16,
  field: 208,
  cell: 8,
  grid: 26,
  hudX: 232,
});

export const DIR = Object.freeze({
  UP: 0,
  RIGHT: 1,
  DOWN: 2,
  LEFT: 3,
});

export const DIRS = Object.freeze([
  Object.freeze({ x: 0, y: -1 }),
  Object.freeze({ x: 1, y: 0 }),
  Object.freeze({ x: 0, y: 1 }),
  Object.freeze({ x: -1, y: 0 }),
]);

export const TILE = Object.freeze({
  EMPTY: 0,
  BRICK: 1,
  STEEL: 2,
  WATER: 3,
  FOREST: 4,
  ICE: 5,
  BASE: 6,
  BASE_DEAD: 7,
});

export const MAP_CHARS = Object.freeze({
  " ": TILE.EMPTY,
  "#": TILE.BRICK,
  "@": TILE.STEEL,
  "~": TILE.WATER,
  "%": TILE.FOREST,
  "-": TILE.ICE,
  E: TILE.BASE,
});

export const SPEED = Object.freeze({
  player: 0.75,
  basic: 0.5,
  fast: 1,
  power: 0.5,
  armor: 0.5,
});

export const BULLET_SPEED = 2;
export const FAST_BULLET_SPEED = 4;
export const PLAYER_START_LIVES = 3;
export const ENEMIES_PER_STAGE = 20;
export const STAGE_COUNT = 35;
export const MAX_ENEMIES_1P = 4;
export const MAX_ENEMIES_2P = 6;
export const SPAWN_SHIELD_TICKS = 192;
export const POWERUP_SHIELD_TICKS = 640;
export const FREEZE_TICKS = 640;
export const SHOVEL_TICKS = 1280;
export const ICE_SLIDE_PIXELS = 28;
export const RESPAWN_TICKS = 60;
export const BONUS_ENEMY_INDEXES = new Set([3, 10, 17]);

export const PLAYER_SPAWNS = Object.freeze([
  Object.freeze({ x: 64, y: 192 }),
  Object.freeze({ x: 128, y: 192 }),
]);

export const ENEMY_SPAWNS = Object.freeze([
  Object.freeze({ x: 0, y: -16 }),
  Object.freeze({ x: 96, y: -16 }),
  Object.freeze({ x: 192, y: -16 }),
]);

export const POWERUP_POINTS = 500;
export const PLAYER_POINTS = Object.freeze({
  basic: 100,
  fast: 200,
  power: 300,
  armor: 400,
});

export const ENEMY_TYPES = Object.freeze({
  basic: Object.freeze({
    name: "basic",
    speed: SPEED.basic,
    hp: 1,
    score: PLAYER_POINTS.basic,
    body: "#c9cdd2",
    light: "#f2f3f4",
    dark: "#60686f",
  }),
  fast: Object.freeze({
    name: "fast",
    speed: SPEED.fast,
    hp: 1,
    score: PLAYER_POINTS.fast,
    body: "#b8cbe0",
    light: "#edf5ff",
    dark: "#4c6074",
  }),
  power: Object.freeze({
    name: "power",
    speed: SPEED.power,
    hp: 1,
    score: PLAYER_POINTS.power,
    body: "#73b85a",
    light: "#c7f0a8",
    dark: "#294d27",
    fastBullet: true,
  }),
  armor: Object.freeze({
    name: "armor",
    speed: SPEED.armor,
    hp: 4,
    score: PLAYER_POINTS.armor,
    body: "#d8c58d",
    light: "#fff0bd",
    dark: "#75683c",
  }),
});

export const PLAYER_PALETTE = Object.freeze({
  body: "#e7b938",
  light: "#fff1a0",
  dark: "#74541c",
  tread: "#4f3d1a",
});

// Authentic 20-tank composition for each of the 35 stages.
export const STAGE_ENEMIES = Object.freeze([
  [18, 2, 0, 0],
  [2, 4, 0, 14],
  [14, 4, 0, 2],
  [10, 5, 2, 3],
  [5, 2, 8, 5],
  [7, 2, 9, 2],
  [3, 4, 6, 7],
  [7, 2, 4, 7],
  [6, 4, 7, 3],
  [12, 2, 4, 2],
  [5, 6, 4, 5],
  [8, 6, 0, 6],
  [8, 8, 0, 4],
  [10, 4, 0, 6],
  [2, 0, 10, 8],
  [16, 0, 2, 2],
  [2, 2, 8, 8],
  [4, 2, 6, 8],
  [4, 8, 4, 4],
  [8, 2, 2, 8],
  [8, 2, 6, 4],
  [8, 6, 2, 4],
  [6, 0, 4, 10],
  [4, 2, 4, 10],
  [2, 8, 0, 10],
  [6, 6, 4, 4],
  [2, 8, 8, 2],
  [2, 1, 15, 2],
  [10, 4, 0, 6],
  [4, 8, 4, 4],
  [3, 8, 6, 3],
  [8, 6, 2, 4],
  [4, 8, 4, 4],
  [4, 10, 0, 6],
  [4, 6, 0, 10],
].map(Object.freeze));

export const ENEMY_ORDER = Object.freeze(["basic", "fast", "power", "armor"]);

export function stageNumber(value = 1) {
  const n = Math.trunc(Number(value)) || 1;
  return ((n - 1) % STAGE_COUNT + STAGE_COUNT) % STAGE_COUNT + 1;
}

export function spawnInterval(stage, playerCount = 1) {
  const base = 190 - 4 * Math.min(stageNumber(stage), STAGE_COUNT);
  return Math.max(42, base - (playerCount === 2 ? 20 : 0));
}

export function buildEnemyQueue(stage) {
  const mix = STAGE_ENEMIES[stageNumber(stage) - 1];
  const queue = [];
  mix.forEach((count, index) => {
    for (let i = 0; i < count; i += 1) queue.push(ENEMY_ORDER[index]);
  });
  return queue;
}

export function isTankBlocking(tile) {
  return (
    tile === TILE.BRICK ||
    tile === TILE.STEEL ||
    tile === TILE.WATER ||
    tile === TILE.BASE ||
    tile === TILE.BASE_DEAD
  );
}

export function cellIndex(col, row) {
  return row * SCREEN.grid + col;
}

export function tileAt(cells, col, row) {
  if (col < 0 || row < 0 || col >= SCREEN.grid || row >= SCREEN.grid) {
    return TILE.STEEL;
  }
  return cells[cellIndex(col, row)];
}

export function setTile(cells, col, row, tile) {
  if (col < 0 || row < 0 || col >= SCREEN.grid || row >= SCREEN.grid) return;
  cells[cellIndex(col, row)] = tile;
}

export function rectsOverlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function randInt(maxExclusive) {
  return Math.floor(Math.random() * maxExclusive);
}

export function pickOne(list) {
  return list[randInt(list.length)];
}
