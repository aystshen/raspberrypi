import { DIR, DIRS, TILE } from "./config.js";

const GLYPHS = {
  " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
  A: ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
  B: ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
  C: ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
  D: ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
  E: ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
  F: ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
  G: ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
  H: ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
  I: ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
  J: ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
  K: ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
  L: ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
  M: ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
  N: ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
  O: ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
  P: ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
  Q: ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
  R: ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
  S: ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
  T: ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
  U: ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
  V: ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
  W: ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
  X: ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
  Y: ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
  Z: ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
  "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
  "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
  "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
  "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
  "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
  "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
  "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
  "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
  "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
  "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
  "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
  ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
  ".": ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
  "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
  "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
  "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
  "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
  "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
  "<": ["00010", "00100", "01000", "10000", "01000", "00100", "00010"],
  ">": ["01000", "00100", "00010", "00001", "00010", "00100", "01000"],
};

let logoCache = null;

export function textWidth(text, scale = 1) {
  return Math.max(0, String(text).length * 6 * scale - scale);
}

export function drawText(
  ctx,
  text,
  x,
  y,
  color = "#f4f0df",
  scale = 1,
  align = "left",
  shadow = null,
) {
  const value = String(text).toUpperCase();
  const width = textWidth(value, scale);
  let originX = Math.round(x);
  if (align === "center") originX -= Math.floor(width / 2);
  if (align === "right") originX -= width;
  if (shadow) drawText(ctx, value, originX + scale, y + scale, shadow, scale, "left", null);
  ctx.fillStyle = color;
  for (let index = 0; index < value.length; index += 1) {
    const glyph = GLYPHS[value[index]] || GLYPHS["?"];
    const glyphX = originX + index * 6 * scale;
    for (let gy = 0; gy < 7; gy += 1) {
      for (let gx = 0; gx < 5; gx += 1) {
        if (glyph[gy][gx] === "1") {
          ctx.fillRect(glyphX + gx * scale, Math.round(y) + gy * scale, scale, scale);
        }
      }
    }
  }
  return width;
}

export function drawPixelPanel(ctx, x, y, w, h, fill = "#080b0c", border = "#40484a") {
  ctx.fillStyle = border;
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = fill;
  ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
}

export function drawTitleLogo(ctx, x, y) {
  if (!logoCache) {
    const canvas = document.createElement("canvas");
    canvas.width = 190;
    canvas.height = 78;
    const logo = canvas.getContext("2d");
    drawText(logo, "BATTLE", 95, 0, "#c45533", 5, "center");
    drawText(logo, "CITY", 95, 39, "#c45533", 5, "center");
    logo.globalCompositeOperation = "source-atop";
    logo.fillStyle = "#402019";
    for (let row = 0; row < 10; row += 1) {
      logo.fillRect(0, row * 8 + 6, canvas.width, 1);
      const offset = row % 2 === 0 ? 0 : 7;
      for (let col = 0; col < 16; col += 1) {
        logo.fillRect(offset + col * 14, row * 8, 1, 6);
      }
    }
    logo.fillStyle = "#e68157";
    for (let row = 0; row < 10; row += 1) {
      const offset = row % 2 === 0 ? 0 : 7;
      for (let col = 0; col < 16; col += 1) {
        logo.fillRect(offset + col * 14 + 2, row * 8, 5, 1);
      }
    }
    logoCache = canvas;
  }
  ctx.drawImage(logoCache, Math.round(x), Math.round(y));
}

export function drawTank(
  ctx,
  x,
  y,
  direction,
  palette,
  { frame = 0, flash = false, bonus = false, alpha = 1 } = {},
) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.translate(Math.round(x) + 8, Math.round(y) + 8);
  ctx.rotate((direction * Math.PI) / 2);
  const body = flash ? "#ffffff" : bonus && frame % 2 === 0 ? "#e55242" : palette.body;
  const light = flash ? "#ffffff" : bonus && frame % 2 === 0 ? "#ffd2c9" : palette.light;
  const dark = flash ? "#d8d8d8" : bonus && frame % 2 === 0 ? "#7d1918" : palette.dark;
  const tread = flash ? "#b8b8b8" : palette.tread;

  ctx.fillStyle = tread;
  ctx.fillRect(-8, -7, 4, 15);
  ctx.fillRect(4, -7, 4, 15);
  ctx.fillStyle = dark;
  for (let ty = -7; ty < 8; ty += 3) {
    const shift = (Math.floor((ty + 8) / 3) + frame) % 2;
    if (shift === 0) {
      ctx.fillRect(-8, ty, 4, 1);
      ctx.fillRect(4, ty, 4, 1);
    }
  }
  ctx.fillStyle = "#1a1813";
  ctx.fillRect(-8, -7, 1, 15);
  ctx.fillRect(7, -7, 1, 15);

  ctx.fillStyle = dark;
  ctx.fillRect(-5, -6, 10, 13);
  ctx.fillStyle = body;
  ctx.fillRect(-4, -6, 8, 12);
  ctx.fillStyle = light;
  ctx.fillRect(-3, -5, 6, 4);
  ctx.fillRect(-3, 4, 6, 1);

  ctx.fillStyle = dark;
  ctx.fillRect(-3, -4, 6, 6);
  ctx.fillStyle = body;
  ctx.fillRect(-2, -4, 4, 5);
  ctx.fillStyle = light;
  ctx.fillRect(-1, -3, 2, 2);

  ctx.fillStyle = dark;
  ctx.fillRect(-2, -8, 4, 7);
  ctx.fillStyle = body;
  ctx.fillRect(-1, -8, 2, 7);
  ctx.fillStyle = light;
  ctx.fillRect(0, -8, 1, 5);

  ctx.fillStyle = dark;
  ctx.fillRect(-6, 7, 12, 1);
  ctx.restore();
}

export function drawMiniTank(ctx, x, y, color = "#c9cdd2", frame = 0) {
  ctx.fillStyle = "#1b1b1b";
  ctx.fillRect(x, y + 1, 2, 6);
  ctx.fillRect(x + 6, y + 1, 2, 6);
  ctx.fillStyle = color;
  ctx.fillRect(x + 2, y + 2, 4, 5);
  ctx.fillRect(x + 3, y, 2, 3);
  ctx.fillStyle = "#4a4a4a";
  ctx.fillRect(x + 2 + (frame % 2), y + 4, 4, 1);
}

export function drawPlayerIcon(ctx, x, y, frame = 0) {
  drawMiniTank(ctx, x, y, "#e7b938", frame);
}

export function drawEnemyIcon(ctx, x, y, color = "#c9cdd2", frame = 0) {
  drawMiniTank(ctx, x, y, color, frame);
}

export function drawTerrainCell(ctx, tile, x, y, tick, col, row) {
  const px = Math.round(x);
  const py = Math.round(y);
  if (tile === TILE.BRICK) {
    ctx.fillStyle = "#39150f";
    ctx.fillRect(px, py, 8, 8);
    ctx.fillStyle = "#b44a2d";
    ctx.fillRect(px, py, 3, 3);
    ctx.fillRect(px + 4, py, 3, 3);
    ctx.fillRect(px, py + 4, 1, 3);
    ctx.fillRect(px + 2, py + 4, 3, 3);
    ctx.fillRect(px + 6, py + 4, 1, 3);
    ctx.fillStyle = "#dc7049";
    ctx.fillRect(px, py, 3, 1);
    ctx.fillRect(px + 4, py, 3, 1);
    ctx.fillRect(px + 2, py + 4, 3, 1);
    return;
  }
  if (tile === TILE.STEEL) {
    ctx.fillStyle = "#626a72";
    ctx.fillRect(px, py, 8, 8);
    ctx.fillStyle = "#b9c2c9";
    ctx.fillRect(px, py, 7, 1);
    ctx.fillRect(px, py, 1, 7);
    ctx.fillStyle = "#3b4248";
    ctx.fillRect(px + 1, py + 7, 7, 1);
    ctx.fillRect(px + 7, py + 1, 1, 7);
    ctx.fillStyle = "#e5eaed";
    ctx.fillRect(px + 1, py + 1, 2, 2);
    ctx.fillStyle = "#879198";
    ctx.fillRect(px + 4, py + 4, 3, 3);
    return;
  }
  if (tile === TILE.WATER) {
    ctx.fillStyle = "#102d68";
    ctx.fillRect(px, py, 8, 8);
    ctx.fillStyle = "#2758a2";
    const phase = Math.floor(tick / 12 + col * 2 + row) % 8;
    for (let wave = 0; wave < 2; wave += 1) {
      const wy = py + (phase + wave * 4) % 8;
      ctx.fillRect(px + 1, wy, 3, 1);
      ctx.fillRect(px + 5, (wy + 2) % 8 + py, 2, 1);
    }
    ctx.fillStyle = "#61a1d2";
    ctx.fillRect(px + 2, py + ((phase + 3) % 8), 2, 1);
    return;
  }
  if (tile === TILE.ICE) {
    ctx.fillStyle = "#9bcddb";
    ctx.fillRect(px, py, 8, 8);
    ctx.fillStyle = "#e5f7fb";
    ctx.fillRect(px + 1, py + 1, 4, 1);
    ctx.fillRect(px + 3, py + 2, 1, 2);
    ctx.fillRect(px + 5, py + 4, 2, 1);
    ctx.fillStyle = "#6aa7b9";
    ctx.fillRect(px + 1, py + 5, 2, 1);
    ctx.fillRect(px + 5, py + 1, 1, 2);
    return;
  }
  if (tile === TILE.FOREST) {
    ctx.fillStyle = "#0c2c12";
    ctx.fillRect(px, py, 8, 8);
    ctx.fillStyle = "#1e5a25";
    ctx.fillRect(px + 1, py + 1, 3, 3);
    ctx.fillRect(px + 4, py + 3, 3, 3);
    ctx.fillStyle = "#33833a";
    ctx.fillRect(px + 2, py + 1, 1, 2);
    ctx.fillRect(px + 5, py + 3, 1, 2);
    ctx.fillStyle = "#07210b";
    ctx.fillRect(px + 3, py + 6, 2, 1);
  }
}

export function drawEagle(ctx, x, y, alive, tick = 0) {
  const px = Math.round(x);
  const py = Math.round(y);
  if (!alive) {
    ctx.fillStyle = "#282828";
    ctx.fillRect(px + 2, py + 3, 12, 10);
    ctx.fillStyle = "#77736b";
    ctx.fillRect(px + 4, py + 5, 8, 3);
    ctx.fillRect(px + 6, py + 8, 4, 3);
    ctx.fillStyle = "#b24a36";
    ctx.fillRect(px + 3, py + 11, 10, 2);
    ctx.fillStyle = "#131313";
    ctx.fillRect(px + 7, py + 4, 2, 6);
    return;
  }
  const shine = Math.floor(tick / 30) % 2;
  ctx.fillStyle = "#2b2a26";
  ctx.fillRect(px + 4, py + 1, 8, 2);
  ctx.fillStyle = "#d8d4c7";
  ctx.fillRect(px + 2, py + 3, 12, 2);
  ctx.fillRect(px + 1, py + 5, 14, 3);
  ctx.fillStyle = "#a7a397";
  ctx.fillRect(px + 4, py + 3, 8, 3);
  ctx.fillRect(px + 3, py + 6, 10, 5);
  ctx.fillStyle = "#f0e8cf";
  ctx.fillRect(px + 6, py + 2, 4, 3);
  ctx.fillStyle = "#d3a831";
  ctx.fillRect(px + 7, py + 4, 2, 2);
  ctx.fillStyle = "#171717";
  ctx.fillRect(px + 5, py + 3, 1, 1);
  ctx.fillRect(px + 10, py + 3, 1, 1);
  ctx.fillStyle = "#e8d9a8";
  ctx.fillRect(px + 4, py + 9, 2, 3);
  ctx.fillRect(px + 10, py + 9, 2, 3);
  ctx.fillStyle = "#69655c";
  ctx.fillRect(px + 3, py + 12, 10, 3);
  ctx.fillStyle = shine ? "#fff3ba" : "#aa9a5c";
  ctx.fillRect(px + 7, py + 1, 2, 1);
}

export function drawBullet(ctx, x, y, direction, powerful = false) {
  const px = Math.round(x);
  const py = Math.round(y);
  ctx.fillStyle = "#bab8b2";
  ctx.fillRect(px, py, 4, 4);
  ctx.fillStyle = powerful ? "#ffe35c" : "#f8f7ee";
  ctx.fillRect(px + 1, py + 1, 2, 2);
  ctx.fillStyle = "#4f4c47";
  if (direction === DIR.UP || direction === DIR.DOWN) {
    ctx.fillRect(px + 1, py, 2, 1);
  } else {
    ctx.fillRect(px, py + 1, 1, 2);
  }
}

export function drawShield(ctx, x, y, tick) {
  if (Math.floor(tick / 4) % 2 === 0) {
    ctx.fillStyle = "#fbfbf1";
  } else {
    ctx.fillStyle = "#72d8ff";
  }
  const px = Math.round(x) - 2;
  const py = Math.round(y) - 2;
  ctx.fillRect(px, py, 5, 1);
  ctx.fillRect(px, py, 1, 5);
  ctx.fillRect(px + 17, py, 5, 1);
  ctx.fillRect(px + 21, py, 1, 5);
  ctx.fillRect(px, py + 19, 5, 1);
  ctx.fillRect(px, py + 15, 1, 5);
  ctx.fillRect(px + 17, py + 19, 5, 1);
  ctx.fillRect(px + 21, py + 15, 1, 5);
  if (Math.floor(tick / 4) % 3 === 0) {
    ctx.fillRect(px + 8, py - 1, 2, 2);
    ctx.fillRect(px + 16, py + 3, 2, 2);
    ctx.fillRect(px + 3, py + 10, 2, 2);
  }
}

export function drawSpawnStar(ctx, x, y, tick) {
  const px = Math.round(x) + 8;
  const py = Math.round(y) + 8;
  const phase = Math.floor(tick / 5) % 4;
  const sizes = [2, 4, 6, 4];
  const radius = sizes[phase];
  ctx.save();
  ctx.translate(px, py);
  ctx.rotate((phase * Math.PI) / 4);
  ctx.fillStyle = "#f5f2dd";
  ctx.fillRect(-1, -radius, 2, radius * 2);
  ctx.fillRect(-radius, -1, radius * 2, 2);
  ctx.fillStyle = "#f2b632";
  ctx.fillRect(-2, -2, 4, 4);
  ctx.restore();
}

export function drawPowerup(ctx, x, y, type, tick) {
  const px = Math.round(x);
  const py = Math.round(y);
  const outline = Math.floor(tick / 8) % 2 === 0 ? "#f7f2dc" : "#e9a93d";
  ctx.fillStyle = "#11100e";
  ctx.fillRect(px, py, 16, 16);
  ctx.fillStyle = outline;
  ctx.fillRect(px, py, 16, 1);
  ctx.fillRect(px, py + 15, 16, 1);
  ctx.fillRect(px, py, 1, 16);
  ctx.fillRect(px + 15, py, 1, 16);
  if (type === "star") {
    ctx.fillStyle = "#f4c431";
    ctx.fillRect(px + 7, py + 2, 2, 12);
    ctx.fillRect(px + 2, py + 7, 12, 2);
    ctx.fillRect(px + 4, py + 4, 8, 8);
    ctx.fillStyle = "#fff2a1";
    ctx.fillRect(px + 7, py + 4, 2, 5);
  } else if (type === "helmet") {
    ctx.fillStyle = "#4bbdbb";
    ctx.fillRect(px + 3, py + 3, 10, 3);
    ctx.fillRect(px + 2, py + 6, 12, 5);
    ctx.fillRect(px + 4, py + 11, 8, 2);
    ctx.fillStyle = "#d5ffff";
    ctx.fillRect(px + 5, py + 4, 6, 1);
    ctx.fillRect(px + 4, py + 7, 2, 2);
  } else if (type === "clock") {
    ctx.fillStyle = "#eceae0";
    ctx.fillRect(px + 4, py + 2, 8, 12);
    ctx.fillRect(px + 2, py + 4, 12, 8);
    ctx.fillStyle = "#232322";
    ctx.fillRect(px + 7, py + 5, 2, 5);
    ctx.fillRect(px + 8, py + 9, 3, 2);
    ctx.fillRect(px + 5, py + 3, 2, 2);
  } else if (type === "shovel") {
    ctx.fillStyle = "#9c6b38";
    ctx.fillRect(px + 8, py + 2, 2, 8);
    ctx.fillRect(px + 5, py + 2, 7, 2);
    ctx.fillStyle = "#c7c5b8";
    ctx.fillRect(px + 5, py + 9, 6, 4);
    ctx.fillRect(px + 6, py + 12, 4, 2);
    ctx.fillStyle = "#6d6b64";
    ctx.fillRect(px + 6, py + 10, 4, 1);
  } else if (type === "grenade") {
    ctx.fillStyle = "#111111";
    ctx.fillRect(px + 4, py + 5, 8, 8);
    ctx.fillRect(px + 5, py + 3, 6, 11);
    ctx.fillStyle = "#5d5d59";
    ctx.fillRect(px + 6, py + 4, 3, 2);
    ctx.fillStyle = "#bf7d2d";
    ctx.fillRect(px + 10, py + 2, 3, 1);
    ctx.fillRect(px + 12, py + 1, 1, 2);
  } else {
    ctx.fillStyle = "#80b75f";
    ctx.fillRect(px + 2, py + 10, 2, 4);
    ctx.fillRect(px + 12, py + 10, 2, 4);
    ctx.fillRect(px + 4, py + 6, 8, 6);
    ctx.fillRect(px + 7, py + 3, 2, 6);
    ctx.fillStyle = "#d6f0bb";
    ctx.fillRect(px + 6, py + 4, 2, 3);
  }
}

export function drawExplosion(ctx, effect, tick) {
  const age = Math.min(1, (tick - effect.start) / effect.duration);
  const px = Math.round(effect.x);
  const py = Math.round(effect.y);
  if (effect.kind === "spark") {
    const r = 1 + Math.floor(age * 4);
    ctx.fillStyle = age < 0.6 ? "#fff4c7" : "#8a8376";
    ctx.fillRect(px - r, py - 1, r * 2, 2);
    ctx.fillRect(px - 1, py - r, 2, r * 2);
    if (effect.seed % 2 === 0) {
      ctx.fillStyle = "#f2ae36";
      ctx.fillRect(px - 3, py - 3, 2, 2);
      ctx.fillRect(px + 2, py + 1, 2, 2);
    }
    return;
  }
  const size = effect.size || 16;
  const centerX = px + size / 2;
  const centerY = py + size / 2;
  const count = size > 20 ? 22 : 11;
  const radius = (size / 2) * (0.35 + age * 0.9);
  for (let index = 0; index < count; index += 1) {
    const angle = (index / count) * Math.PI * 2 + (effect.seed % 17) * 0.12;
    const spread = radius * (0.55 + ((effect.seed * (index + 3)) % 9) / 12);
    const x = centerX + Math.cos(angle) * spread;
    const y = centerY + Math.sin(angle) * spread;
    const block = index % 4 === 0 ? 4 : 3;
    if (age < 0.28) {
      ctx.fillStyle = index % 3 === 0 ? "#fff8cc" : "#f7c33f";
    } else if (age < 0.7) {
      ctx.fillStyle = index % 3 === 0 ? "#ffdd64" : "#e46c25";
    } else {
      ctx.fillStyle = index % 2 === 0 ? "#a84a22" : "#6c6660";
    }
    ctx.fillRect(Math.round(x) - block / 2, Math.round(y) - block / 2, block, block);
  }
  if (age < 0.35) {
    ctx.fillStyle = "#fff8d7";
    ctx.fillRect(centerX - 4, centerY - 4, 8, 8);
  }
}

export function drawFlag(ctx, x, y, stage) {
  const px = Math.round(x);
  const py = Math.round(y);
  ctx.fillStyle = "#7b7d78";
  ctx.fillRect(px, py, 1, 15);
  ctx.fillStyle = "#d6d4c8";
  ctx.fillRect(px + 1, py + 1, 14, 9);
  ctx.fillStyle = "#1a1a18";
  ctx.fillRect(px + 2, py + 2, 12, 7);
  drawText(ctx, String(stage), px + 3, py + 2, "#f4f0df", 1, "left");
}

export function drawDirectionArrow(ctx, x, y, direction) {
  const vector = DIRS[direction];
  ctx.fillStyle = "#f0c74f";
  ctx.fillRect(x + 3 + vector.x * 2, y + 3 + vector.y * 2, 2, 2);
}

export function drawBlinkText(ctx, text, x, y, color, scale, tick, period = 40) {
  if (Math.floor(tick / period) % 2 === 0) drawText(ctx, text, x, y, color, scale, "center");
}

export function drawTitleFrame(ctx, highScore, tick) {
  ctx.fillStyle = "#030303";
  ctx.fillRect(0, 0, 256, 240);
  ctx.fillStyle = "#7f7d73";
  ctx.fillRect(0, 0, 256, 1);
  ctx.fillRect(0, 239, 256, 1);
  drawText(ctx, "HI-SCORE", 34, 12, "#e5dfcd", 1, "left");
  drawText(ctx, String(highScore).padStart(6, "0"), 106, 12, "#f2b63a", 1, "left");
  drawTitleLogo(ctx, 33, 40);
  ctx.fillStyle = "#3a2b16";
  ctx.fillRect(34, 123, 188, 1);
  drawText(ctx, "NAMCO 1985 - LAN EDITION", 128, 128, "#777d79", 1, "center");
  if (Math.floor(tick / 18) % 4 === 0) {
    ctx.fillStyle = "#fff3b2";
  } else {
    ctx.fillStyle = "#dcaa32";
  }
  ctx.fillRect(34, 35, 1, 1);
  ctx.fillRect(220, 80, 1, 1);
  ctx.fillRect(28, 105, 1, 1);
}
