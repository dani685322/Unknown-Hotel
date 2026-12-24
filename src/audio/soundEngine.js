// The game's sounds, all made by code: the engine, and the sounds every part of the game adds to it. Also used by the asset viewer.
import { dubAfter, heartSound } from './heartbeat.js';
import { SPECIAL_ROOMS } from '../world/specialRooms.js';
import { installHotelSounds } from './hotelSounds.js';
import { installMonsterSounds } from './monsterSounds.js';
import { installCoverSounds } from './coverSounds.js';
import { installSmallSounds } from './smallSounds.js';
import { installLobbySounds } from './lobbySounds.js';
import { installRoomSounds } from './roomSounds.js';
import { installDrizzleSounds } from './drizzleSounds.js';
import { installWakeupSounds } from './wakeupSounds.js';
import { installAuditorSounds } from './auditorSounds.js';
import { installRunnerSounds } from './runnerSounds.js';
import { installWeatherSounds } from './weatherSounds.js';

export class SoundEngine {
    constructor() {
        this.ctx = null;
        this.masterGain = null;
        this.ambientOsc = null;
        this.ambientGain = null;
    }

    setVolume(volume) {
        this.volume = Math.max(0, Math.min(1, Number(volume)));
        if (this.masterGain) this.masterGain.gain.value = this.volume;
    }

    init() {
        try {
            if (this.ctx) {
                if (this.ctx.state === 'suspended') this.ctx.resume();
                return;
            }
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            if (!AudioCtx) return;
            this.ctx = new AudioCtx();
            this.masterGain = this.ctx.createGain();
            this.masterGain.gain.value = this.volume ?? 0.55;
            // Many sounds at once must not crackle: the loudest moments are held down.
            const limiter = this.ctx.createDynamicsCompressor();
            Object.entries({ threshold: -9, knee: 6, ratio: 14, attack: 0.003, release: 0.18 }).forEach(([name, value]) => { limiter[name].value = value; });
            this.masterGain.connect(limiter);
            // And nothing ever goes above -1 dBFS: the very top of the loudest moments is rounded off, never cut.
            const ceiling = this.ctx.createWaveShaper();
            ceiling.curve = Float32Array.from({ length: 2049 }, (_, i) => { const x = i / 1024 - 1; return Math.abs(x) < 0.7 ? x : Math.sign(x) * (0.7 + 0.19 * Math.tanh((Math.abs(x) - 0.7) / 0.19)); });
            limiter.connect(ceiling);
            ceiling.connect(this.ctx.destination);
            this.startAmbientHum();
        } catch (err) {
            console.warn('Audio init skipped:', err);
        }
    }

    startAmbientHum() {
        if (!this.ctx) return;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'sine';
        osc.frequency.value = 44;
        gain.gain.value = 0.035;
        osc.connect(gain);
        gain.connect(this.masterGain);
        osc.start();
        this.ambientOsc = osc;
        this.ambientGain = gain;
    }

    setRoomMood(roomType) {
        if (!this.ctx || !this.ambientOsc || !this.ambientGain) return;
        const moods = {
            dark: [35, 0.052], seek: [51, 0.03], library: [40, 0.028],
            courtyard: [54, 0.022], finale: [48, 0.034], dawn: [66, 0.004], standard: [44, 0.035],
            vaults: [41, 0.036], works: [62, 0.036], mine: [34, 0.04], luggage: [46, 0.036], drowned: [38, 0.038], deep: [30, 0.045], engine: [56, 0.045],
        };
        const [frequency, volume] = moods[roomType] ?? SPECIAL_ROOMS[roomType]?.hum ?? moods.standard;
        const now = this.ctx.currentTime;
        this.ambientOsc.frequency.cancelScheduledValues(now);
        this.ambientGain.gain.cancelScheduledValues(now);
        this.ambientOsc.frequency.setTargetAtTime(frequency, now, 0.8);
        this.ambientGain.gain.setTargetAtTime(volume, now, 0.8);
        this.setAir(...({ courtyard: [800, 0.025], dawn: [3200, 0.009], vaults: [380, 0.012], works: [300, 0.05], mine: [220, 0.03], luggage: [420, 0.02], drowned: [800, 0.028], deep: [180, 0.045], engine: [240, 0.08] }[roomType] ?? SPECIAL_ROOMS[roomType]?.air ?? [1500, 0.011])); // elsewhere the storm is only a whisper behind the windows
    }

    /** A steady hiss behind everything, dulled to `pitch` hertz: rain when it is high, big machines when it is low. */
    setAir(pitch, volume) {
        const now = this.ctx.currentTime;
        if (!this.air && volume > 0) {
            const buffer = this.ctx.createBuffer(1, this.ctx.sampleRate * 3, this.ctx.sampleRate);
            const data = buffer.getChannelData(0);
            for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
            const source = this.ctx.createBufferSource();
            source.buffer = buffer;
            source.loop = true;
            const filter = this.ctx.createBiquadFilter();
            filter.type = 'lowpass';
            filter.frequency.value = pitch;
            const gain = this.ctx.createGain();
            gain.gain.value = 0;
            source.connect(filter);
            filter.connect(gain);
            gain.connect(this.masterGain);
            source.start();
            this.air = { filter, gain };
        }
        if (!this.air) return;
        if (volume > 0) this.air.filter.frequency.setTargetAtTime(pitch, now, 0.3);
        this.air.gain.gain.cancelScheduledValues(now);
        this.air.gain.gain.setTargetAtTime(volume, now, 0.7);
    }

    playFootstep(crouching = false) {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(crouching ? 72 : 108, now);
        osc.frequency.exponentialRampToValueAtTime(26, now + 0.09);
        gain.gain.setValueAtTime(crouching ? 0.04 : 0.16, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.1);
        osc.connect(gain);
        gain.connect(this.masterGain);
        osc.start(now);
        osc.stop(now + 0.1);
    }

    playDoorOpen() {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(150, now);
        osc.frequency.linearRampToValueAtTime(220, now + 0.18);
        osc.frequency.exponentialRampToValueAtTime(60, now + 0.42);
        gain.gain.setValueAtTime(0.18, now);
        gain.gain.exponentialRampToValueAtTime(0.005, now + 0.45);
        osc.connect(gain);
        gain.connect(this.masterGain);
        osc.start(now);
        osc.stop(now + 0.45);
    }

    playDrawerSlide() {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        const bufferSize = this.ctx.sampleRate * 0.18;
        const buffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
        const data = buffer.getChannelData(0);
        for (let i = 0; i < bufferSize; i++) {
            data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (bufferSize * 0.5));
        }
        const noise = this.ctx.createBufferSource();
        noise.buffer = buffer;
        const filter = this.ctx.createBiquadFilter();
        filter.type = 'bandpass';
        filter.frequency.value = 620;
        const gain = this.ctx.createGain();
        gain.gain.value = 0.22;
        noise.connect(filter);
        filter.connect(gain);
        gain.connect(this.masterGain);
        noise.start(now);
    }

    playLightFlicker() {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        for (let i = 0; i < 4; i++) {
            const t = now + i * 0.11;
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = 'sawtooth';
            osc.frequency.setValueAtTime(120 + Math.random() * 420, t);
            gain.gain.setValueAtTime(0.13, t);
            gain.gain.exponentialRampToValueAtTime(0.005, t + 0.07);
            osc.connect(gain);
            gain.connect(this.masterGain);
            osc.start(t);
            osc.stop(t + 0.08);
        }
    }

    playPickupChime() {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        [523.25, 659.25, 783.99].forEach((freq, idx) => {
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = 'sine';
            osc.frequency.value = freq;
            gain.gain.setValueAtTime(0.14, now + idx * 0.06);
            gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.06 + 0.25);
            osc.connect(gain);
            gain.connect(this.masterGain);
            osc.start(now + idx * 0.06);
            osc.stop(now + idx * 0.06 + 0.26);
        });
    }

    playDoorSign() {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        [261.63, 329.63, 392.00, 523.25, 659.25].forEach((f, i) => {
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(f, now + i * 0.08);
            gain.gain.setValueAtTime(0.22, now + i * 0.08);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 1.4);
            osc.connect(gain);
            gain.connect(this.masterGain);
            osc.start(now + i * 0.08);
            osc.stop(now + 1.45);
        });
    }

    /** `gap`: seconds until the next beat, `level`: how loud (0 to 1). */
    playHeartbeat({ gap = 0.75, level = 0.8 } = {}) {
        if (!this.ctx) return;
        const now = this.ctx.currentTime;
        if (now < (this.nextHeart ?? 0)) return; // one heart, however many reasons to be afraid
        this.nextHeart = now + gap;
        // "lub" and "dub", made once by code (audio/heartbeat.js)
        this.heartSounds ??= ['lub', 'dub'].map((kind) => {
            const samples = heartSound(kind, this.ctx.sampleRate);
            const buffer = this.ctx.createBuffer(1, samples.length, this.ctx.sampleRate);
            buffer.getChannelData(0).set(samples);
            return buffer;
        });
        [0, dubAfter(gap)].forEach((offset, i) => {
            const source = this.ctx.createBufferSource();
            const gain = this.ctx.createGain();
            source.buffer = this.heartSounds[i];
            gain.gain.value = 0.85 * level;
            source.connect(gain);
            gain.connect(this.masterGain);
            source.start(now + offset);
        });
    }
}

installHotelSounds(SoundEngine);
installMonsterSounds(SoundEngine);
installCoverSounds(SoundEngine);
installSmallSounds(SoundEngine);
installLobbySounds(SoundEngine);
installRoomSounds(SoundEngine);
installDrizzleSounds(SoundEngine);
installWakeupSounds(SoundEngine);
installAuditorSounds(SoundEngine);
installRunnerSounds(SoundEngine);
installWeatherSounds(SoundEngine);
