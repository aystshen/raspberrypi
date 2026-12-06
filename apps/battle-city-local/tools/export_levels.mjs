import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const webDir = path.resolve(here, "../../battle-city-web/js");
const { STAGE_MAPS } = await import(path.join(webDir, "levels.js"));
const { STAGE_ENEMIES } = await import(path.join(webDir, "config.js"));
const output = path.resolve(here, "../data/levels.json");

await fs.mkdir(path.dirname(output), { recursive: true });
await fs.writeFile(
  output,
  `${JSON.stringify({ stage_maps: STAGE_MAPS, stage_enemies: STAGE_ENEMIES }, null, 2)}\n`,
);
console.log(`Wrote ${STAGE_MAPS.length} stages to ${output}`);
