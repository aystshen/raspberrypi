import {
  BONUS_ENEMY_INDEXES,
  BULLET_SPEED,
  DIR,
  DIRS,
  ENEMY_SPAWNS,
  ENEMY_TYPES,
  ENEMIES_PER_STAGE,
  FAST_BULLET_SPEED,
  FREEZE_TICKS,
  ICE_SLIDE_PIXELS,
  MAP_CHARS,
  MAX_ENEMIES_1P,
  MAX_ENEMIES_2P,
  PLAYER_PALETTE,
  PLAYER_POINTS,
  PLAYER_SPAWNS,
  PLAYER_START_LIVES,
  POWERUP_POINTS,
  POWERUP_SHIELD_TICKS,
  RESPAWN_TICKS,
  SCREEN,
  SHOVEL_TICKS,
  SPAWN_SHIELD_TICKS,
  SPEED,
  STAGE_COUNT,
  TILE,
  buildEnemyQueue,
  cellIndex,
  isTankBlocking,
  randInt,
  rectsOverlap,
  setTile,
  spawnInterval,
  stageNumber,
  tileAt,
} from "./config.js";
import { STAGE_MAPS } from "./levels.js";
import {
  drawBlinkText,
  drawBullet,
  drawEagle,
  drawEnemyIcon,
  drawExplosion,
  drawFlag,
  drawPlayerIcon,
  drawPowerup,
  drawShield,
  drawSpawnStar,
  drawTank,
  drawTerrainCell,
  drawText,
  drawTitleFrame,
} from "./art.js";

export const GameMode = Object.freeze({
  TITLE: "title",
  INTRO: "intro",
  PLAY: "play",
  PAUSE: "pause",
  CLEAR: "clear",
  GAME_OVER: "gameover",
});

const HIGH_SCORE_KEY = "battleCityLan.highScore";
const DEFAULT_HIGH_SCORE = 20000;
const POWERUP_TYPES = ["helmet", "clock", "shovel", "star", "grenade", "tank"];
const POWERUP_WEIGHTS = [1, 1, 1, 2, 2, 1];
const PAUSE_KEYS = ["KeyP", "Escape"];
const CONFIRM_KEYS = ["Enter", "NumpadEnter", "Space", "KeyJ", "KeyF"];

function readHighScore() {
  try {
    const stored = Number(globalThis.localStorage?.getItem(HIGH_SCORE_KEY));
    return Number.isFinite(stored) && stored > 0 ? Math.max(DEFAULT_HIGH_SCORE, stored) : DEFAULT_HIGH_SCORE;
  } catch {
    return DEFAULT_HIGH_SCORE;
  }
}

function writeHighScore(value) {
  try {
    globalThis.localStorage?.setItem(HIGH_SCORE_KEY, String(Math.trunc(value)));
  } catch {
    return;
  }
}

function padScore(value) {
  return String(Math.max(0, Math.trunc(value))).padStart(6, "0");
}

function padStage(value) {
  return String(value).padStart(2, "0");
}

function parseStage(stage) {
  const source = STAGE_MAPS[stageNumber(stage) - 1];
  const rows = source.split("\n");
  const cells = new Uint8Array(SCREEN.grid * SCREEN.grid);
  let baseX = 12;
  let baseY = 24;
  let foundBase = false;
  for (let row = 0; row < SCREEN.grid; row += 1) {
    const line = rows[row] || "";
    for (let col = 0; col < SCREEN.grid; col += 1) {
      const tile = MAP_CHARS[line[col]] ?? TILE.EMPTY;
      cells[cellIndex(col, row)] = tile;
      if (tile === TILE.BASE) {
        if (!foundBase) {
          baseX = col;
          baseY = row;
          foundBase = true;
        } else {
          baseX = Math.min(baseX, col);
          baseY = Math.min(baseY, row);
        }
      }
    }
  }
  return { cells, base: { x: baseX, y: baseY } };
}

function playerSpawn(id) {
  return PLAYER_SPAWNS[id] || PLAYER_SPAWNS[0];
}

function playerMovementGroups(playerId, playerCount) {
  if (playerId === 0) {
    if (playerCount === 1) {
      return [
        ["ArrowUp", "KeyW"],
        ["ArrowRight", "KeyD"],
        ["ArrowDown", "KeyS"],
        ["ArrowLeft", "KeyA"],
      ];
    }
    return [["ArrowUp"], ["ArrowRight"], ["ArrowDown"], ["ArrowLeft"]];
  }
  return [["KeyW"], ["KeyD"], ["KeyS"], ["KeyA"]];
}

function playerFireKeys(playerId, playerCount) {
  if (playerId === 0) {
    return playerCount === 1 ? ["Space", "KeyJ", "KeyF"] : ["Space", "KeyJ"];
  }
  return ["KeyF", "ShiftLeft", "ShiftRight"];
}

export class Game {
  constructor(audio, { startStage = 1 } = {}) {
    this.audio = audio;
    this.startStage = stageNumber(startStage);
    this.mode = GameMode.TITLE;
    this.menuIndex = 0;
    this.highScore = readHighScore();
    this.runHighScore = this.highScore;
    this.tick = 0;
    this.playerCount = 1;
    this.stage = this.startStage;
    this.score = 0;
    this.lives = [PLAYER_START_LIVES, PLAYER_START_LIVES];
    this.tiers = [0, 0];
    this.players = [];
    this.enemies = [];
    this.bullets = [];
    this.effects = [];
    this.powerup = null;
    this.cells = new Uint8Array(SCREEN.grid * SCREEN.grid);
    this.base = { x: 12, y: 24 };
    this.baseAlive = true;
    this.enemyQueue = [];
    this.killCounts = { basic: 0, fast: 0, power: 0, armor: 0 };
    this.killed = 0;
    this.spawned = 0;
    this.spawnTimer = 0;
    this.spawnPoint = 0;
    this.stageTicks = 0;
    this.introTicks = 0;
    this.clearTicks = 0;
    this.gameOverTicks = 0;
    this.gameOverWaitTicks = 120;
    this.freezeTicks = 0;
    this.shovelTicks = 0;
    this.shovelCells = [];
    this.shovelMap = new Map();
    this.ending = null;
    this.nextBulletId = 1;
  }

  startGame(playerCount) {
    this.playerCount = playerCount;
    this.runHighScore = this.highScore;
    this.score = 0;
    this.lives = [PLAYER_START_LIVES, PLAYER_START_LIVES];
    this.tiers = [0, 0];
    this.stage = this.startStage;
    this.menuIndex = 0;
    this.beginStage(this.stage);
  }

  resetToTitle() {
    this.saveHighScore();
    this.audio.play("title");
    this.mode = GameMode.TITLE;
    this.menuIndex = 0;
    this.stage = this.startStage;
    this.score = 0;
    this.players = [];
    this.enemies = [];
    this.bullets = [];
    this.effects = [];
    this.powerup = null;
    this.ending = null;
    this.playerCount = 1;
  }

  beginStage(stage) {
    this.stage = stageNumber(stage);
    const parsed = parseStage(this.stage);
    this.cells = parsed.cells;
    this.base = parsed.base;
    this.baseAlive = true;
    this.enemies = [];
    this.bullets = [];
    this.effects = [];
    this.powerup = null;
    this.enemyQueue = buildEnemyQueue(this.stage);
    this.killCounts = { basic: 0, fast: 0, power: 0, armor: 0 };
    this.killed = 0;
    this.spawned = 0;
    this.spawnTimer = 0;
    this.spawnPoint = 0;
    this.stageTicks = 0;
    this.introTicks = 0;
    this.clearTicks = 0;
    this.gameOverTicks = 0;
    this.freezeTicks = 0;
    this.shovelTicks = 0;
    this.shovelCells = [];
    this.shovelMap = new Map();
    this.ending = null;
    this.nextBulletId = 1;
    this.players = [];
    for (let id = 0; id < this.playerCount; id += 1) {
      const lives = this.lives[id];
      const spawn = playerSpawn(id);
      const active = lives > 0;
      this.players.push({
        kind: "player",
        id,
        x: spawn.x,
        y: spawn.y,
        dir: DIR.UP,
        active,
        lives,
        tier: this.tiers[id],
        shield: active ? SPAWN_SHIELD_TICKS : 0,
        respawn: 0,
        moveAcc: 0,
        slide: 0,
        stun: 0,
        moving: false,
      });
      if (active) this.addSpawnEffect(spawn.x, spawn.y - 8);
    }
    this.mode = GameMode.INTRO;
    this.audio.play("stageStart");
  }

  update(input) {
    switch (this.mode) {
      case GameMode.TITLE:
        this.tick += 1;
        this.updateTitle(input);
        break;
      case GameMode.INTRO:
        this.tick += 1;
        this.updateIntro();
        break;
      case GameMode.PLAY:
        this.tick += 1;
        this.updatePlay(input);
        break;
      case GameMode.PAUSE:
        this.updatePause(input);
        break;
      case GameMode.CLEAR:
        this.tick += 1;
        this.updateClear();
        break;
      case GameMode.GAME_OVER:
        this.tick += 1;
        this.updateGameOver(input);
        break;
      default:
        break;
    }
  }

  updateTitle(input) {
    if (input.wasPressed("ArrowUp") || input.wasPressed("KeyW")) {
      this.menuIndex = (this.menuIndex + 1) % 2;
      this.audio.play("menu");
    } else if (input.wasPressed("ArrowDown") || input.wasPressed("KeyS")) {
      this.menuIndex = (this.menuIndex + 1) % 2;
      this.audio.play("menu");
    }
    if (CONFIRM_KEYS.some((code) => input.wasPressed(code))) {
      this.audio.play("select");
      this.startGame(this.menuIndex === 0 ? 1 : 2);
    }
  }

  updateIntro() {
    this.updateEffects();
    this.introTicks += 1;
    if (this.introTicks >= 120) {
      this.mode = GameMode.PLAY;
      this.introTicks = 0;
    }
  }

  updatePlay(input) {
    if (this.ending) {
      this.ending.timer -= 1;
      this.updateEffects();
      if (this.ending.timer <= 0) this.enterGameOver();
      return;
    }
    if (PAUSE_KEYS.some((code) => input.wasPressed(code))) {
      this.mode = GameMode.PAUSE;
      this.audio.play("pause");
      return;
    }

    this.stageTicks += 1;
    this.updateTimers();
    this.updatePlayers(input);
    if (this.ending) {
      this.updateEffects();
      return;
    }
    this.updateSpawning();
    this.updateEnemies();
    this.updateBullets();
    this.updatePowerup();
    this.updateEffects();

    if (!this.baseAlive) this.beginEnding("base", 100);
    this.checkPlayersLost();
    if (!this.ending && this.killed >= ENEMIES_PER_STAGE) this.finishStage();
  }

  updatePause(input) {
    if (PAUSE_KEYS.some((code) => input.wasPressed(code))) {
      this.mode = GameMode.PLAY;
      this.audio.play("pause");
    }
  }

  updateClear() {
    this.updateEffects();
    this.clearTicks += 1;
    if (this.clearTicks >= 20 && this.clearTicks < 160 && (this.clearTicks - 20) % 7 === 0) {
      this.audio.play("tallyTick");
    }
    if (this.clearTicks === 162) this.audio.play("tallyDone");
    if (this.clearTicks >= 180) {
      this.beginStage(this.stage + 1);
    }
  }

  updateGameOver(input) {
    this.updateEffects();
    this.gameOverTicks += 1;
    const confirmed = CONFIRM_KEYS.some((code) => input.wasPressed(code));
    if (confirmed || this.gameOverTicks >= this.gameOverWaitTicks) this.resetToTitle();
  }

  updateTimers() {
    if (this.freezeTicks > 0) this.freezeTicks -= 1;
    if (this.shovelTicks > 0) {
      this.shovelTicks -= 1;
      if (this.shovelTicks === 0) this.restoreShovelWall();
    }
  }

  updatePlayers(input) {
    for (const player of this.players) {
      if (!player.active) {
        if (player.respawn > 0) {
          player.respawn -= 1;
          if (player.respawn === 0) this.respawnPlayer(player);
        }
        continue;
      }
      if (player.shield > 0) player.shield -= 1;
      if (player.stun > 0) {
        player.stun -= 1;
        player.moving = false;
        continue;
      }

      const direction = input.direction(playerMovementGroups(player.id, this.playerCount));
      if (direction !== null && direction !== player.dir) {
        this.setTankDirection(player, direction);
        player.slide = 0;
      }

      if (direction !== null) {
        player.moving = this.moveTank(player, player.dir, SPEED.player);
        player.slide = this.isOnIce(player) ? ICE_SLIDE_PIXELS : 0;
      } else if (this.isOnIce(player) && player.slide > 0) {
        player.moving = this.moveTank(player, player.dir, 0.55);
        player.slide = player.moving ? player.slide - 1 : 0;
      } else {
        player.moving = false;
        player.moveAcc = 0;
        player.slide = 0;
      }

      if (playerFireKeys(player.id, this.playerCount).some((code) => input.wasPressed(code))) {
        this.firePlayerBullet(player);
      }
    }
  }

  updateSpawning() {
    if (this.freezeTicks > 0 || this.spawned >= ENEMIES_PER_STAGE) return;
    const maxEnemies = this.playerCount === 2 ? MAX_ENEMIES_2P : MAX_ENEMIES_1P;
    if (this.enemies.length >= maxEnemies) return;
    if (this.spawnTimer > 0) {
      this.spawnTimer -= 1;
      return;
    }

    let spawnIndex = -1;
    for (let offset = 0; offset < ENEMY_SPAWNS.length; offset += 1) {
      const index = (this.spawnPoint + offset) % ENEMY_SPAWNS.length;
      const spawn = ENEMY_SPAWNS[index];
      if (this.spawnAreaClear(spawn.x, 0)) {
        spawnIndex = index;
        break;
      }
    }
    if (spawnIndex < 0) {
      this.spawnTimer = 20;
      return;
    }

    const spawn = ENEMY_SPAWNS[spawnIndex];
    const type = this.enemyQueue[this.spawned] || "basic";
    const spec = ENEMY_TYPES[type];
    this.enemies.push({
      kind: "enemy",
      id: `e${this.spawned}`,
      type,
      x: spawn.x,
      y: spawn.y,
      dir: DIR.DOWN,
      hp: spec.hp,
      active: true,
      dead: false,
      entering: true,
      bonus: BONUS_ENEMY_INDEXES.has(this.spawned),
      flash: 0,
      moveAcc: 0,
      turnCooldown: 20 + randInt(30),
    });
    this.addSpawnEffect(spawn.x, 0);
    this.audio.play("spawn");
    this.spawned += 1;
    this.spawnPoint = (spawnIndex + 1) % ENEMY_SPAWNS.length;
    this.spawnTimer = spawnInterval(this.stage, this.playerCount);
  }

  spawnAreaClear(x, y) {
    const rect = { x, y, w: 16, h: 16 };
    for (const player of this.players) {
      if (player.active && rectsOverlap(rect, { x: player.x, y: player.y, w: 16, h: 16 })) {
        return false;
      }
    }
    for (const enemy of this.enemies) {
      if (!enemy.dead && rectsOverlap(rect, { x: enemy.x, y: enemy.y, w: 16, h: 16 })) {
        return false;
      }
    }
    for (let row = 0; row < 2; row += 1) {
      for (let col = x; col < x + 16; col += 8) {
        if (isTankBlocking(tileAt(this.cells, col / 8, row))) return false;
      }
    }
    return true;
  }

  updateEnemies() {
    this.enemies = this.enemies.filter((enemy) => !enemy.dead);
    for (const enemy of this.enemies) {
      if (enemy.flash > 0) enemy.flash -= 1;
      if (this.freezeTicks > 0) continue;
      const spec = ENEMY_TYPES[enemy.type];
      if (enemy.entering) {
        this.moveTank(enemy, DIR.DOWN, spec.speed);
        if (enemy.y >= 0) enemy.entering = false;
        continue;
      }

      const aligned = enemy.x % 8 === 0 && enemy.y % 8 === 0;
      if (enemy.turnCooldown > 0) enemy.turnCooldown -= 1;
      const moved = this.moveTank(enemy, enemy.dir, spec.speed);
      if (!moved) {
        this.chooseEnemyDirection(enemy, true);
        this.moveTank(enemy, enemy.dir, spec.speed);
      } else if (aligned && enemy.turnCooldown <= 0 && Math.random() < 0.055) {
        this.chooseEnemyDirection(enemy, false);
      }
      if (enemy.turnCooldown <= 0) enemy.turnCooldown = 24 + randInt(34);
      this.tryEnemyShoot(enemy);
    }
  }

  chooseEnemyDirection(enemy, blocked) {
    const valid = [];
    for (let direction = 0; direction < 4; direction += 1) {
      if (this.canStep(enemy, direction)) valid.push(direction);
    }
    if (valid.length === 0) return;

    const phase = this.stageTicks < 600 ? 0 : this.stageTicks < 1800 ? 1 : 2;
    if (phase === 0 && !blocked) {
      this.setTankDirection(enemy, valid[randInt(valid.length)]);
      enemy.turnCooldown = 24 + randInt(34);
      return;
    }

    const target =
      phase === 2 ? this.baseTarget() : this.nearestPlayerTarget(enemy) || this.baseTarget();
    const scored = valid.map((direction) => {
      const vector = DIRS[direction];
      const nx = enemy.x + vector.x * 12;
      const ny = enemy.y + vector.y * 12;
      const distance = Math.abs(nx + 8 - target.x) + Math.abs(ny + 8 - target.y);
      const reversePenalty = direction === (enemy.dir + 2) % 4 ? 18 : 0;
      const continueBonus = direction === enemy.dir ? -8 : 0;
      return { direction, score: distance + reversePenalty + continueBonus };
    });
    scored.sort((a, b) => a.score - b.score);
    const choice =
      !blocked && scored.length > 1 && Math.random() < 0.18 ? scored[1] : scored[0];
    this.setTankDirection(enemy, choice.direction);
    enemy.turnCooldown = 24 + randInt(34);
  }

  tryEnemyShoot(enemy) {
    if (this.freezeTicks > 0) return;
    if (this.bullets.some((bullet) => bullet.owner === "enemy" && bullet.ownerId === enemy.id)) {
      return;
    }
    const target = this.nearestPlayerTarget(enemy) || this.baseTarget();
    const centerX = enemy.x + 8;
    const centerY = enemy.y + 8;
    const alignedX = Math.abs(centerX - target.x) < 12;
    const alignedY = Math.abs(centerY - target.y) < 12;
    const facing =
      (enemy.dir === DIR.UP && target.y < centerY) ||
      (enemy.dir === DIR.DOWN && target.y > centerY) ||
      (enemy.dir === DIR.LEFT && target.x < centerX) ||
      (enemy.dir === DIR.RIGHT && target.x > centerX);
    const aimed = (alignedX || alignedY) && facing;
    const chance = aimed ? 0.065 : 0.022;
    if (Math.random() < chance) this.fireEnemyBullet(enemy);
  }

  nearestPlayerTarget(enemy) {
    let nearest = null;
    let bestDistance = Infinity;
    for (const player of this.players) {
      if (!player.active) continue;
      const distance = Math.abs(player.x - enemy.x) + Math.abs(player.y - enemy.y);
      if (distance < bestDistance) {
        bestDistance = distance;
        nearest = player;
      }
    }
    return nearest ? { x: nearest.x + 8, y: nearest.y + 8 } : null;
  }

  baseTarget() {
    return { x: this.base.x * 8 + 8, y: this.base.y * 8 - 4 };
  }

  updateBullets() {
    for (const bullet of this.bullets) {
      if (bullet.dead) continue;
      let remaining = bullet.speed;
      while (remaining > 0 && !bullet.dead) {
        const step = Math.min(2, remaining);
        const vector = DIRS[bullet.dir];
        bullet.x += vector.x * step;
        bullet.y += vector.y * step;
        remaining -= step;
        this.collideBulletWorld(bullet);
      }
      if (!bullet.dead) this.collideBulletTanks(bullet);
    }
    this.collideBulletPairs();
    this.bullets = this.bullets.filter((bullet) => !bullet.dead);
    this.enemies = this.enemies.filter((enemy) => !enemy.dead);
  }

  collideBulletWorld(bullet) {
    if (bullet.x < -4 || bullet.y < -4 || bullet.x > SCREEN.field + 4 || bullet.y > SCREEN.field + 4) {
      bullet.dead = true;
      return;
    }
    const centerX = bullet.x + 2;
    const centerY = bullet.y + 2;
    const col = Math.floor(centerX / SCREEN.cell);
    const row = Math.floor(centerY / SCREEN.cell);
    const tile = tileAt(this.cells, col, row);
    if (tile === TILE.BASE) {
      bullet.dead = true;
      this.destroyBase();
      return;
    }
    if (tile === TILE.BRICK) {
      this.destroyBrickArea(bullet, col, row);
      bullet.dead = true;
      this.addSpark(centerX, centerY);
      this.audio.play("brick");
      return;
    }
    if (tile === TILE.STEEL) {
      if (bullet.power && bullet.owner === "player") {
        setTile(this.cells, col, row, TILE.EMPTY);
      }
      bullet.dead = true;
      this.addSpark(centerX, centerY);
      this.audio.play("steel");
    }
  }

  destroyBrickArea(bullet, col, row) {
    const vertical = bullet.dir === DIR.UP || bullet.dir === DIR.DOWN;
    const centerX = bullet.x + 2;
    const centerY = bullet.y + 2;
    if (vertical) {
      const other = centerX % 8 < 4 ? col - 1 : col + 1;
      for (const c of [col, other]) {
        if (tileAt(this.cells, c, row) === TILE.BRICK) setTile(this.cells, c, row, TILE.EMPTY);
      }
    } else {
      const other = centerY % 8 < 4 ? row - 1 : row + 1;
      for (const r of [row, other]) {
        if (tileAt(this.cells, col, r) === TILE.BRICK) setTile(this.cells, col, r, TILE.EMPTY);
      }
    }
  }

  collideBulletTanks(bullet) {
    const bulletRect = { x: bullet.x, y: bullet.y, w: 4, h: 4 };
    if (bullet.owner === "player") {
      for (const enemy of this.enemies) {
        if (enemy.dead) continue;
        if (rectsOverlap(bulletRect, { x: enemy.x, y: enemy.y, w: 16, h: 16 })) {
          bullet.dead = true;
          this.damageEnemy(enemy, bullet);
          return;
        }
      }
      for (const player of this.players) {
        if (player.id === bullet.ownerId || !player.active) continue;
        if (rectsOverlap(bulletRect, { x: player.x, y: player.y, w: 16, h: 16 })) {
          bullet.dead = true;
          if (player.shield <= 0) player.stun = 50;
          this.addSpark(bullet.x + 2, bullet.y + 2);
          this.audio.play("steel");
          return;
        }
      }
    } else {
      for (const player of this.players) {
        if (!player.active) continue;
        if (rectsOverlap(bulletRect, { x: player.x, y: player.y, w: 16, h: 16 })) {
          bullet.dead = true;
          if (player.shield > 0) {
            this.addSpark(bullet.x + 2, bullet.y + 2);
            this.audio.play("steel");
          } else {
            this.destroyPlayer(player);
          }
          return;
        }
      }
    }
  }

  collideBulletPairs() {
    for (let i = 0; i < this.bullets.length; i += 1) {
      const first = this.bullets[i];
      if (first.dead) continue;
      for (let j = i + 1; j < this.bullets.length; j += 1) {
        const second = this.bullets[j];
        if (second.dead || first.owner === second.owner) continue;
        if (
          Math.abs(first.x - second.x) < 6 &&
          Math.abs(first.y - second.y) < 6
        ) {
          first.dead = true;
          second.dead = true;
          this.addSpark((first.x + second.x) / 2 + 2, (first.y + second.y) / 2 + 2);
          break;
        }
      }
    }
  }

  firePlayerBullet(player) {
    const speed = player.tier >= 1 ? FAST_BULLET_SPEED : BULLET_SPEED;
    this.addBullet(player, "player", player.id, speed, player.tier >= 3);
    this.audio.play("shoot");
  }

  fireEnemyBullet(enemy) {
    const spec = ENEMY_TYPES[enemy.type];
    this.addBullet(enemy, "enemy", enemy.id, spec.fastBullet ? FAST_BULLET_SPEED : BULLET_SPEED, false);
    this.audio.play("enemyShoot");
  }

  addBullet(tank, owner, ownerId, speed, power) {
    const vector = DIRS[tank.dir];
    this.bullets.push({
      id: this.nextBulletId++,
      x: tank.x + 8 + vector.x * 8 - 2,
      y: tank.y + 8 + vector.y * 8 - 2,
      dir: tank.dir,
      speed,
      power,
      owner,
      ownerId,
      dead: false,
    });
  }

  damageEnemy(enemy, bullet) {
    if (enemy.dead) return;
    if (enemy.hp > 1) {
      enemy.hp -= 1;
      enemy.flash = 12;
      this.addSpark(bullet.x + 2, bullet.y + 2);
      this.audio.play("enemyHit");
      return;
    }
    this.killEnemy(enemy, bullet, true);
  }

  killEnemy(enemy, source, dropPowerup) {
    if (enemy.dead) return;
    enemy.dead = true;
    const spec = ENEMY_TYPES[enemy.type];
    this.killed += 1;
    this.killCounts[enemy.type] += 1;
    this.addScore(spec.score);
    this.addExplosion(enemy.x - 8, enemy.y - 8, 32);
    if (source) this.addScorePopup(String(spec.score), enemy.x + 8, enemy.y);
    if (enemy.bonus && dropPowerup) this.spawnPowerup();
    this.audio.play("entityKill");
  }

  destroyPlayer(player) {
    if (!player.active) return;
    player.active = false;
    player.moving = false;
    player.moveAcc = 0;
    player.slide = 0;
    player.shield = 0;
    player.stun = 0;
    player.lives = Math.max(0, player.lives - 1);
    player.tier = 0;
    this.lives[player.id] = player.lives;
    this.tiers[player.id] = 0;
    player.respawn = player.lives > 0 ? RESPAWN_TICKS : 0;
    this.addExplosion(player.x - 8, player.y - 8, 32);
    this.audio.play("entityKill");
    this.checkPlayersLost();
  }

  respawnPlayer(player) {
    const spawn = playerSpawn(player.id);
    player.x = spawn.x;
    player.y = spawn.y;
    player.dir = DIR.UP;
    player.active = true;
    player.shield = SPAWN_SHIELD_TICKS;
    player.respawn = 0;
    player.moveAcc = 0;
    player.slide = 0;
    player.stun = 0;
    this.addSpawnEffect(spawn.x, spawn.y - 8);
    this.audio.play("spawn");
  }

  checkPlayersLost() {
    if (this.ending) return;
    const lost = this.players.every(
      (player) => player.lives <= 0 && !player.active && player.respawn <= 0,
    );
    if (lost && this.players.length > 0) this.beginEnding("players", 120);
  }

  beginEnding(reason, timer) {
    if (this.ending) return;
    this.ending = { reason, timer };
  }

  enterGameOver() {
    this.mode = GameMode.GAME_OVER;
    this.ending = null;
    this.gameOverTicks = 0;
    const newRecord = this.score > this.runHighScore;
    this.saveHighScore();
    this.gameOverWaitTicks = newRecord ? 480 : 120;
    this.audio.play(newRecord ? "highScore" : "gameOver");
  }

  finishStage() {
    this.mode = GameMode.CLEAR;
    this.clearTicks = 0;
    this.saveHighScore();
    this.audio.play(this.stage >= STAGE_COUNT ? "victory" : "stageClear");
  }

  destroyBase() {
    if (!this.baseAlive) return;
    this.baseAlive = false;
    for (let index = 0; index < this.cells.length; index += 1) {
      if (this.cells[index] === TILE.BASE) this.cells[index] = TILE.BASE_DEAD;
    }
    this.addExplosion(this.base.x * 8 - 8, this.base.y * 8 - 8, 32);
    this.audio.play("eagleHit");
    this.beginEnding("base", 100);
  }

  updatePowerup() {
    if (!this.powerup) return;
    const rect = { x: this.powerup.x, y: this.powerup.y, w: 16, h: 16 };
    for (const player of this.players) {
      if (!player.active) continue;
      if (rectsOverlap(rect, { x: player.x, y: player.y, w: 16, h: 16 })) {
        this.collectPowerup(player, this.powerup);
        this.powerup = null;
        return;
      }
    }
  }

  spawnPowerup() {
    const positions = [];
    for (const y of [48, 96, 144, 192]) {
      for (const x of [48, 96, 144, 192]) {
        if (this.powerupAreaClear(x, y)) positions.push({ x, y });
      }
    }
    if (positions.length === 0) {
      for (let y = 16; y <= 184; y += 8) {
        for (let x = 16; x <= 184; x += 8) {
          if (this.powerupAreaClear(x, y)) positions.push({ x, y });
        }
      }
    }
    const position = positions.length
      ? positions[randInt(positions.length)]
      : { x: 48, y: 48 };
    let roll = Math.random() * 8;
    let type = POWERUP_TYPES[POWERUP_TYPES.length - 1];
    for (let index = 0; index < POWERUP_TYPES.length; index += 1) {
      roll -= POWERUP_WEIGHTS[index];
      if (roll < 0) {
        type = POWERUP_TYPES[index];
        break;
      }
    }
    this.powerup = { x: position.x, y: position.y, type };
    this.audio.play("powerupAppear");
  }

  powerupAreaClear(x, y) {
    const baseRect = {
      x: this.base.x * 8,
      y: this.base.y * 8,
      w: 16,
      h: 16,
    };
    if (rectsOverlap({ x, y, w: 16, h: 16 }, baseRect)) return false;
    for (let row = y; row < y + 16; row += 8) {
      for (let col = x; col < x + 16; col += 8) {
        if (isTankBlocking(tileAt(this.cells, col / 8, row / 8))) return false;
      }
    }
    return true;
  }

  collectPowerup(player, powerup) {
    this.addScore(POWERUP_POINTS);
    this.addScorePopup(String(POWERUP_POINTS), powerup.x + 8, powerup.y);
    this.audio.play("powerup");
    if (powerup.type === "star") {
      if (player.tier < 3) {
        player.tier += 1;
        this.tiers[player.id] = player.tier;
      } else {
        this.addScore(1000);
      }
    } else if (powerup.type === "helmet") {
      player.shield = Math.max(player.shield, POWERUP_SHIELD_TICKS);
    } else if (powerup.type === "clock") {
      this.freezeTicks = FREEZE_TICKS;
    } else if (powerup.type === "shovel") {
      this.activateShovel();
    } else if (powerup.type === "grenade") {
      const targets = [...this.enemies];
      for (const enemy of targets) this.killEnemy(enemy, player, false);
    } else if (powerup.type === "tank") {
      player.lives += 1;
      this.lives[player.id] = player.lives;
      this.audio.play(player.id === 0 ? "life1" : "life2");
    }
  }

  activateShovel() {
    if (!this.baseAlive) return;
    this.shovelTicks = SHOVEL_TICKS;
    for (let row = this.base.y - 1; row <= this.base.y + 1; row += 1) {
      for (let col = this.base.x - 1; col <= this.base.x + 2; col += 1) {
        const tile = tileAt(this.cells, col, row);
        if (tile !== TILE.BRICK && tile !== TILE.STEEL) continue;
        const key = `${col},${row}`;
        if (!this.shovelMap.has(key)) {
          this.shovelCells.push({ col, row, tile });
          this.shovelMap.set(key, tile);
        }
        setTile(this.cells, col, row, TILE.STEEL);
      }
    }
  }

  restoreShovelWall() {
    for (const cell of this.shovelCells) {
      setTile(this.cells, cell.col, cell.row, cell.tile);
    }
    this.shovelCells = [];
    this.shovelMap = new Map();
  }

  updateEffects() {
    this.effects = this.effects.filter((effect) => this.tick - effect.start < effect.duration);
  }

  addExplosion(x, y, size) {
    this.effects.push({
      kind: "explosion",
      x,
      y,
      size,
      start: this.tick,
      duration: 36,
      seed: randInt(997),
    });
  }

  addSpark(x, y) {
    this.effects.push({
      kind: "spark",
      x,
      y,
      start: this.tick,
      duration: 12,
      seed: randInt(97),
    });
  }

  addSpawnEffect(x, y) {
    this.effects.push({
      kind: "spawn",
      x,
      y,
      start: this.tick,
      duration: 48,
    });
  }

  addScorePopup(text, x, y) {
    this.effects.push({
      kind: "text",
      x,
      y,
      text,
      start: this.tick,
      duration: 60,
    });
  }

  addScore(points) {
    this.score += points;
    if (this.score > this.highScore) {
      this.highScore = this.score;
      writeHighScore(this.highScore);
    }
  }

  saveHighScore() {
    if (this.score > this.highScore) this.highScore = this.score;
    this.highScore = Math.max(this.highScore, this.score);
    writeHighScore(this.highScore);
  }

  moveTank(tank, direction, speed) {
    tank.moveAcc = (tank.moveAcc || 0) + speed;
    let moved = false;
    while (tank.moveAcc >= 1) {
      tank.moveAcc -= 1;
      if (!this.tryStep(tank, direction)) {
        tank.moveAcc = 0;
        return moved;
      }
      moved = true;
      if (tank.kind === "enemy" && tank.entering && tank.y >= 0) tank.entering = false;
    }
    return moved;
  }

  tryStep(tank, direction) {
    const vector = DIRS[direction];
    const nx = tank.x + vector.x;
    const ny = tank.y + vector.y;
    if (this.isBlockedAt(tank, nx, ny)) return false;
    tank.x = nx;
    tank.y = ny;
    return true;
  }

  isBlockedAt(tank, x, y) {
    if (x < 0 || x > SCREEN.field - 16 || y > SCREEN.field - 16) return true;
    if (y < 0) {
      return !(tank.kind === "enemy" && tank.entering && y >= -16);
    }
    const left = Math.floor((x + 1) / SCREEN.cell);
    const right = Math.floor((x + 14) / SCREEN.cell);
    const top = Math.floor((y + 1) / SCREEN.cell);
    const bottom = Math.floor((y + 14) / SCREEN.cell);
    for (let row = top; row <= bottom; row += 1) {
      for (let col = left; col <= right; col += 1) {
        if (isTankBlocking(tileAt(this.cells, col, row))) return true;
      }
    }
    return this.tankCollisionAt(tank, x, y);
  }

  tankCollisionAt(tank, x, y) {
    for (const other of this.players) {
      if (other === tank || !other.active) continue;
      if (x < other.x + 16 && x + 16 > other.x && y < other.y + 16 && y + 16 > other.y) {
        return true;
      }
    }
    for (const other of this.enemies) {
      if (other === tank || other.dead) continue;
      if (x < other.x + 16 && x + 16 > other.x && y < other.y + 16 && y + 16 > other.y) {
        return true;
      }
    }
    return false;
  }

  canStep(tank, direction) {
    const vector = DIRS[direction];
    return !this.isBlockedAt(tank, tank.x + vector.x, tank.y + vector.y);
  }

  setTankDirection(tank, direction) {
    if (tank.dir === direction) return;
    if (DIRS[direction].x !== 0) {
      const snappedY = Math.round(tank.y / SCREEN.cell) * SCREEN.cell;
      if (!this.isBlockedAt(tank, tank.x, snappedY)) tank.y = snappedY;
    } else {
      const snappedX = Math.round(tank.x / SCREEN.cell) * SCREEN.cell;
      if (!this.isBlockedAt(tank, snappedX, tank.y)) tank.x = snappedX;
    }
    tank.dir = direction;
    tank.moveAcc = 0;
  }

  isOnIce(tank) {
    const col = Math.floor((tank.x + 8) / SCREEN.cell);
    const row = Math.floor((tank.y + 8) / SCREEN.cell);
    return tileAt(this.cells, col, row) === TILE.ICE;
  }

  render(ctx) {
    if (this.mode === GameMode.TITLE) {
      this.renderTitle(ctx);
      return;
    }
    this.renderWorld(ctx);
    if (this.mode === GameMode.INTRO) this.renderIntro(ctx);
    if (this.mode === GameMode.PAUSE) this.renderPause(ctx);
    if (this.mode === GameMode.CLEAR) this.renderClear(ctx);
    if (this.mode === GameMode.GAME_OVER) this.renderGameOver(ctx);
  }

  renderTitle(ctx) {
    drawTitleFrame(ctx, this.highScore, this.tick);
    drawText(ctx, "1 PLAYER", 102, 146, this.menuIndex === 0 ? "#f2c94c" : "#a3a39b", 1);
    drawText(ctx, "2 PLAYERS", 102, 164, this.menuIndex === 1 ? "#f2c94c" : "#a3a39b", 1);
    drawTank(ctx, 74, 141 + this.menuIndex * 18, DIR.RIGHT, PLAYER_PALETTE, {
      frame: Math.floor(this.tick / 8) % 2,
    });
    drawBlinkText(ctx, "PRESS ENTER", 128, 194, "#f3edda", 1, this.tick, 42);
    drawText(ctx, `STAGE ${padStage(this.startStage)}`, 128, 216, "#8a918c", 1, "center");
    drawText(ctx, "35 STAGES - LOCAL CO-OP", 128, 226, "#676d69", 1, "center");
  }

  renderWorld(ctx) {
    ctx.fillStyle = "#030303";
    ctx.fillRect(0, 0, SCREEN.width, SCREEN.height);
    drawText(ctx, `HI-${padScore(this.highScore)}`, 4, 4, "#e7bc46", 1, "left");
    drawText(
      ctx,
      `${this.playerCount === 2 ? "2P" : "1P"}-${padScore(this.score)}`,
      128,
      4,
      "#ece7d5",
      1,
      "center",
    );
    drawText(ctx, `STAGE ${padStage(this.stage)}`, 252, 4, "#b9c1ba", 1, "right");

    ctx.fillStyle = "#77786f";
    ctx.fillRect(SCREEN.fieldX - 4, SCREEN.fieldY - 4, SCREEN.field + 8, SCREEN.field + 8);
    ctx.fillStyle = "#161714";
    ctx.fillRect(SCREEN.fieldX - 2, SCREEN.fieldY - 2, SCREEN.field + 4, SCREEN.field + 4);
    ctx.fillStyle = "#000";
    ctx.fillRect(SCREEN.fieldX, SCREEN.fieldY, SCREEN.field, SCREEN.field);

    ctx.save();
    ctx.beginPath();
    ctx.rect(SCREEN.fieldX, SCREEN.fieldY, SCREEN.field, SCREEN.field);
    ctx.clip();
    ctx.translate(SCREEN.fieldX, SCREEN.fieldY);
    this.renderField(ctx);
    ctx.restore();

    this.renderHud(ctx);
  }

  renderField(ctx) {
    const blinkShovel = this.shovelTicks > 0 && this.shovelTicks < 240 && Math.floor(this.tick / 32) % 2 === 0;
    for (let row = 0; row < SCREEN.grid; row += 1) {
      for (let col = 0; col < SCREEN.grid; col += 1) {
        let tile = tileAt(this.cells, col, row);
        if (blinkShovel && this.shovelMap.has(`${col},${row}`)) {
          tile = this.shovelMap.get(`${col},${row}`);
        }
        if (tile === TILE.EMPTY || tile === TILE.FOREST || tile === TILE.BASE || tile === TILE.BASE_DEAD) {
          continue;
        }
        drawTerrainCell(ctx, tile, col * 8, row * 8, this.tick, col, row);
      }
    }
    drawEagle(ctx, this.base.x * 8, this.base.y * 8, this.baseAlive, this.tick);

    for (const effect of this.effects) {
      if (effect.kind === "spawn") drawSpawnStar(ctx, effect.x, effect.y, this.tick);
    }

    if (this.powerup) {
      drawPowerup(ctx, this.powerup.x, this.powerup.y, this.powerup.type, this.tick);
    }

    for (const player of this.players) {
      if (!player.active) continue;
      drawTank(ctx, player.x, player.y, player.dir, PLAYER_PALETTE, {
        frame: Math.floor(this.tick / 8) % 2,
      });
      if (player.tier > 0) {
        ctx.fillStyle = "#fff0a0";
        for (let index = 0; index < player.tier; index += 1) {
          ctx.fillRect(player.x + 3 + index * 4, player.y + 13, 2, 2);
        }
      }
      if (player.shield > 0) drawShield(ctx, player.x, player.y, this.tick);
      if (player.stun > 0 && Math.floor(this.tick / 4) % 2 === 0) {
        ctx.fillStyle = "rgba(255,255,255,0.45)";
        ctx.fillRect(player.x, player.y, 16, 16);
      }
    }

    for (const enemy of this.enemies) {
      if (enemy.dead) continue;
      drawTank(ctx, enemy.x, enemy.y, enemy.dir, ENEMY_TYPES[enemy.type], {
        frame: Math.floor(this.tick / 8) % 2,
        flash: enemy.flash > 0,
        bonus: enemy.bonus,
      });
    }

    for (const bullet of this.bullets) {
      if (!bullet.dead) drawBullet(ctx, bullet.x, bullet.y, bullet.dir, bullet.power);
    }

    for (const effect of this.effects) {
      if (effect.kind === "explosion" || effect.kind === "spark") {
        drawExplosion(ctx, effect, this.tick);
      }
    }

    for (let row = 0; row < SCREEN.grid; row += 1) {
      for (let col = 0; col < SCREEN.grid; col += 1) {
        if (tileAt(this.cells, col, row) === TILE.FOREST) {
          drawTerrainCell(ctx, TILE.FOREST, col * 8, row * 8, this.tick, col, row);
        }
      }
    }

    for (const effect of this.effects) {
      if (effect.kind !== "text") continue;
      const age = Math.min(1, (this.tick - effect.start) / effect.duration);
      drawText(
        ctx,
        effect.text,
        effect.x,
        effect.y - Math.floor(age * 12),
        "#f8f3df",
        1,
        "center",
        "#12110e",
      );
    }
  }

  renderHud(ctx) {
    ctx.fillStyle = "#020202";
    ctx.fillRect(SCREEN.hudX, 16, SCREEN.width - SCREEN.hudX, 224);
    ctx.fillStyle = "#3d3e39";
    ctx.fillRect(SCREEN.hudX, 16, 1, 208);
    const remaining = Math.max(0, ENEMIES_PER_STAGE - this.killed);
    for (let index = 0; index < remaining; index += 1) {
      const col = index % 2;
      const row = Math.floor(index / 2);
      drawEnemyIcon(
        ctx,
        SCREEN.hudX + 4 + col * 10,
        26 + row * 9,
        index < this.spawned ? "#babec1" : "#82898c",
        Math.floor(this.tick / 8) % 2,
      );
    }

    for (const player of this.players) {
      const baseY = player.id === 0 ? 147 : 191;
      drawText(ctx, player.id === 0 ? "1P" : "2P", SCREEN.hudX + 2, baseY, player.id === 0 ? "#f0c84e" : "#88c8df", 1);
      const lifeCount = Math.min(player.lives, 4);
      for (let index = 0; index < lifeCount; index += 1) {
        const col = index % 2;
        const row = Math.floor(index / 2);
        drawPlayerIcon(ctx, SCREEN.hudX + 3 + col * 10, baseY + 10 + row * 9, Math.floor(this.tick / 8) % 2);
      }
      if (player.lives > 4) {
        drawText(ctx, String(player.lives), SCREEN.hudX + 2, baseY + 29, "#e6e1cf", 1);
      }
    }
    drawFlag(ctx, SCREEN.hudX + 3, 120, this.stage);
  }

  renderIntro(ctx) {
    const progress = Math.min(1, this.introTicks / 120);
    let grayWidth = 128;
    if (progress < 0.3) grayWidth = Math.ceil((progress / 0.3) * 128);
    if (progress > 0.72) grayWidth = Math.ceil((1 - (progress - 0.72) / 0.28) * 128);
    ctx.fillStyle = "#8c8c88";
    ctx.fillRect(0, 0, grayWidth, SCREEN.height);
    ctx.fillRect(SCREEN.width - grayWidth, 0, grayWidth, SCREEN.height);
    ctx.fillStyle = "#70706b";
    for (let x = 0; x < 256; x += 8) {
      if (x < grayWidth || x > SCREEN.width - grayWidth) ctx.fillRect(x, 0, 1, SCREEN.height);
    }
    if (progress >= 0.3 && progress <= 0.72) {
      ctx.fillStyle = "#8c8c88";
      ctx.fillRect(0, 0, SCREEN.width, SCREEN.height);
      drawText(ctx, "STAGE", 128, 92, "#11110f", 3, "center");
      drawText(ctx, padStage(this.stage), 128, 122, "#11110f", 3, "center");
    }
  }

  renderPause(ctx) {
    ctx.fillStyle = "rgba(0,0,0,0.66)";
    ctx.fillRect(0, 0, SCREEN.width, SCREEN.height);
    drawBlinkText(ctx, "PAUSE", 128, 104, "#e44735", 2, this.tick, 30);
    drawText(ctx, "P / ESC TO RESUME", 128, 142, "#d6d1c1", 1, "center");
  }

  renderClear(ctx) {
    if (this.clearTicks < 18) return;
    ctx.fillStyle = "#020202";
    ctx.fillRect(0, 0, SCREEN.width, SCREEN.height);
    drawText(ctx, "HI-SCORE", 16, 14, "#e6dfc9", 1, "left");
    drawText(ctx, padScore(this.highScore), 240, 14, "#f4c54d", 1, "right");
    drawText(ctx, "STAGE", 16, 40, "#c74432", 1, "left");
    drawText(ctx, padStage(this.stage), 72, 40, "#f4f0df", 1, "left");
    drawText(ctx, "I-PLAYER", 16, 56, "#c74432", 1, "left");
    drawText(ctx, padScore(this.score), 240, 56, "#f4f0df", 1, "right");

    const rows = ["basic", "fast", "power", "armor"];
    rows.forEach((type, index) => {
      const y = 82 + index * 20;
      const spec = ENEMY_TYPES[type];
      drawEnemyIcon(ctx, 52, y - 1, spec.body, Math.floor(this.tick / 8) % 2);
      drawText(ctx, "X", 72, y, "#d5d0c0", 1, "left");
      drawText(ctx, String(this.killCounts[type]).padStart(2, "0"), 86, y, "#f4f0df", 1, "left");
      drawText(ctx, String(this.killCounts[type] * PLAYER_POINTS[type]), 146, y, "#f4f0df", 1, "right");
    });
    ctx.fillStyle = "#64635c";
    ctx.fillRect(48, 168, 128, 1);
    drawText(ctx, "TOTAL", 52, 176, "#e1dbc8", 1, "left");
    drawText(ctx, String(this.killed).padStart(2, "0"), 88, 176, "#f4f0df", 1, "left");
    drawText(ctx, padScore(this.score), 176, 176, "#f4f0df", 1, "right");
    drawBlinkText(ctx, "NEXT STAGE", 128, 210, "#e7b93f", 1, this.tick, 40);
  }

  renderGameOver(ctx) {
    ctx.fillStyle = "rgba(0,0,0,0.72)";
    ctx.fillRect(0, 0, SCREEN.width, SCREEN.height);
    drawBlinkText(ctx, "GAME OVER", 128, 92, "#df4030", 3, this.tick, 36);
    drawText(ctx, `HI-SCORE ${padScore(this.highScore)}`, 128, 142, "#e4deca", 1, "center");
    drawText(ctx, `SCORE ${padScore(this.score)}`, 128, 156, "#b9b7ad", 1, "center");
    drawBlinkText(ctx, "PRESS ENTER", 128, 198, "#e8e2d0", 1, this.tick, 40);
  }
}
