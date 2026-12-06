import test from "node:test";
import assert from "node:assert/strict";

import { AudioEngine } from "../js/audio.js";

class FakeParam {
  setValueAtTime() {}
  linearRampToValueAtTime() {}
  setTargetAtTime() {}
}

class FakeNode {
  connect() {}
  disconnect() {}
}

class FakeGain extends FakeNode {
  constructor() {
    super();
    this.gain = new FakeParam();
  }
}

class FakeOscillator extends FakeNode {
  constructor() {
    super();
    this.frequency = new FakeParam();
    this.type = "sine";
    this.started = false;
    this.stopped = false;
  }

  setPeriodicWave() {}

  start() {
    this.started = true;
  }

  stop() {
    this.stopped = true;
  }
}

class FakeBufferSource extends FakeNode {
  constructor() {
    super();
    this.playbackRate = new FakeParam();
    this.buffer = null;
    this.loop = false;
  }

  start() {}
  stop() {}
}

class FakeAudioContext {
  constructor() {
    this.currentTime = 0;
    this.sampleRate = 48000;
    this.state = "running";
    this.destination = new FakeNode();
  }

  createGain() {
    return new FakeGain();
  }

  createOscillator() {
    return new FakeOscillator();
  }

  createBufferSource() {
    return new FakeBufferSource();
  }

  createPeriodicWave() {
    return {};
  }

  createBuffer(_channels, length) {
    return {
      getChannelData() {
        return new Float32Array(length);
      },
    };
  }

  async resume() {}
}

async function unlockedEngine() {
  globalThis.window = { AudioContext: FakeAudioContext };
  const audio = new AudioEngine();
  await audio.unlock();
  return audio;
}

test("game-over and high-score tracks schedule notes on a dedicated music bus", async () => {
  const audio = await unlockedEngine();

  audio.play("gameOver");
  assert.equal(audio.currentTrack, "gameOver");
  assert.equal(audio.trackNodes.length, 61);

  audio.play("highScore");
  assert.equal(audio.currentTrack, "highScore");
  assert.equal(audio.trackNodes.length, 369);
  assert.ok(audio.trackNodes.some((node) => node instanceof FakeOscillator));
});

test("title and mute stop the active music track", async () => {
  const audio = await unlockedEngine();

  audio.play("highScore");
  audio.play("title");
  assert.equal(audio.currentTrack, null);
  assert.equal(audio.trackNodes.length, 0);

  audio.play("gameOver");
  audio.setMuted(true);
  assert.equal(audio.currentTrack, null);
  assert.equal(audio.trackNodes.length, 0);
});
