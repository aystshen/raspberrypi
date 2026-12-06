const NES_CPU_CLOCK = 1789773;
const NES_PITCH = [2034, 1920, 1812, 1710, 1603, 1524, 1438, 1358, 1282, 1210, 1142, 1078];
const NES_NOISE_PERIODS = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068];
const APU_SLOT_COUNT = 28;

// Register streams recovered from the original game's sound engine. Each stream
// starts with a channel selector, duty/volume, sweep, and timer-high byte.
const SOUND_SEQ = [
  [0x02, 0x82, 0x7f, 0x40, 0x64, 0x1b, 0x2b, 0x3b, 0x1c, 0x2c, 0x3c, 0x6c, 0x53, 0xe8],
  [0x01, 0x81, 0x7f, 0x40, 0xef, 0x68, 0x1b, 0x2b, 0x33, 0xf0, 0x02, 0x06, 0x33, 0x43, 0x53, 0xf0, 0x02, 0x0c, 0x43, 0x53, 0x04, 0xf0, 0x02, 0x12, 0x5b, 0x0c, 0x1c, 0xf0, 0x02, 0x18, 0x78, 0x1c, 0x68, 0x1c, 0x1c, 0x1c, 0x78, 0x1c, 0xe8],
  [0x03, 0x10, 0x7f, 0x08, 0x78, 0x1a, 0x68, 0x1a, 0xf1, 0x03, 0x07, 0x78, 0x32, 0x68, 0x32, 0xf1, 0x03, 0x0e, 0x78, 0x42, 0x68, 0x42, 0xf1, 0x03, 0x15, 0x5a, 0xf1, 0x03, 0x19, 0x0b, 0xf1, 0x03, 0x1d, 0x78, 0x52, 0x68, 0x52, 0xf1, 0x03, 0x24, 0x78, 0x52, 0xe8],
  [0x02, 0x81, 0x7f, 0x40, 0x78, 0x51, 0x68, 0x51, 0xf2, 0x03, 0x07, 0x78, 0x0a, 0x68, 0x0a, 0xf2, 0x03, 0x0e, 0x78, 0x1a, 0x68, 0x1a, 0xf2, 0x03, 0x15, 0x32, 0xf2, 0x03, 0x19, 0x42, 0xf2, 0x03, 0x1d, 0x78, 0x3a, 0x68, 0x3a, 0xf2, 0x03, 0x24, 0x78, 0x3a, 0xe8],
  [0x01, 0xa0, 0x7f, 0x40, 0x66, 0x1c, 0x3c, 0x1c, 0x53, 0x1c, 0x3c, 0x05, 0x72, 0x54, 0xe8],
  [0x02, 0x90, 0x7f, 0x40, 0x62, 0x38, 0x66, 0xea, 0x20, 0x3b, 0x53, 0x3b, 0x1b, 0x3b, 0x53, 0x1c, 0x6a, 0x14, 0xe8],
  [0x02, 0x80, 0x7f, 0x40, 0x63, 0x52, 0x1b, 0x3b, 0x53, 0x4a, 0x13, 0x33, 0x4b, 0x1b, 0x3b, 0x53, 0x1c, 0x3c, 0xe8],
  [0x04, 0x1f, 0x7f, 0x30, 0x0a, 0x62, 0x49, 0x49, 0xea, 0x1e, 0x49, 0x49, 0xea, 0x1d, 0x49, 0x49, 0xea, 0x1c, 0x49, 0x49, 0xea, 0x1b, 0x49, 0x49, 0xea, 0x1a, 0x49, 0xea, 0x19, 0x49, 0xea, 0x18, 0x49, 0xe8],
  [0x02, 0x1f, 0x7f, 0x30, 0x62, 0x00, 0x01, 0x00, 0xea, 0x1e, 0x01, 0x00, 0xea, 0x1d, 0x01, 0x00, 0x01, 0x00, 0xea, 0x1c, 0x01, 0xea, 0x1b, 0x00, 0xea, 0x1a, 0x01, 0xea, 0x19, 0x00, 0xe8],
  [0x02, 0x60, 0x7f, 0x40, 0x64, 0x52, 0x3a, 0x52, 0x03, 0x52, 0x03, 0x13, 0x1b, 0xe8],
  [0x04, 0x1f, 0x7f, 0x40, 0x0a, 0x62, 0x51, 0xea, 0x1e, 0x51, 0xea, 0x08, 0x6a, 0x51, 0xe8],
  [0x02, 0x20, 0x7f, 0x30, 0x63, 0x1a, 0x12, 0x51, 0x31, 0x19, 0x11, 0x50, 0x30, 0x18, 0xe8],
  [0x03, 0x07, 0x7f, 0x08, 0x61, 0x3a, 0x13, 0x22, 0xe8],
  [0x02, 0xd5, 0x7f, 0x00, 0x62, 0x1c, 0x1d, 0xe8],
  [0x02, 0x40, 0x7f, 0x00, 0x61, 0x3d, 0x62, 0x45, 0xea, 0x10, 0x28, 0xe8],
  [0x01, 0x8f, 0x82, 0x10, 0x6f, 0x2c, 0xe8],
  [0x01, 0x1f, 0x7f, 0x28, 0x61, 0x22, 0x42, 0x5a, 0x1b, 0xe8],
  [0x02, 0x80, 0x94, 0x48, 0x62, 0x40, 0x48, 0xf9, 0x05, 0xe8],
  [0x02, 0x8c, 0x94, 0x40, 0x61, 0x10, 0x64, 0x18, 0xf9, 0x05, 0xe8],
  [0x02, 0x80, 0x7f, 0x18, 0x61, 0x39, 0xe8],
  [0x04, 0x00, 0x7f, 0x28, 0x0a, 0x61, 0x28, 0xe8],
  [0x01, 0xb8, 0x7f, 0x40, 0xef, 0x65, 0x0c, 0x53, 0xf0, 0x0c, 0x05, 0x0c, 0x53, 0xf0, 0x0c, 0x0b, 0x34, 0x24, 0xf0, 0x08, 0x10, 0xea, 0x30, 0xb0, 0x50, 0xea, 0x20, 0x9c, 0x54, 0xe8],
  [0x02, 0xb8, 0x7f, 0x40, 0x65, 0x43, 0x33, 0xf1, 0x0c, 0x04, 0x43, 0x33, 0xf1, 0x0c, 0x0a, 0x14, 0x4b, 0xf1, 0x08, 0x0f, 0xea, 0x3a, 0x30, 0x50, 0x09, 0x29, 0x31, 0x51, 0x0a, 0x2a, 0x32, 0x52, 0x0b, 0x2b, 0x33, 0x53, 0x0c, 0x2c, 0x9c, 0xea, 0x20, 0x2c, 0xe8],
  [0x03, 0x00, 0x7f, 0x08, 0xa1, 0x01, 0x01, 0xee, 0x15, 0x6a, 0x0b, 0x0b, 0x0b, 0xee, 0x22, 0x6f, 0x33, 0x65, 0x43, 0x7e, 0xee, 0x33, 0x53, 0x6a, 0xee, 0x15, 0x43, 0x33, 0x53, 0x6f, 0xee, 0x22, 0x13, 0x65, 0x23, 0x7e, 0xee, 0x33, 0x33, 0x6a, 0xee, 0x15, 0x23, 0x13, 0x4a, 0x9c, 0xee, 0xff, 0x32, 0xe8],
  [0x01, 0x42, 0x7f, 0x40, 0x66, 0x1b, 0x0b, 0x78, 0x1b, 0x68, 0x52, 0x42, 0x32, 0x1a, 0x1a, 0x1a, 0x78, 0x1a, 0xe8],
  [0x02, 0x82, 0x7f, 0x40, 0x66, 0x52, 0x52, 0x78, 0x52, 0x68, 0x32, 0x2a, 0x12, 0x1a, 0x1a, 0x1a, 0x78, 0x1a, 0xe8],
  [0x03, 0x10, 0x7f, 0x08, 0x66, 0x3b, 0x33, 0x78, 0x3b, 0x68, 0x1b, 0x0b, 0x52, 0x52, 0x52, 0x52, 0x78, 0x52, 0xe8],
  [0x02, 0x82, 0x7f, 0x40, 0x63, 0x53, 0x1b, 0x1c, 0x3b, 0x3c, 0x53, 0x6a, 0x54, 0xe8],
];

const SND = Object.freeze({
  PAUSE: 0,
  BGM_SQ1: 1,
  BGM_TRI: 2,
  BGM_SQ2: 3,
  LIFE_UP_P1: 4,
  LIFE_UP_P2: 5,
  POWERUP_COLLECT: 6,
  EXPLOSION: 7,
  POWERUP_APPEAR: 9,
  ENTITY_KILL: 10,
  EAGLE_HIT: 11,
  BRICK_HIT: 12,
  STEEL_HIT: 13,
  ARMOR_HIT: 14,
  PLAYER_FIRE: 15,
  ENEMY_FIRE: 16,
  TANK_ENGINE: 17,
  EAGLE_ALARM: 18,
  TALLY_TICK: 19,
  TALLY_TICK2: 20,
  STAGE_CLEAR1: 21,
  STAGE_CLEAR2: 22,
  STAGE_CLEAR3: 23,
  VICTORY1: 24,
  VICTORY2: 25,
  VICTORY3: 26,
  TALLY_DONE: 27,
});

const SOUND_GROUPS = Object.freeze({
  pause: [SND.PAUSE],
  stageStart: [SND.BGM_SQ1, SND.BGM_TRI, SND.BGM_SQ2],
  shoot: [SND.PLAYER_FIRE],
  enemyShoot: [SND.ENEMY_FIRE],
  brick: [SND.BRICK_HIT],
  steel: [SND.STEEL_HIT],
  enemyHit: [SND.ARMOR_HIT],
  armorHit: [SND.ARMOR_HIT],
  entityKill: [SND.ENTITY_KILL, SND.EXPLOSION],
  explosion: [SND.EXPLOSION],
  playerDeath: [SND.ENTITY_KILL, SND.EXPLOSION],
  eagleHit: [SND.EAGLE_HIT],
  powerupAppear: [SND.POWERUP_APPEAR],
  powerup: [SND.POWERUP_COLLECT],
  life: [SND.LIFE_UP_P1],
  life1: [SND.LIFE_UP_P1],
  life2: [SND.LIFE_UP_P2],
  stageClear: [SND.STAGE_CLEAR1, SND.STAGE_CLEAR2, SND.STAGE_CLEAR3],
  victory: [SND.VICTORY1, SND.VICTORY2, SND.VICTORY3],
  tallyTick: [SND.TALLY_TICK, SND.TALLY_TICK2],
  tallyDone: [SND.TALLY_DONE],
});

// MIDI note, start tick, duration ticks, APU channel, volume, duty.
const MUSIC_TRACKS = Object.freeze({
  gameOver: {
    tickSeconds: 0.016666,
    events: [
      [72, 0, 6, 0, 15, 1], [67, 0, 6, 1, 15, 2], [64, 0, 6, 2, 12, 0],
      [70, 6, 6, 0, 15, 1], [67, 6, 6, 1, 15, 2], [63, 6, 6, 2, 12, 0],
      [72, 12, 16, 0, 15, 1], [67, 12, 16, 1, 15, 2], [64, 12, 8, 2, 12, 0],
      [67, 36, 8, 0, 15, 1], [63, 36, 8, 1, 15, 2], [60, 36, 8, 2, 12, 0],
      [65, 44, 8, 0, 15, 1], [62, 44, 8, 1, 15, 2], [58, 44, 8, 2, 12, 0],
      [63, 52, 8, 0, 15, 1], [59, 52, 8, 1, 15, 2], [55, 52, 8, 2, 12, 0],
      [60, 60, 8, 0, 15, 1], [60, 60, 8, 1, 15, 2], [55, 60, 8, 2, 12, 0],
      [60, 68, 8, 0, 15, 1], [60, 68, 8, 1, 15, 2], [55, 68, 8, 2, 12, 0],
      [60, 76, 8, 0, 15, 1], [60, 76, 8, 1, 15, 2], [55, 76, 8, 2, 12, 0],
      [60, 84, 16, 0, 15, 1], [60, 84, 16, 1, 15, 2], [55, 84, 8, 2, 12, 0],
    ],
  },
  highScore: {
    tickSeconds: 0.0208325,
    events: [
      [82, 0, 4, 0, 8, 2], [77, 0, 4, 1, 8, 2], [79, 4, 4, 0, 8, 2],
      [75, 4, 4, 1, 8, 2], [82, 8, 4, 0, 8, 2], [77, 8, 4, 1, 8, 2],
      [79, 12, 4, 0, 8, 2], [75, 12, 4, 1, 8, 2], [82, 16, 4, 0, 8, 2],
      [77, 16, 4, 1, 8, 2], [79, 20, 4, 0, 8, 2], [75, 20, 4, 1, 8, 2],
      [82, 24, 4, 0, 8, 2], [77, 24, 4, 1, 8, 2], [79, 28, 4, 0, 8, 2],
      [75, 28, 4, 1, 8, 2], [82, 32, 4, 0, 8, 2], [77, 32, 4, 1, 8, 2],
      [79, 36, 4, 0, 8, 2], [75, 36, 4, 1, 8, 2], [82, 40, 4, 0, 8, 2],
      [77, 40, 4, 1, 8, 2], [79, 44, 4, 0, 8, 2], [75, 44, 4, 1, 8, 2],
      [82, 48, 4, 0, 8, 2], [77, 48, 4, 1, 8, 2], [79, 52, 4, 0, 8, 2],
      [75, 52, 4, 1, 8, 2], [82, 56, 4, 0, 8, 2], [77, 56, 4, 1, 8, 2],
      [79, 60, 4, 0, 8, 2], [75, 60, 4, 1, 8, 2], [82, 64, 4, 0, 8, 2],
      [77, 64, 4, 1, 8, 2], [79, 68, 4, 0, 8, 2], [75, 68, 4, 1, 8, 2],
      [82, 72, 4, 0, 8, 2], [77, 72, 4, 1, 8, 2], [79, 76, 4, 0, 8, 2],
      [75, 76, 4, 1, 8, 2], [82, 80, 4, 0, 8, 2], [77, 80, 4, 1, 8, 2],
      [79, 84, 4, 0, 8, 2], [75, 84, 4, 1, 8, 2], [82, 88, 4, 0, 8, 2],
      [77, 88, 4, 1, 8, 2], [79, 92, 4, 0, 8, 2], [75, 92, 4, 1, 8, 2],
      [82, 96, 4, 0, 8, 2], [77, 96, 4, 1, 8, 2], [79, 100, 4, 0, 8, 2],
      [75, 100, 4, 1, 8, 2], [82, 104, 4, 0, 8, 2], [77, 104, 4, 1, 8, 2],
      [58, 104, 8, 2, 12, 0], [79, 108, 4, 0, 8, 2], [75, 108, 4, 1, 8, 2],
      [82, 112, 4, 0, 8, 2], [77, 112, 4, 1, 8, 2], [58, 112, 8, 2, 12, 0],
      [79, 116, 4, 0, 8, 2], [75, 116, 4, 1, 8, 2], [82, 120, 4, 0, 8, 2],
      [77, 120, 4, 1, 8, 2], [58, 120, 8, 2, 12, 0], [79, 124, 4, 0, 8, 2],
      [75, 124, 4, 1, 8, 2], [82, 128, 4, 0, 8, 2], [77, 128, 4, 1, 8, 2],
      [63, 128, 12, 2, 12, 0], [79, 132, 4, 0, 8, 2], [75, 132, 4, 1, 8, 2],
      [82, 136, 4, 0, 8, 2], [77, 136, 4, 1, 8, 2], [79, 140, 4, 0, 8, 2],
      [75, 140, 4, 1, 8, 2], [65, 140, 4, 2, 12, 0], [82, 144, 4, 0, 8, 2],
      [77, 144, 4, 1, 8, 2], [67, 144, 24, 2, 12, 0], [79, 148, 4, 0, 8, 2],
      [75, 148, 4, 1, 8, 2], [82, 152, 4, 0, 8, 2], [77, 152, 4, 1, 8, 2],
      [79, 156, 4, 0, 8, 2], [75, 156, 4, 1, 8, 2], [82, 160, 4, 0, 8, 2],
      [77, 160, 4, 1, 8, 2], [79, 164, 4, 0, 8, 2], [75, 164, 4, 1, 8, 2],
      [82, 168, 4, 0, 8, 2], [77, 168, 4, 1, 8, 2], [65, 168, 8, 2, 12, 0],
      [79, 172, 4, 0, 8, 2], [75, 172, 4, 1, 8, 2], [82, 176, 4, 0, 8, 2],
      [77, 176, 4, 1, 8, 2], [63, 176, 8, 2, 12, 0], [79, 180, 4, 0, 8, 2],
      [75, 180, 4, 1, 8, 2], [82, 184, 4, 0, 8, 2], [77, 184, 4, 1, 8, 2],
      [67, 184, 8, 2, 12, 0], [79, 188, 4, 0, 8, 2], [75, 188, 4, 1, 8, 2],
      [87, 192, 4, 0, 8, 2], [83, 192, 4, 1, 8, 2], [59, 192, 12, 2, 12, 0],
      [85, 196, 4, 0, 8, 2], [78, 196, 4, 1, 8, 2], [87, 200, 4, 0, 8, 2],
      [83, 200, 4, 1, 8, 2], [85, 204, 4, 0, 8, 2], [78, 204, 4, 1, 8, 2],
      [61, 204, 4, 2, 12, 0], [87, 208, 4, 0, 8, 2], [83, 208, 4, 1, 8, 2],
      [63, 208, 24, 2, 12, 0], [85, 212, 4, 0, 8, 2], [78, 212, 4, 1, 8, 2],
      [87, 216, 4, 0, 8, 2], [83, 216, 4, 1, 8, 2], [85, 220, 4, 0, 8, 2],
      [78, 220, 4, 1, 8, 2], [87, 224, 4, 0, 8, 2], [83, 224, 4, 1, 8, 2],
      [85, 228, 4, 0, 8, 2], [78, 228, 4, 1, 8, 2], [87, 232, 4, 0, 8, 2],
      [83, 232, 4, 1, 8, 2], [61, 232, 8, 2, 12, 0], [85, 236, 4, 0, 8, 2],
      [78, 236, 4, 1, 8, 2], [87, 240, 4, 0, 8, 2], [83, 240, 4, 1, 8, 2],
      [59, 240, 8, 2, 12, 0], [85, 244, 4, 0, 8, 2], [78, 244, 4, 1, 8, 2],
      [87, 248, 4, 0, 8, 2], [83, 248, 4, 1, 8, 2], [54, 248, 8, 2, 12, 0],
      [85, 252, 4, 0, 8, 2], [78, 252, 4, 1, 8, 2], [39, 256, 4, 1, 10, 2],
      [51, 256, 48, 2, 12, 0], [43, 260, 4, 1, 10, 2], [46, 264, 4, 1, 10, 2],
      [50, 268, 4, 1, 10, 2], [51, 272, 4, 1, 10, 2], [55, 276, 4, 1, 10, 2],
      [58, 280, 4, 1, 10, 2], [62, 284, 4, 1, 10, 2], [63, 288, 4, 1, 10, 2],
      [67, 292, 4, 1, 10, 2], [70, 296, 4, 1, 10, 2], [74, 300, 4, 1, 10, 2],
      [75, 304, 4, 1, 10, 2], [79, 308, 4, 1, 10, 2], [82, 312, 4, 1, 10, 2],
      [86, 316, 4, 1, 10, 2], [91, 320, 4, 0, 15, 2], [86, 320, 4, 1, 15, 2],
      [91, 324, 4, 0, 15, 2], [86, 324, 4, 1, 15, 2], [91, 328, 4, 0, 15, 2],
      [86, 328, 4, 1, 15, 2], [91, 332, 4, 0, 15, 2], [86, 332, 4, 1, 15, 2],
      [91, 336, 4, 0, 15, 2], [86, 336, 4, 1, 15, 2], [91, 340, 4, 0, 15, 2],
      [86, 340, 4, 1, 15, 2], [91, 344, 4, 0, 15, 2], [86, 344, 4, 1, 15, 2],
      [91, 348, 4, 0, 15, 2], [86, 348, 4, 1, 15, 2], [91, 352, 4, 0, 15, 2],
      [86, 352, 4, 1, 15, 2], [91, 356, 4, 0, 15, 2], [86, 356, 4, 1, 15, 2],
      [91, 360, 4, 0, 15, 2], [86, 360, 4, 1, 15, 2], [91, 364, 4, 0, 15, 2],
      [86, 364, 4, 1, 15, 2],
    ],
  },
});

const BGM_SLOTS = [SND.BGM_SQ1, SND.BGM_TRI, SND.BGM_SQ2];

function noteToPeriod(note) {
  const semitone = (note >> 3) & 0x0f;
  const octave = note & 0x07;
  if (semitone >= 12) return 0;
  return NES_PITCH[semitone] >> octave;
}

function periodToFrequency(period, triangle = false) {
  if (period <= 0) return 440;
  return NES_CPU_CLOCK / ((triangle ? 32 : 16) * (period + 1));
}

function newSlotState() {
  return {
    active: false,
    channel: 0,
    seq: null,
    pos: 0,
    dur: 0,
    durSaved: 0,
    vol: 0,
    freq: 0,
    period: 0,
    noisePeriod: 0,
    duty: 2,
    volByte: 0,
    loopCounters: [0, 0, 0],
    needsWrite: false,
    useEnvelope: false,
    envVolume: 15,
    envDivider: 0,
    envPeriod: 0,
    envLoop: false,
    envStart: false,
    sweepEnabled: false,
    sweepPeriod: 0,
    sweepNegate: false,
    sweepShift: 0,
    sweepDivider: 0,
  };
}

export class AudioEngine {
  constructor(muted = false) {
    this.context = null;
    this.master = null;
    this.channels = [];
    this.dutyWaves = [];
    this.noiseBuffer = null;
    this.muted = Boolean(muted);
    this.slots = Array.from({ length: APU_SLOT_COUNT }, newSlotState);
    this.ambientEngine = false;
    this.ambientAlarm = false;
    this.trackNodes = [];
    this.currentTrack = null;
  }

  async unlock() {
    if (!this.context) {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      this.context = new AudioContextClass();
      this.master = this.context.createGain();
      this.master.gain.value = this.muted ? 0 : 0.22;
      this.master.connect(this.context.destination);
      this.initializeWaves();
      this.initializeChannels();
    }
    if (this.context.state === "suspended") {
      try {
        await this.context.resume();
      } catch {
        return;
      }
    }
  }

  initializeWaves() {
    const duties = [0.125, 0.25, 0.5, 0.75];
    this.dutyWaves = duties.map((duty) => {
      const harmonics = 64;
      const real = new Float32Array(harmonics);
      const imag = new Float32Array(harmonics);
      for (let index = 1; index < harmonics; index += 1) {
        real[index] = (2 / (index * Math.PI)) * Math.sin(index * Math.PI * duty);
      }
      return this.context.createPeriodicWave(real, imag);
    });

    const length = 32767;
    this.noiseBuffer = this.context.createBuffer(1, length, this.context.sampleRate);
    const data = this.noiseBuffer.getChannelData(0);
    let shift = 1;
    for (let index = 0; index < length; index += 1) {
      const feedback = (shift & 1) ^ ((shift >> 1) & 1);
      shift = (shift >> 1) | (feedback << 14);
      data[index] = shift & 1 ? -1 : 1;
    }
  }

  initializeChannels() {
    this.channels = [];
    for (let index = 0; index < 4; index += 1) {
      const gain = this.context.createGain();
      gain.gain.value = 0;
      gain.connect(this.master);
      let oscillator;
      if (index < 2) {
        oscillator = this.context.createOscillator();
        oscillator.setPeriodicWave(this.dutyWaves[2]);
        oscillator.start();
      } else if (index === 2) {
        oscillator = this.context.createOscillator();
        oscillator.type = "triangle";
        oscillator.frequency.value = 440;
        oscillator.start();
      } else {
        oscillator = this.context.createBufferSource();
        oscillator.buffer = this.noiseBuffer;
        oscillator.loop = true;
        oscillator.start();
      }
      oscillator.connect(gain);
      this.channels.push({
        oscillator,
        gain,
        lastDuty: index < 2 ? 2 : -1,
        lastVolume: -1,
      });
    }
  }

  setMuted(muted) {
    this.muted = Boolean(muted);
    if (this.master && this.context) {
      this.master.gain.setTargetAtTime(this.muted ? 0 : 0.22, this.context.currentTime, 0.015);
    }
    if (this.muted) {
      this.stopAllSounds();
      this.ambientEngine = false;
      this.ambientAlarm = false;
    }
  }

  toggleMuted() {
    this.setMuted(!this.muted);
    return this.muted;
  }

  setAmbient(engine, alarm) {
    engine = Boolean(engine);
    alarm = Boolean(alarm);
    if (engine !== this.ambientEngine) {
      this.ambientEngine = engine;
      if (engine && !this.muted) this.startSound(SND.TANK_ENGINE);
      else this.stopSound(SND.TANK_ENGINE);
    }
    if (alarm !== this.ambientAlarm) {
      this.ambientAlarm = alarm;
      if (alarm && !this.muted) this.startSound(SND.EAGLE_ALARM);
      else this.stopSound(SND.EAGLE_ALARM);
    }
  }

  play(name) {
    if (!this.context || this.muted) return;
    if (name === "title") {
      this.stopTrack();
      this.stopSounds([...BGM_SLOTS, SND.TANK_ENGINE, SND.EAGLE_ALARM]);
      this.ambientEngine = false;
      this.ambientAlarm = false;
      return;
    }
    if (name === "gameOver" || name === "highScore") {
      this.stopSounds([...BGM_SLOTS, SND.TANK_ENGINE, SND.EAGLE_ALARM]);
      this.ambientEngine = false;
      this.ambientAlarm = false;
      this.playTrack(name);
      return;
    }
    if (name === "stageStart") {
      this.stopTrack();
      this.stopSounds([...BGM_SLOTS, SND.TANK_ENGINE, SND.EAGLE_ALARM]);
      this.ambientEngine = false;
      this.ambientAlarm = false;
    } else if (name === "stageClear" || name === "victory") {
      this.stopTrack();
      this.stopSounds([...BGM_SLOTS, SND.TANK_ENGINE]);
    } else if (name === "eagleHit") {
      this.startSound(SND.EAGLE_ALARM);
      this.ambientAlarm = true;
    }
    const group = SOUND_GROUPS[name];
    if (group) this.startSounds(group);
  }

  startSounds(indexes) {
    for (const index of indexes) this.startSound(index);
  }

  stopSounds(indexes) {
    for (const index of indexes) this.stopSound(index);
  }

  stopAllSounds() {
    this.stopTrack();
    for (let index = 0; index < APU_SLOT_COUNT; index += 1) this.stopSound(index);
    for (const channel of this.channels) this.setChannelVolume(channel, 0);
  }

  stopTrack() {
    for (const node of this.trackNodes) {
      try {
        node.stop?.();
      } catch {
        // A source that already ended cannot be stopped again.
      }
      node.disconnect();
    }
    this.trackNodes = [];
    this.currentTrack = null;
  }

  playTrack(name) {
    const track = MUSIC_TRACKS[name];
    if (!track || !this.context || this.muted) return;
    this.stopTrack();
    this.currentTrack = name;
    const start = this.context.currentTime + 0.02;
    const bus = this.context.createGain();
    bus.gain.value = 0.82;
    bus.connect(this.master);
    this.trackNodes.push(bus);

    for (const [midi, startTick, durationTicks, channel, volume, duty] of track.events) {
      const noteStart = start + startTick * track.tickSeconds;
      const noteDuration = Math.max(0.02, durationTicks * track.tickSeconds);
      const release = Math.min(0.025, noteDuration * 0.3);
      const attack = Math.min(0.006, noteDuration * 0.15);
      const level = channel === 2 ? 0.24 : (volume / 15) * 0.32;
      const oscillator = this.context.createOscillator();
      if (channel < 2) {
        oscillator.setPeriodicWave(this.dutyWaves[duty & 3]);
      } else {
        oscillator.type = "triangle";
      }
      oscillator.frequency.setValueAtTime(440 * 2 ** ((midi - 69) / 12), noteStart);

      const gain = this.context.createGain();
      gain.gain.setValueAtTime(0, noteStart);
      gain.gain.linearRampToValueAtTime(level, noteStart + attack);
      gain.gain.setValueAtTime(level, noteStart + noteDuration - release);
      gain.gain.linearRampToValueAtTime(0, noteStart + noteDuration);
      oscillator.connect(gain);
      gain.connect(bus);
      oscillator.start(noteStart);
      oscillator.stop(noteStart + noteDuration + 0.005);
      this.trackNodes.push(oscillator, gain);
    }
  }

  startSound(index) {
    if (!this.context || index < 0 || index >= APU_SLOT_COUNT) return;
    const sequence = SOUND_SEQ[index];
    if (!sequence || sequence.length < 5) return;
    const slot = this.slots[index];
    Object.assign(slot, newSlotState());
    slot.active = true;
    slot.seq = sequence;
    slot.channel = Math.max(0, Math.min(3, sequence[0] - 1));
    slot.volByte = sequence[1];
    this.updateVolumeState(slot);
    if (!(slot.volByte & 0x10)) {
      slot.envVolume = 15;
      slot.envDivider = slot.envPeriod;
      slot.envStart = true;
      slot.vol = 15;
    }
    if (slot.channel < 2 && sequence[2] & 0x80) {
      slot.sweepEnabled = true;
      slot.sweepPeriod = (sequence[2] >> 4) & 7;
      slot.sweepNegate = Boolean(sequence[2] & 0x08);
      slot.sweepShift = sequence[2] & 7;
      slot.sweepDivider = slot.sweepPeriod;
    }
    slot.pos = sequence[0] === 4 ? 5 : 4;
  }

  stopSound(index) {
    if (index >= 0 && index < APU_SLOT_COUNT) this.slots[index].active = false;
  }

  updateVolumeState(slot) {
    const constantVolume = Boolean(slot.volByte & 0x10);
    slot.useEnvelope = !constantVolume;
    slot.duty = (slot.volByte >> 6) & 3;
    if (constantVolume) {
      slot.vol = slot.volByte & 0x0f;
    } else {
      slot.envPeriod = slot.volByte & 0x0f;
      slot.envLoop = Boolean(slot.volByte & 0x20);
    }
  }

  processSlot(slot) {
    if (slot.dur > 0) {
      slot.dur -= 1;
      if (slot.dur > 0) return;
    }
    let safety = 40;
    while (slot.pos < slot.seq.length && safety > 0) {
      safety -= 1;
      const byte = slot.seq[slot.pos];
      slot.pos += 1;
      if (byte <= 0x5f) {
        slot.period = noteToPeriod(byte);
        if (slot.channel < 2) slot.freq = periodToFrequency(slot.period, false);
        else if (slot.channel === 2) slot.freq = periodToFrequency(slot.period, true);
        else slot.noisePeriod = byte & 0x0f;
        slot.envStart = true;
        if (slot.sweepEnabled) slot.sweepDivider = slot.sweepPeriod;
        slot.needsWrite = true;
        if (slot.durSaved > 0 && slot.dur === 0) slot.dur = slot.durSaved;
        break;
      }
      if (byte === 0x60) {
        if (slot.durSaved > 0) slot.dur = slot.durSaved;
        break;
      }
      if (byte <= 0xe7) {
        slot.dur = byte - 0x60;
        slot.durSaved = slot.dur;
        continue;
      }
      if (byte === 0xe8) {
        slot.active = false;
        break;
      }
      if (byte === 0xe9) {
        if (slot.pos < slot.seq.length) {
          slot.volByte = (slot.volByte & 0x3f) | slot.seq[slot.pos];
          slot.pos += 1;
          this.updateVolumeState(slot);
        }
      } else if (byte === 0xea) {
        if (slot.pos < slot.seq.length) {
          slot.volByte = (slot.volByte & 0xc0) | slot.seq[slot.pos];
          slot.pos += 1;
          this.updateVolumeState(slot);
        }
      } else if (byte === 0xeb) {
        if (slot.pos < slot.seq.length) {
          slot.volByte = (slot.volByte & 0xf0) | slot.seq[slot.pos];
          slot.pos += 1;
          this.updateVolumeState(slot);
        }
      } else if (byte === 0xec) {
        if (slot.pos < slot.seq.length) {
          const sweep = slot.seq[slot.pos];
          slot.pos += 1;
          if (slot.channel < 2) {
            slot.sweepEnabled = Boolean(sweep & 0x80);
            slot.sweepPeriod = (sweep >> 4) & 7;
            slot.sweepNegate = Boolean(sweep & 0x08);
            slot.sweepShift = sweep & 7;
            slot.sweepDivider = slot.sweepPeriod;
          }
        }
      } else if (byte === 0xed) {
        slot.pos += 1;
      } else if (byte === 0xee) {
        if (slot.pos < slot.seq.length) {
          slot.volByte = slot.seq[slot.pos];
          slot.pos += 1;
          this.updateVolumeState(slot);
        }
      } else if (byte === 0xef) {
        slot.loopCounters = [0, 0, 0];
      } else if (byte >= 0xf0 && byte <= 0xf2) {
        if (slot.pos + 1 < slot.seq.length) {
          const level = byte - 0xf0;
          const repeat = slot.seq[slot.pos];
          const restart = slot.seq[slot.pos + 1];
          slot.pos += 2;
          slot.loopCounters[level] += 1;
          if (slot.loopCounters[level] >= repeat) slot.loopCounters[level] = 0;
          else slot.pos = (slot.seq[0] === 4 ? 5 : 4) + restart;
        }
      } else if (byte === 0xf9) {
        if (slot.pos < slot.seq.length) {
          slot.pos = slot.seq[slot.pos];
        }
      } else {
        slot.pos += 1;
      }
    }
  }

  tickEnvelopes(slot) {
    if (!slot.useEnvelope) return;
    for (let clock = 0; clock < 3; clock += 1) {
      if (slot.envStart) {
        slot.envStart = false;
        slot.envVolume = 15;
        slot.envDivider = slot.envPeriod;
      }
      if (slot.envDivider > 0) {
        slot.envDivider -= 1;
      } else {
        slot.envDivider = slot.envPeriod;
        if (slot.envVolume > 0) slot.envVolume -= 1;
        else if (slot.envLoop) slot.envVolume = 15;
      }
    }
  }

  tickSweeps(slot) {
    if (!slot.sweepEnabled || slot.channel >= 2 || slot.period <= 0) return;
    for (let clock = 0; clock < 2; clock += 1) {
      if (slot.sweepDivider > 0) {
        slot.sweepDivider -= 1;
      } else {
        slot.sweepDivider = slot.sweepPeriod;
        if (slot.sweepShift > 0) {
          const change = slot.period >> slot.sweepShift;
          const next = slot.sweepNegate
            ? slot.period - change - (slot.channel === 0 ? 1 : 0)
            : slot.period + change;
          if (next > 0 && next < 0x800) {
            slot.period = next;
            slot.freq = periodToFrequency(next, false);
            slot.needsWrite = true;
          } else if (next >= 0x800) {
            slot.period = 0x7ff;
            slot.freq = periodToFrequency(slot.period, false);
            slot.needsWrite = true;
          }
        }
      }
    }
  }

  setChannelFrequency(index, value) {
    const channel = this.channels[index];
    if (!channel) return;
    if (index < 3) {
      channel.oscillator.frequency.setValueAtTime(
        Math.max(20, Math.min(value, 20000)),
        this.context.currentTime,
      );
    } else {
      const period = NES_NOISE_PERIODS[value & 0x0f];
      const frequency = NES_CPU_CLOCK / period;
      channel.oscillator.playbackRate.setValueAtTime(
        Math.max(0.01, frequency / this.context.sampleRate),
        this.context.currentTime,
      );
    }
  }

  setChannelDuty(index, duty) {
    if (index >= 2) return;
    const channel = this.channels[index];
    if (!channel || channel.lastDuty === duty) return;
    channel.oscillator.setPeriodicWave(this.dutyWaves[duty & 3]);
    channel.lastDuty = duty & 3;
  }

  setChannelVolume(channel, volume) {
    if (!channel || channel.lastVolume === volume) return;
    channel.gain.gain.setValueAtTime(volume, this.context.currentTime);
    channel.lastVolume = volume;
  }

  writeChannels() {
    const claimed = [null, null, null, null];
    for (let index = 0; index < APU_SLOT_COUNT; index += 1) {
      const slot = this.slots[index];
      if (!slot.active || claimed[slot.channel]) continue;
      claimed[slot.channel] = slot;
    }
    for (let index = 0; index < 4; index += 1) {
      const channel = this.channels[index];
      if (!channel) continue;
      const slot = claimed[index];
      if (!slot) {
        this.setChannelVolume(channel, 0);
        continue;
      }
      this.setChannelDuty(index, slot.duty);
      if (slot.needsWrite) {
        if (index < 3) this.setChannelFrequency(index, slot.freq);
        else this.setChannelFrequency(index, slot.noisePeriod);
        slot.needsWrite = false;
      }
      if (index === 2) {
        this.setChannelVolume(channel, 0.30);
      } else if (index === 3) {
        const volume = slot.useEnvelope ? slot.envVolume : slot.vol;
        this.setChannelVolume(channel, (volume / 15) * 0.28);
      } else {
        const volume = slot.useEnvelope ? slot.envVolume : slot.vol;
        this.setChannelVolume(channel, (volume / 15) * 0.35);
      }
    }
  }

  tick() {
    if (!this.context || this.muted) return;
    for (const slot of this.slots) {
      if (slot.active) this.processSlot(slot);
    }
    for (const slot of this.slots) {
      if (slot.active) {
        this.tickEnvelopes(slot);
        this.tickSweeps(slot);
      }
    }
    this.writeChannels();
  }
}
