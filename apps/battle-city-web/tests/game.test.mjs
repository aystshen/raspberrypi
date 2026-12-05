import test from "node:test";
import assert from "node:assert/strict";

import {
  ENEMIES_PER_STAGE,
  PLAYER_START_LIVES,
  STAGE_COUNT,
  TILE,
  buildEnemyQueue,
  tileAt,
} from "../js/config.js";
import { STAGE_MAPS } from "../js/levels.js";
import { Game, GameMode } from "../js/game.js";

class SilentAudio {
  constructor() {
    this.muted = false;
    this.played = [];
  }

  play(name) {
    this.played.push(name);
  }
}

class TestInput {
  constructor() {
    this.pressed = new Set();
    this.down = new Set();
  }

  press(code) {
    this.pressed.add(code);
    this.down.add(code);
  }

  release(code) {
    this.down.delete(code);
  }

  wasPressed(code) {
    return this.pressed.has(code);
  }

  direction(groups) {
    let result = null;
    groups.forEach((codes, direction) => {
      if (codes.some((code) => this.down.has(code))) result = direction;
    });
    return result;
  }

  endTick() {
    this.pressed.clear();
  }
}

function newGame() {
  const audio = new SilentAudio();
  const game = new Game(audio, { startStage: 1 });
  return { game, audio };
}

function enterPlay(game) {
  const input = new TestInput();
  game.startGame(1);
  for (let tick = 0; tick < 120; tick += 1) {
    game.update(input);
    input.endTick();
  }
  assert.equal(game.mode, GameMode.PLAY);
}

test("all 35 stages are valid 26 x 26 maps with a base", () => {
  assert.equal(STAGE_MAPS.length, STAGE_COUNT);
  for (const map of STAGE_MAPS) {
    const rows = map.split("\n");
    assert.equal(rows.length, 26);
    assert.ok(rows.every((row) => row.length === 26));
    assert.ok(map.includes("E"));
  }
});

test("every stage has the original 20-enemy complement", () => {
  for (let stage = 1; stage <= STAGE_COUNT; stage += 1) {
    const queue = buildEnemyQueue(stage);
    assert.equal(queue.length, ENEMIES_PER_STAGE);
    assert.ok(queue.every((type) => ["basic", "fast", "power", "armor"].includes(type)));
  }
});

test("starting a game initializes three lives and enters the stage intro", () => {
  const { game } = newGame();
  game.startGame(1);
  assert.equal(game.mode, GameMode.INTRO);
  assert.equal(game.players.length, 1);
  assert.equal(game.players[0].lives, PLAYER_START_LIVES);
  assert.equal(game.enemyQueue.length, ENEMIES_PER_STAGE);
});

test("stage intro transitions to gameplay and the first enemy spawns", () => {
  const { game } = newGame();
  enterPlay(game);
  game.update(new TestInput());
  assert.equal(game.mode, GameMode.PLAY);
  assert.equal(game.enemies.length, 1);
  assert.equal(game.spawned, 1);
});

test("a shell removes brick cells and stops at the wall", () => {
  const { game } = newGame();
  game.startGame(1);
  assert.equal(tileAt(game.cells, 2, 2), TILE.BRICK);
  const bullet = {
    x: 16,
    y: 16,
    dir: 2,
    speed: 2,
    power: false,
    owner: "player",
    ownerId: 0,
    dead: false,
  };
  game.collideBulletWorld(bullet);
  assert.equal(bullet.dead, true);
  assert.equal(tileAt(game.cells, 2, 2), TILE.EMPTY);
});

test("destroying the eagle ends the stage and schedules game over", () => {
  const { game } = newGame();
  game.startGame(1);
  game.destroyBase();
  assert.equal(game.baseAlive, false);
  assert.equal(game.ending.reason, "base");
  assert.equal(tileAt(game.cells, game.base.x, game.base.y), TILE.BASE_DEAD);
});

test("star upgrades the collecting player and surviving armor takes four hits", () => {
  const { game } = newGame();
  game.startGame(1);
  const player = game.players[0];
  game.collectPowerup(player, { x: 48, y: 48, type: "star" });
  assert.equal(player.tier, 1);
  assert.equal(game.tiers[0], 1);

  const enemy = {
    kind: "enemy",
    id: "armor",
    type: "armor",
    x: 96,
    y: 96,
    hp: 4,
    dead: false,
  };
  game.enemies.push(enemy);
  const bullet = { x: 98, y: 98, owner: "player", ownerId: 0 };
  for (let hit = 0; hit < 3; hit += 1) game.damageEnemy(enemy, bullet);
  assert.equal(enemy.dead, false);
  assert.equal(enemy.hp, 1);
  game.damageEnemy(enemy, bullet);
  assert.equal(enemy.dead, true);
  assert.equal(game.killed, 1);
});

test("shovel converts the eagle wall to steel and restores it on expiry", () => {
  const { game } = newGame();
  game.startGame(1);
  const brick = game.base.x - 1;
  const brickRow = game.base.y - 1;
  assert.equal(tileAt(game.cells, brick, brickRow), TILE.BRICK);
  game.activateShovel();
  assert.equal(tileAt(game.cells, brick, brickRow), TILE.STEEL);
  game.restoreShovelWall();
  assert.equal(tileAt(game.cells, brick, brickRow), TILE.BRICK);
});
