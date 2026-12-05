export class AudioEngine {
  constructor(muted = false) {
    this.context = null;
    this.master = null;
    this.muted = muted;
    this.noiseBuffer = null;
  }

  async unlock() {
    if (!this.context) {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      this.context = new AudioContextClass();
      this.master = this.context.createGain();
      this.master.gain.value = this.muted ? 0 : 0.24;
      this.master.connect(this.context.destination);
    }
    if (this.context.state === "suspended") {
      try {
        await this.context.resume();
      } catch {
        return;
      }
    }
  }

  setMuted(muted) {
    this.muted = Boolean(muted);
    if (this.master && this.context) {
      this.master.gain.setTargetAtTime(this.muted ? 0 : 0.24, this.context.currentTime, 0.015);
    }
  }

  toggleMuted() {
    this.setMuted(!this.muted);
    return this.muted;
  }

  tone({
    frequency,
    endFrequency = frequency,
    duration = 0.08,
    type = "square",
    volume = 0.08,
    delay = 0,
  }) {
    if (!this.context || !this.master || this.muted) return;
    const start = this.context.currentTime + delay;
    const oscillator = this.context.createOscillator();
    const gain = this.context.createGain();
    oscillator.type = type;
    oscillator.frequency.setValueAtTime(Math.max(20, frequency), start);
    oscillator.frequency.exponentialRampToValueAtTime(Math.max(20, endFrequency), start + duration);
    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.exponentialRampToValueAtTime(volume, start + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);
    oscillator.connect(gain);
    gain.connect(this.master);
    oscillator.start(start);
    oscillator.stop(start + duration + 0.015);
  }

  getNoiseBuffer() {
    if (!this.context) return null;
    if (this.noiseBuffer) return this.noiseBuffer;
    const length = Math.floor(this.context.sampleRate * 0.5);
    const buffer = this.context.createBuffer(1, length, this.context.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < length; i += 1) data[i] = Math.random() * 2 - 1;
    this.noiseBuffer = buffer;
    return buffer;
  }

  noise({ duration = 0.15, volume = 0.12, lowpass = 900, delay = 0, highpass = 60 }) {
    if (!this.context || !this.master || this.muted) return;
    const start = this.context.currentTime + delay;
    const source = this.context.createBufferSource();
    source.buffer = this.getNoiseBuffer();
    const filter = this.context.createBiquadFilter();
    const secondFilter = this.context.createBiquadFilter();
    const gain = this.context.createGain();
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(lowpass, start);
    filter.frequency.exponentialRampToValueAtTime(Math.max(80, lowpass * 0.35), start + duration);
    secondFilter.type = "highpass";
    secondFilter.frequency.value = highpass;
    gain.gain.setValueAtTime(volume, start);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);
    source.connect(filter);
    filter.connect(secondFilter);
    secondFilter.connect(gain);
    gain.connect(this.master);
    source.start(start);
    source.stop(start + duration + 0.02);
  }

  play(name) {
    if (!this.context || this.muted) return;
    switch (name) {
      case "shoot":
        this.tone({ frequency: 620, endFrequency: 310, duration: 0.065, volume: 0.055 });
        this.noise({ duration: 0.035, volume: 0.045, lowpass: 2200, highpass: 500 });
        break;
      case "enemyShoot":
        this.tone({ frequency: 310, endFrequency: 190, duration: 0.05, volume: 0.018 });
        break;
      case "brick":
        this.noise({ duration: 0.08, volume: 0.11, lowpass: 1300, highpass: 110 });
        this.tone({ frequency: 160, endFrequency: 100, duration: 0.05, type: "square", volume: 0.03 });
        break;
      case "steel":
        this.tone({ frequency: 1600, endFrequency: 820, duration: 0.05, type: "square", volume: 0.035 });
        this.noise({ duration: 0.035, volume: 0.035, lowpass: 5000, highpass: 1500 });
        break;
      case "enemyHit":
        this.tone({ frequency: 260, endFrequency: 100, duration: 0.1, type: "sawtooth", volume: 0.065 });
        break;
      case "explosion":
        this.noise({ duration: 0.32, volume: 0.18, lowpass: 1050, highpass: 45 });
        this.tone({ frequency: 110, endFrequency: 34, duration: 0.38, type: "sawtooth", volume: 0.075 });
        break;
      case "playerDeath":
        this.noise({ duration: 0.42, volume: 0.2, lowpass: 1500, highpass: 42 });
        this.tone({ frequency: 340, endFrequency: 38, duration: 0.55, type: "sawtooth", volume: 0.09 });
        break;
      case "powerup":
        this.tone({ frequency: 660, duration: 0.07, volume: 0.065 });
        this.tone({ frequency: 880, duration: 0.07, volume: 0.065, delay: 0.075 });
        this.tone({ frequency: 1320, duration: 0.12, volume: 0.06, delay: 0.15 });
        break;
      case "life":
        [523, 659, 784, 1047].forEach((frequency, index) => {
          this.tone({ frequency, duration: 0.09, volume: 0.055, delay: index * 0.075 });
        });
        break;
      case "freeze":
        this.tone({ frequency: 1320, endFrequency: 320, duration: 0.32, type: "triangle", volume: 0.06 });
        this.tone({ frequency: 990, endFrequency: 260, duration: 0.3, type: "sine", volume: 0.03 });
        break;
      case "shovel":
        this.tone({ frequency: 210, endFrequency: 560, duration: 0.18, type: "square", volume: 0.055 });
        this.tone({ frequency: 420, endFrequency: 820, duration: 0.18, type: "triangle", volume: 0.035, delay: 0.12 });
        break;
      case "spawn":
        this.tone({ frequency: 160, endFrequency: 620, duration: 0.18, type: "square", volume: 0.04 });
        break;
      case "menu":
        this.tone({ frequency: 520, endFrequency: 620, duration: 0.045, volume: 0.04 });
        break;
      case "select":
        this.tone({ frequency: 740, endFrequency: 980, duration: 0.08, volume: 0.05 });
        break;
      case "pause":
        this.tone({ frequency: 480, endFrequency: 360, duration: 0.12, volume: 0.05 });
        break;
      case "stageStart":
        [392, 523, 659, 784, 659, 1047].forEach((frequency, index) => {
          this.tone({
            frequency,
            duration: index === 5 ? 0.2 : 0.09,
            type: "square",
            volume: 0.045,
            delay: index * 0.1,
          });
        });
        break;
      case "stageClear":
        [523, 659, 784, 1047, 1319].forEach((frequency, index) => {
          this.tone({
            frequency,
            duration: index === 4 ? 0.26 : 0.1,
            type: "triangle",
            volume: 0.055,
            delay: index * 0.11,
          });
        });
        break;
      case "gameOver":
        [392, 330, 262, 196, 131].forEach((frequency, index) => {
          this.tone({
            frequency,
            duration: index === 4 ? 0.35 : 0.14,
            type: "sawtooth",
            volume: 0.055,
            delay: index * 0.16,
          });
        });
        break;
      default:
        break;
    }
  }
}
