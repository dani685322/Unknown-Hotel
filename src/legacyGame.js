import { THREE, Peer } from './legacy-dependencies.js';
import { Admin } from './Admin.js';
import { MultiplayerMenu } from './ui/MultiplayerMenu.js';
import { clearRunData, loadSavedRun, recordRunResult, saveRunData } from './data/savedata.js';
import { setPlainSurfaces } from './graphics/plainSurfaces.js';
import { prepareCornerShade, setDetail, shadeRoom, shadeSamples, updateContactShadows } from './graphics/contactShade.js';
import { softLamp } from './graphics/lampFeel.js';
import { GRAPHICS_PRESETS, defaultSettings, lighterSettings, loadSettings, saveSettings } from './data/settings.js';
import { difficultyTier } from './data/balance.js';
import { SHOP_ITEMS, bankRun, buyItem, isSettled, loadWallet, takeLoadout } from './data/shop.js';
import { whenDomReady } from './core/whenDomReady.js';
import { doorOfKey, isSpentKey, keyFits, ownsAutosave, readIndexes, restartChoice, MOST_OF_A_KIND, isStacked } from './core/runRules.js';
import { avatarLoop, isGreeting, startAction, stepAction } from './entities/avatarMoves.js';
import { installLegacyEntityMethods } from './entities/LegacyEntitySystem.js';
import { installCloseUps } from './closeUpMethods.js';
import { installPuzzles } from './puzzleMethods.js';
import { createFeel, stepFeel } from './core/cameraFeel.js';
import { approach, settle, share, tremor } from './core/smoothing.js';
import { followTeammate } from './core/teammateTrail.js';
import { installMotion } from './motionMethods.js';
import { installTeamwork } from './teamMethods.js';
import { installRegister, killerPortrait } from './registerMethods.js';
import { installShop } from './shopMethods.js';
import { installNight } from './nightMethods.js';
import { lostState } from './core/lostThings.js';
import { installArrival } from './arrivalMethods.js';
import { installCheckout } from './checkoutMethods.js';
import { installDawn } from './dawnMethods.js';
import { GuestRegister } from './ui/GuestRegister.js';
import { OutfitShop } from './ui/OutfitShop.js';
import { loadOutfit, readOutfit } from './data/outfits.js';
import { dress } from './entities/outfit.js';
import { HouseRules } from './ui/HouseRules.js';
import { goldFactor, lampsOut, loadHouseRules, rulesInWords, saveHouseRules, withRules } from './data/houseRules.js';
import { GESTURES, gestureFromChat } from './core/teamwork.js';
import { RIDE_SECONDS } from './core/puzzles.js';
import { errandIn, installErrands } from './errandMethods.js';
import { errandSamples } from './props/errandPieces.js';
import { chooseTarget } from './core/closeUp.js';
import { createCreature, creatureSamples, loadMonsterModels } from './entities/monsterModels.js';
import { findRole } from '../Secret Folder/UsernameAdmin.js';
import { hotelModelSamples, loadHotelModels, copyPiece, hasSetPieces, placeSetPieces } from './props/hotelModels.js';
import { createDoorNumbers } from './props/doorNumbers.js';
import { HeldItems, heldSamples } from './props/heldItems.js';
import { NICHE, planHallway } from './world/hallway.js';
import { SCENE_AIR, SPECIAL_ROOMS } from './world/specialRooms.js';
import { SET_ROOMS, floorMapOf, furnishSetRoom, rainSample, setPlan } from './world/setRooms.js';
import { furnitureColliders, standFurniture } from './props/newFurniture.js';
import { createWindowRain, updateWeather } from './graphics/weather.js';
import { CARPET_METRES, FLOOR_METRES, PAPER_METRES, RUNNER, carpetOf, floorOfKind, groundOf, patternedPlane, plasterOf, runnerOf, wallpaperOf } from './graphics/wallpaper.js';
import { DEPTHS, WINGS, newWing, styleOf, wingOf } from './world/wings.js';
import { createWater, waterSample } from './graphics/water.js';
import { BUILD, FLOORS, doorName, floorIsKnown, floorOfRun, floorRecord, lastRoomOf, placeOf, readFloor, sceneOf, seedForFloor } from './world/floors.js';
import { HALL_SHAPES } from './world/hallShapes.js';
import { clockText, raceState } from './core/raceClock.js';
import { installRace } from './raceMethods.js';
import { itemName } from './data/itemNames.js';
import { hudHour } from './core/nightHours.js';

/** The colour of every small light that shows the way: a warm oil flame. */
const NIGHT_LAMP = 0xffb45a;
/** Night coffee: seconds without losing breath, and seconds with shaking hands afterwards. */
const COFFEE = { awake: 8, shaky: 15 };
/** The door sign: seconds you can hold it up, and seconds until you can lift it again. */
const SIGN = { up: 3, rest: 5 };
import { BUILDING, carryOldRun, discardSavedRun } from './data/rebuilt.js';
import { floorUnder, installHotelSounds } from './audio/hotelSounds.js';
import { installMonsterSounds, voicesOf } from './audio/monsterSounds.js';
import { installCoverSounds } from './audio/coverSounds.js';
import { installSmallSounds } from './audio/smallSounds.js';
import { installLobbySounds } from './audio/lobbySounds.js';
import { installWeatherSounds, stormAround } from './audio/weatherSounds.js';
import { COVER_WORDS } from './entities/coverRules.js';
import { coverSamples } from './entities/coverDrawing.js';
import { installRoomSounds, soundsOf } from './audio/roomSounds.js';
import { installDrizzleSounds } from './audio/drizzleSounds.js';
import { drizzleSamples } from './entities/drizzleDrawing.js';
import { DRIZZLE_WORDS } from './entities/drizzleRules.js';
import { installWakeupSounds } from './audio/wakeupSounds.js';
import { WAKEUP_WORDS } from './entities/wakeupRules.js';
import { installAuditorSounds } from './audio/auditorSounds.js';
import { AUDIT_WORDS } from './entities/auditorRules.js';
import { installRunnerSounds } from './audio/runnerSounds.js';
import { runnerSamples } from './entities/runnerDrawing.js';
import { RUNNER_WORDS, runnerRooms } from './entities/runnerRules.js';
import { createClocks } from './entities/visitClock.js';
import { CHASE_STAMINA } from './entities/chase.js';
import { CALL_WORDS } from './entities/callRules.js';
import { callSamples } from './entities/callLamps.js';
import { FLOWER_WORDS, prepareFlowers } from './entities/flowerRules.js';
import { petalSamples } from './entities/flowerPetals.js';
import { keepInside, layOutHotel, roomAt, throughDoor, whereTheyStand, withinReach } from './world/hotelLayout.js';
import { PostFX } from './graphics/PostFX.js';
import { DOORWAY, cullBehindDoorways } from './graphics/doorwayCull.js';
import { createDustField, updateDustField } from './graphics/DustField.js';
import { createHalo, createLightShaft } from './graphics/Glow.js';
import { LightPool, RoomLight } from './graphics/LightPool.js';
import { ShaderWarmup } from './graphics/ShaderWarmup.js';
import { PropLibrary } from './props/Props.js';
import './ui/mainmenu.css';
import './ui/hud.css';
import { dubAfter, heartSound } from './audio/heartbeat.js';
import './ui/chat.css';
import { ChatWindow } from './ui/ChatWindow.js';
import { bubbleSprite } from './ui/chatBubble.js';
import { CHAT } from './core/chatRules.js';
import { fuelLevel, iconFor, playerCount, readMessage, slotNote } from './ui/hudParts.js';
import './ui/admin-terminal.css';

        /***********************************************************************
         * 1. PROCEDURAL WEB AUDIO API SOUND SYNTHESIZER
         ***********************************************************************/
        class SoundEngine {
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

        /***********************************************************************
         * 2. HIGH-DEFINITION PROCEDURAL PBR TEXTURE & SPRITE FACTORY
         ***********************************************************************/
        class TextureFactory {
            static createWoodTexture(baseColor = '#3a2013', grainColor = '#211008') {
                const c = document.createElement('canvas');
                c.width = 256; c.height = 256;
                const ctx = c.getContext('2d');
                ctx.fillStyle = baseColor;
                ctx.fillRect(0, 0, 256, 256);

                ctx.strokeStyle = grainColor;
                for (let i = 0; i < 60; i++) {
                    ctx.lineWidth = 1 + Math.random() * 2.5;
                    ctx.globalAlpha = 0.25 + Math.random() * 0.35;
                    const x = Math.random() * 256;
                    ctx.beginPath();
                    ctx.moveTo(x, 0);
                    ctx.bezierCurveTo(x + 12, 85, x - 12, 170, x + (Math.random() - 0.5) * 14, 256);
                    ctx.stroke();
                }
                ctx.globalAlpha = 1.0;

                const tex = new THREE.CanvasTexture(c);
                tex.encoding = THREE.sRGBEncoding;
                tex.wrapS = THREE.RepeatWrapping;
                tex.wrapT = THREE.RepeatWrapping;
                return tex;
            }

            static createCeilingTexture() {
                const c = document.createElement('canvas');
                c.width = 256; c.height = 256;
                const ctx = c.getContext('2d');
                ctx.fillStyle = '#1b110c';
                ctx.fillRect(0, 0, 256, 256);
                ctx.strokeStyle = '#3d2719';
                ctx.lineWidth = 16;
                ctx.strokeRect(8, 8, 240, 240);
                ctx.strokeStyle = '#6e4e27';
                ctx.lineWidth = 3;
                ctx.strokeRect(24, 24, 208, 208);

                const tex = new THREE.CanvasTexture(c);
                tex.encoding = THREE.sRGBEncoding;
                tex.wrapS = THREE.RepeatWrapping;
                tex.wrapT = THREE.RepeatWrapping;
                tex.repeat.set(3, 5);
                return tex;
            }

            static createStoneTexture() {
                const c = document.createElement('canvas');
                c.width = 256; c.height = 256;
                const ctx = c.getContext('2d');
                ctx.fillStyle = '#18241d';
                ctx.fillRect(0, 0, 256, 256);
                for (let y = 0; y < 256; y += 32) {
                    const offset = (y / 32) % 2 === 0 ? 0 : 16;
                    for (let x = -16; x < 256; x += 32) {
                        const shade = 45 + Math.floor(Math.random() * 25);
                        ctx.fillStyle = `rgb(${shade}, ${shade + 8}, ${shade + 4})`;
                        ctx.fillRect(x + offset + 2, y + 2, 28, 28);
                    }
                }
                const tex = new THREE.CanvasTexture(c);
                tex.encoding = THREE.sRGBEncoding;
                tex.wrapS = THREE.RepeatWrapping;
                tex.wrapT = THREE.RepeatWrapping;
                tex.repeat.set(4, 6);
                return tex;
            }

            static createDoorTexture(doorNumberStr, isBoss = false) {
                const c = document.createElement('canvas');
                c.width = 512; c.height = 1024;
                const ctx = c.getContext('2d');

                const grad = ctx.createLinearGradient(0, 0, 512, 0);
                grad.addColorStop(0, isBoss ? '#220e0a' : '#331a0f');
                grad.addColorStop(0.5, isBoss ? '#3b1811' : '#4f2918');
                grad.addColorStop(1, isBoss ? '#1f0c09' : '#2d160c');
                ctx.fillStyle = grad;
                ctx.fillRect(0, 0, 512, 1024);

                ctx.strokeStyle = 'rgba(18, 7, 3, 0.35)';
                for (let i = 0; i < 85; i++) {
                    ctx.lineWidth = 2;
                    const x = Math.random() * 512;
                    ctx.beginPath();
                    ctx.moveTo(x, 0);
                    ctx.lineTo(x + (Math.random() - 0.5) * 16, 1024);
                    ctx.stroke();
                }

                const drawPanel = (x, y, pw, ph) => {
                    ctx.fillStyle = 'rgba(0,0,0,0.28)';
                    ctx.fillRect(x, y, pw, ph);
                    ctx.strokeStyle = '#1c0c06';
                    ctx.lineWidth = 10;
                    ctx.strokeRect(x, y, pw, ph);
                    ctx.strokeStyle = '#734529';
                    ctx.lineWidth = 3;
                    ctx.strokeRect(x + 8, y + 8, pw - 16, ph - 16);
                };
                drawPanel(58, 76, 396, 355);
                drawPanel(58, 495, 396, 445);

                const pGrad = ctx.createLinearGradient(116, 168, 396, 286);
                pGrad.addColorStop(0, '#f3d479');
                pGrad.addColorStop(0.5, '#c99b2e');
                pGrad.addColorStop(1, '#8c6515');
                ctx.fillStyle = pGrad;
                ctx.beginPath();
                ctx.roundRect(116, 168, 280, 122, 20);
                ctx.fill();
                ctx.strokeStyle = '#4a3208';
                ctx.lineWidth = 8;
                ctx.stroke();

                ctx.fillStyle = '#170f04';
                ctx.font = 'bold 74px "Cinzel", serif';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillText(doorNumberStr, 256, 232);

                const tex = new THREE.CanvasTexture(c);
                tex.encoding = THREE.sRGBEncoding;
                return tex;
            }

            static createPaintingTexture(variant = 0) {
                const c = document.createElement('canvas');
                c.width = 256; c.height = 192;
                const ctx = c.getContext('2d');

                if (variant % 3 === 0) {
                    const g = ctx.createLinearGradient(0, 0, 0, 192);
                    g.addColorStop(0, '#0c1322');
                    g.addColorStop(0.6, '#233142');
                    g.addColorStop(1, '#0b0e12');
                    ctx.fillStyle = g;
                    ctx.fillRect(0, 0, 256, 192);
                    ctx.fillStyle = '#e8dfc5';
                    ctx.beginPath();
                    ctx.arc(190, 52, 22, 0, Math.PI * 2);
                    ctx.fill();
                    ctx.fillStyle = '#090b10';
                    ctx.beginPath();
                    ctx.moveTo(0, 140); ctx.lineTo(70, 95); ctx.lineTo(145, 130); ctx.lineTo(256, 100); ctx.lineTo(256, 192); ctx.lineTo(0, 192);
                    ctx.fill();
                } else if (variant % 3 === 1) {
                    const g = ctx.createRadialGradient(128, 86, 10, 128, 96, 130);
                    g.addColorStop(0, '#4a2e1f');
                    g.addColorStop(1, '#0e0705');
                    ctx.fillStyle = g;
                    ctx.fillRect(0, 0, 256, 192);
                    ctx.fillStyle = '#080504';
                    ctx.beginPath();
                    ctx.arc(128, 74, 30, 0, Math.PI * 2);
                    ctx.fill();
                    ctx.beginPath();
                    ctx.ellipse(128, 165, 58, 62, 0, 0, Math.PI * 2);
                    ctx.fill();
                    ctx.fillStyle = 'rgba(255,220,160,0.45)';
                    ctx.fillRect(116, 70, 5, 3);
                    ctx.fillRect(135, 70, 5, 3);
                } else {
                    ctx.fillStyle = '#170808';
                    ctx.fillRect(0, 0, 256, 192);
                    ctx.strokeStyle = '#6b2822';
                    ctx.lineWidth = 3;
                    for (let i = 1; i <= 5; i++) {
                        ctx.strokeRect(i * 20, i * 15, 256 - i * 40, 192 - i * 30);
                    }
                    ctx.fillStyle = '#ffb45a';
                    ctx.globalAlpha = 0.25;
                    ctx.fillRect(114, 82, 28, 42);
                    ctx.globalAlpha = 1;
                }

                const tex = new THREE.CanvasTexture(c);
                tex.encoding = THREE.sRGBEncoding;
                return tex;
            }



            static createNameplateSprite(name, colorHex = '#34d399') {
                const c = document.createElement('canvas');
                c.width = 256; c.height = 64;
                const ctx = c.getContext('2d');
                ctx.fillStyle = 'rgba(0, 0, 0, 0.72)';
                ctx.beginPath();
                ctx.roundRect(12, 10, 232, 44, 14);
                ctx.fill();
                ctx.strokeStyle = colorHex;
                ctx.lineWidth = 3;
                ctx.stroke();

                ctx.fillStyle = '#ffffff';
                ctx.font = 'bold 24px Inter, sans-serif';
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillText(name.slice(0, 14), 128, 33);

                const tex = new THREE.CanvasTexture(c);
                tex.encoding = THREE.sRGBEncoding;
                const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
                sp.scale.set(1.5, 0.38, 1);
                return sp;
            }


        }

        /***********************************************************************
         * 4. PEERJS WEBRTC MULTIPLAYER & 3D AVATAR CONTROLLER
         * Allows Hosting/Joining via 4-letter Room Codes + Optional AI Co-Op Bot
         ***********************************************************************/
        /** What a game tells by itself, by its clock or because somebody asked. The other messages about puzzles mean that a hand has touched something. */
        const CLOCKWORK = new Set(['race', 'ring', 'errands', 'round', 'board', 'mirrors', 'beams', 'train', 'ask', 'state', 'lamp', 'drizzle', 'wakeup', 'audit', 'runner']);

        class MultiplayerManager {
            constructor(game) {
                this.game = game;
                this.peer = null;
                this.connections = new Map(); // peerId -> DataConnection
                this.remotePlayers = new Map(); // id -> { group, creature, targetPos, targetYaw, name, hp, hiding, crouching, light, roomNum }
                this.mode = 'solo'; // 'solo' | 'host' | 'client'
                this.roomCode = '';
                this.myId = 'local-' + Math.random().toString(36).slice(2, 7);
                this.myName = 'Explorer';
                this.lastSyncTime = 0;
                this.botActive = false;
                this.botId = 'ai-bot-helper';
                this.party = null; // { code, seed, leader, send } while playing with a lobby party
                this.outfit = loadOutfit(); // what this player wears, told to the others
                this.palette = [0x38bdf8, 0x34d399, 0xf472b6, 0xfbbf24];
            }

            /**
             * Starts or updates a shared run with the lobby party. The server relays the messages; the leader's
             * game decides rooms and monsters. Called on start and again whenever the party changes.
             */
            syncParty(party, me, send) {
                const isNewRun = this.party?.code !== party.code || this.party?.seed !== party.runSeed;
                const wasClient = this.mode === 'client';
                // After a dropped connection the same run is still going here, with everything this player carries.
                const returning = !this.party && this.game.isAlive && this.game.sessionSeed === party.runSeed;
                if (!this.party) this.disconnect(true);
                if (isNewRun || this.party?.leader !== party.leader) this.partySince = performance.now();
                this.party = { code: party.code, seed: party.runSeed, leader: party.leader, send };
                this.mode = party.leader === me ? 'host' : 'client';
                this.myId = me;
                this.myName = me.slice(0, 14);
                this.roomCode = party.code;
                { const { difficulty, rules } = party.run ?? party; this.game.difficulty = withRules(difficultyTier(difficulty), rules); } // the present run, not what the leader chooses for the next
                this.game.endEffectsOf(party.members, party.speed); // what somebody switched on for everybody goes when they go
                if (isNewRun) this.game.takePartySpeed(party.speed);
                for (const id of [...this.remotePlayers.keys()]) {
                    if (id === this.botId || party.members.includes(id)) continue;
                    this.removeRemoteAvatar(id);
                    this.addChatMessage('Hotel', `${id} left the party.`, '#f87171');
                }
                if (Boolean(party.bots?.length) !== this.botActive) this.toggleAIBot();
                if (isNewRun) {
                    if (returning) this.game.showGameScreen();
                    else this.game.enterSharedRun(party.runSeed);
                    // Someone who joins late asks the leader which room everyone is in.
                    if (this.mode === 'client') this.party.send({ type: 'hello' });
                } else if (wasClient && this.mode === 'host') {
                    this.game.showBanner('👑 The leader left. You lead the party now.');
                }
                this.game.refreshRestartButton();
                this.updateCoopHUD();
                this.game.chat?.drawTabs();
            }

            endParty() {
                if (!this.party) return;
                this.party = null;
                this.game.chat?.clear(); // the next party need not read what was said in this one
                if (this.botActive) this.toggleAIBot();
                this.disconnect(true);
                this.game.endEffectsOf([]);
                this.game.dropAdminEffects(); // whoever set the speed or god mode is no longer here to undo it
                if (this.game.isAlive) this.game.showBanner('You left the party. The run continues on your own.', 5000);
                this.game.refreshRestartButton();
            }

            generateCode() {
                const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
                let out = '';
                for (let i = 0; i < 4; i++) out += chars[Math.floor(Math.random() * chars.length)];
                return out;
            }

            setStatus(msg) {
                const el = document.getElementById('coop-status');
                if (el) el.textContent = msg;
            }

            hostSession(playerName) {
                if (typeof Peer === 'undefined') {
                    this.setStatus('⚠️ PeerJS network library unavailable offline. Use AI Co-Op Bot to test!');
                    return;
                }
                this.disconnect(true);
                this.myName = (playerName || 'Host').trim().slice(0, 14);
                this.roomCode = this.generateCode();
                this.mode = 'host';
                const peerId = `unknown-hotel-${BUILD}-${this.roomCode}`; // with the number of the building, so that an older page does not join another hotel
                this.setStatus(`Connecting Room ${this.roomCode}...`);

                try {
                    this.peer = new Peer(peerId, { debug: 1 });
                } catch (err) {
                    this.setStatus('⚠️ Could not initialize WebRTC: ' + err.message);
                    this.mode = 'solo';
                    return;
                }

                this.peer.on('open', (id) => {
                    this.myId = id;
                    this.setStatus(`🟢 Hosting Room ${this.roomCode} — Share this code with friends!`);
                    document.getElementById('coop-room-badge').classList.remove('hidden');
                    document.getElementById('coop-code-text').textContent = this.roomCode;
                    document.getElementById('btn-disconnect-coop').classList.remove('hidden');
                    this.updateCoopHUD();

                    if (!this.game.isAlive) {
                        document.getElementById('title-modal').classList.add('hidden');
                        document.getElementById('hud-layer').classList.remove('hidden');
                        this.game.startNewRun();
                    }
                    this.game.showBanner(`🏨 Co-Op Room ${this.roomCode} is LIVE! Friends can join now.`);
                });

                this.peer.on('connection', (conn) => {
                    this.setupConnection(conn);
                });

                this.peer.on('error', (err) => {
                    this.setStatus('⚠️ Network Error: ' + (err.type || err.message));
                });
            }

            joinSession(code, playerName) {
                if (typeof Peer === 'undefined') {
                    this.setStatus('⚠️ PeerJS unavailable offline.');
                    return;
                }
                const cleanCode = (code || '').trim().toUpperCase().replace(/[^A-Z0-9]/g, '');
                if (cleanCode.length !== 4) {
                    this.setStatus('⚠️ Enter a valid 4-character Room Code.');
                    return;
                }

                this.disconnect(true);
                this.myName = (playerName || 'Guest').trim().slice(0, 14);
                this.roomCode = cleanCode;
                this.mode = 'client';
                this.setStatus(`Joining Room ${cleanCode}...`);

                try {
                    this.peer = new Peer({ debug: 1 });
                } catch (err) {
                    this.setStatus('⚠️ Could not initialize WebRTC.');
                    this.mode = 'solo';
                    return;
                }

                this.peer.on('open', (id) => {
                    this.myId = id;
                    const hostPeerId = `unknown-hotel-${BUILD}-${cleanCode}`;
                    const conn = this.peer.connect(hostPeerId, { reliable: true });
                    this.setupConnection(conn);
                });

                this.peer.on('error', (err) => {
                    this.setStatus(`⚠️ Could not connect to Room ${cleanCode} (${err.type || 'offline'}).`);
                });
            }

            setupConnection(conn) {
                conn.on('open', () => {
                    this.connections.set(conn.peer, conn);
                    document.getElementById('coop-room-badge').classList.remove('hidden');
                    document.getElementById('coop-code-text').textContent = this.roomCode;
                    document.getElementById('btn-disconnect-coop').classList.remove('hidden');

                    if (this.mode === 'host') {
                        // Send current world seed & room state to newly joined client
                        conn.send({
                            type: 'welcome',
                            sessionSeed: this.game.sessionSeed,
                            currentRoomNum: this.game.currentRoomNum,
                            originZ: this.game.currentRoomData ? this.game.currentRoomData.origin.z : 0,
                            puzzles: this.game.puzzleState()
                        });
                        this.addChatMessage('System', 'A new guest has arrived.', '#34d399');
                    } else {
                        this.setStatus(`🟢 Connected to Co-Op Room ${this.roomCode}!`);
                        document.getElementById('title-modal').classList.add('hidden');
                        document.getElementById('coop-modal').classList.add('hidden');
                        document.getElementById('hud-layer').classList.remove('hidden');
                    }
                    this.updateCoopHUD();
                });

                conn.on('data', (data) => this.handleMessage(conn.peer, data));
                conn.on('error', (error) => {
                    this.setStatus(`⚠️ Peer connection error: ${error?.type || error?.message || 'unknown error'}`);
                });

                conn.on('close', () => {
                    this.connections.delete(conn.peer);
                    this.removeRemoteAvatar(conn.peer);
                    this.addChatMessage('System', 'A teammate disconnected.', '#f87171');
                    this.updateCoopHUD();
                });
            }

            broadcast(payload, excludePeerId = null) {
                if (this.party) { this.party.send(payload); return; }
                this.connections.forEach((conn, peerId) => {
                    if (peerId !== excludePeerId && conn.open) {
                        try { conn.send(payload); } catch (e) {}
                    }
                });
            }

            handleMessage(senderPeerId, msg) {
                if (!msg || !msg.type) return;

                // If host receives a message from a client, relay to other clients
                // (the server already does this for lobby parties)
                if (!this.party && this.mode === 'host' && msg.type !== 'welcome') {
                    this.broadcast(msg, senderPeerId);
                }

                if (msg.type === 'hello') {
                    const room = this.game.currentRoomNum;
                    // Everyone says hello again after a restart; only announce people who are new.
                    if (!this.remotePlayers.has(senderPeerId)) this.addChatMessage('Hotel', `${senderPeerId} joined the party.`, '#34d399');
                    if (this.mode === 'host' && room > 0 && room <= this.game.lastRoom && this.game.currentRoomData) {
                        this.party?.send({
                            type: 'welcome', sessionSeed: this.game.sessionSeed, currentRoomNum: room,
                            originZ: this.game.currentRoomData.origin.z, puzzles: this.game.puzzleState(), lastEntityRoom: this.game.lastEntityRoom, race: this.game.race ? raceState(this.game.race) : null,
                        }, senderPeerId);
                    }
                    return;
                }
                if (msg.type === 'warp') {
                    // In a party the server has checked the sender: the leader, or an account whose role allows tp.
                    if (!this.party && this.mode !== 'client') return;
                    const beside = [msg.x, msg.rz].every(Number.isFinite); // brought to a player instead of to the door
                    if (!(beside && msg.room === this.game.currentRoomNum)) {
                        this.game.suppressSpawns = msg.quiet === true; // the sender brings a monster of their own
                        try { if (!this.game.warpToRoom(msg.room, true, msg.together === true)) return; } finally { this.game.suppressSpawns = false; }
                    }
                    if (beside && this.game.isAlive) this.game.placePlayer(msg.x, this.game.currentRoomData.origin.z + msg.rz);
                    if (!this.game.hasAnnouncedMonster()) this.game.showBanner(beside ? `👥 ${senderPeerId} brought you to them.` : `👥 ${this.party ? senderPeerId : 'The leader'} moved you to Door ${this.game.doorNo(this.game.currentRoomNum)}.`);
                    return;
                }
                if (msg.type === 'admin') {
                    if (this.party) this.game.admin.receive(senderPeerId, msg);
                    return;
                }

                if (msg.type === 'welcome') {
                    if (!Number.isFinite(Number(msg.sessionSeed)) || !Number.isInteger(msg.currentRoomNum) || msg.currentRoomNum < 0 || !floorIsKnown(msg.sessionSeed) || msg.currentRoomNum > lastRoomOf(msg.sessionSeed)) return;
                    if (this.party && msg.sessionSeed !== this.party.seed) return;
                    if (this.game.waitsForFloor(msg.sessionSeed, () => this.handleMessage(senderPeerId, msg))) return; // with everything it says
                    this.game.joinRunAt(msg.sessionSeed, msg.currentRoomNum, Number(msg.originZ) || 0);
                    if (Number.isInteger(msg.lastEntityRoom)) this.game.lastEntityRoom = Math.min(msg.lastEntityRoom, this.game.currentRoomNum);
                    this.game.restorePuzzles(msg.puzzles, senderPeerId);
                    this.game.takeRace(msg.race, senderPeerId, true);
                    this.game.showBanner(`👥 Synced into Co-Op Room ${this.roomCode} (Door ${doorName(msg.currentRoomNum, msg.sessionSeed)})!`);
                } else if (msg.type === 'state') {
                    const pid = msg.id || senderPeerId;
                    if (pid === this.myId) return;
                    const state = [msg.x, msg.y, msg.z, msg.yaw, msg.hp, msg.roomNum].map(Number);
                    if (!state.every(Number.isFinite)) return;
                    if (this.party && Number.isFinite(msg.rz) && this.game.currentRoomData) state[2] = whereTheyStand(this.game.hotel, Math.trunc(state[5]), msg.rz, this.game.currentRoomData.origin.z);
                    let avatar = this.remotePlayers.get(pid);
                    const seenBefore = Boolean(avatar?.heard);
                    if (!avatar) {
                        avatar = this.createRemoteAvatar(pid, msg.name || 'Teammate');
                    }
                    avatar.targetPos.set(THREE.MathUtils.clamp(state[0], -3000, 3000), THREE.MathUtils.clamp(state[1], 0, 4), THREE.MathUtils.clamp(state[2], -3000, 3000));
                    // The avatar is modelled facing +z, while a player at yaw 0 looks toward -z.
                    avatar.targetYaw = THREE.MathUtils.clamp(state[3], -Math.PI * 8, Math.PI * 8) + Math.PI;
                    avatar.heard = { here: performance.now(), sent: Number(msg.at) }; // for moving evenly between the words
                    const wasDown = avatar.hp <= 0;
                    avatar.hp = THREE.MathUtils.clamp(state[4], 0, 100);
                    avatar.downed = THREE.MathUtils.clamp(Math.trunc(Number(msg.downed)) || 0, 0, 60);
                    if (wasDown && avatar.hp > 0) avatar.action = startAction('getup');
                    const rolled = msg.rolled === true; // inside the Runner's carpet: hidden, but in no wardrobe
                    // Which wardrobe they are in, told by newer pages; older ones only say that they hide.
                    const [closetX, closetZ] = Array.isArray(msg.closet) ? msg.closet.map(Number) : [];
                    avatar.closetAt = msg.hiding && Number.isFinite(closetX) && Number.isFinite(closetZ) && this.game.currentRoomData
                        ? { x: closetX, z: whereTheyStand(this.game.hotel, Math.trunc(state[5]), closetZ, this.game.currentRoomData.origin.z) } : null;
                    const changed = avatar.hiding !== Boolean(msg.hiding) && !rolled && !avatar.rolledAt; // into or out of a carpet opens no wardrobe
                    avatar.hiding = Boolean(msg.hiding);
                    if (avatar.rolledAt && !rolled) this.game.letGoOfMate?.(pid); // out again, also where their word of it got lost with their page
                    avatar.rolledAt = rolled ? avatar.rolledAt || performance.now() : 0;
                    avatar.gold = Number.isInteger(msg.gold) ? THREE.MathUtils.clamp(msg.gold, 0, 100000) : 0; // whose account the Night Auditor goes over
                    if (changed) this.game.teammateCloset(avatar, seenBefore); // their figure climbs in or out
                    avatar.crouching = Boolean(msg.crouching);
                    avatar.lightOn = Boolean(msg.lightOn);
                    avatar.wet = msg.wet === true; // soaked by the Drizzle: they drip and leave prints
                    this.dressAvatar(avatar, readOutfit(msg));
                    avatar.roomNum = THREE.MathUtils.clamp(Math.trunc(state[5]), 0, this.game.lastRoom + 1);
                    avatar.lastSeen = performance.now();
                    this.updateCoopHUD();
                } else if (msg.type === 'doorOpened') {
                    if (!Number.isInteger(msg.newRoomNum) || msg.newRoomNum < 1 || msg.newRoomNum > this.game.lastRoom + 1) return;
                    // In a party, only players standing in the same room go through a door together.
                    this.act(senderPeerId, 'use');
                    const ahead = msg.newRoomNum - this.game.currentRoomNum;
                    if (this.party) {
                        const room = this.game.currentRoomData;
                        if (ahead === 1 && room) this.game.syncDoorAdvance(msg.newRoomNum, room.origin.z - room.length);
                    } else if (ahead > 0) {
                        this.game.syncDoorAdvance(msg.newRoomNum, msg.nextOriginZ);
                    }
                } else if (msg.type === 'spawnEntity') {
                    // Eyes, Gloam and Figure live in one room; ignore one that arrives after we have moved on.
                    if (msg.room !== undefined && msg.room !== this.game.currentRoomNum) return;
                    // Whoever takes over the lead keeps the usual gap between monsters.
                    if (['rush', 'ambush', 'eyes', 'gloam', 'porter', 'linen', 'sitter', 'drizzle', 'wakeup', 'auditor'].includes(msg.entityType)) this.game.lastEntityRoom = this.game.currentRoomNum;
                    if (msg.entityType === 'figure') { this.game.spawnFigure(); this.game.spawnHunter(); } // in a carrying room, or in the last one
                    if (msg.entityType === 'rush') this.game.spawnRushOrAmbush(false, true);
                    if (msg.entityType === 'ambush') this.game.spawnRushOrAmbush(true, true);
                    if (msg.entityType === 'eyes' && this.game.currentRoomData) this.game.spawnEyes(this.game.currentRoomData, true);
                    if (msg.entityType === 'screech') this.game.spawnScreech(true);
                    if (['porter', 'linen', 'sitter'].includes(msg.entityType)) this.game.spawnGuest(msg.entityType, true);
                    if (msg.entityType === 'gloam' && this.game.currentRoomData) this.game.spawnGloam(this.game.currentRoomData, true);
                    if (msg.entityType === 'drizzle' && this.game.currentRoomData) this.game.spawnDrizzle(this.game.currentRoomData, true);
                    if (msg.entityType === 'wakeup' && this.game.currentRoomData) this.game.spawnWakeup(this.game.currentRoomData, true);
                    if (msg.entityType === 'auditor' && this.game.currentRoomData) this.game.spawnAuditor(this.game.currentRoomData, true);
                    if (msg.entityType === 'runner' && this.game.currentRoomData) this.game.layRunner(this.game.currentRoomData, { fromNetwork: true }); // an administrator's
                    if (msg.entityType === 'concierge') this.game.sendConcierge(this.game.currentRoomData);
                } else if (msg.type === 'gesture') {
                    this.act(senderPeerId, String(msg.clip));
                } else if (msg.type === 'helpUp') {
                    this.act(senderPeerId, 'use');
                    if (msg.target === this.myId) this.game.getUp(String(msg.name || senderPeerId).slice(0, 24));
                } else if (msg.type === 'puzzle') {
                    if (!(CLOCKWORK.has(msg.what) || msg.news?.what === 'staff') || msg.used === true || msg.turns === true) this.act(senderPeerId, 'use');
                    this.game.receivePuzzle(msg, senderPeerId);
                } else if (msg.type === 'chat') {
                    if (isGreeting(msg.text)) this.act(senderPeerId, 'wave');
                    this.addChatMessage(msg.name || 'Teammate', msg.text, this.remotePlayers.get(senderPeerId)?.cssColor ?? '#38bdf8', this.party ? msg.role : '', msg.whisper === true ? senderPeerId : '');
                    this.popBubble(senderPeerId, msg.text);
                }
            }

            /** Hat and coat of a teammate, when they have changed. */
            dressAvatar(avatar, outfit) {
                if (avatar.outfit?.hat === outfit.hat && avatar.outfit?.coat === outfit.coat) return;
                avatar.outfit = outfit;
                dress(avatar.creature, outfit, avatar.accent);
            }

            /** Lets a teammate's avatar play a clip once: using something, or waving hello. */
            act(id, clip) {
                const avatar = this.remotePlayers.get(id);
                const action = startAction(clip);
                if (avatar && action) avatar.action = action;
            }

            /** `whom`: a teammate to whisper to, or '' for the whole party. */
            sendChat(text, whom = '') {
                const gesture = gestureFromChat(text); // for everyone, unlike the Admin commands
                if (gesture) { this.game.makeGesture(gesture); return; }
                if ((text || '').trim().startsWith('/')) { this.game.runChatCommand(text.trim()); return; }
                const clean = (text || '').trim().slice(0, CHAT.length);
                if (!clean) return;
                if (whom && !(this.party && this.remotePlayers.has(whom))) { this.addChatMessage('Hotel', `${whom} is not here any more.`); return; }
                this.addChatMessage(this.myName, clean, '#fbbf24', this.party ? findRole(this.game.ownerSession?.role) : '', whom, true);
                const message = { type: 'chat', name: this.myName, text: clean };
                // The server lets one message through every 0.7 seconds. A quick second one waits, instead of getting lost.
                const now = performance.now();
                const at = Math.max(now, this.chatFree ?? 0);
                this.chatFree = at + 750;
                setTimeout(() => { if (whom) this.party?.send(message, whom); else this.broadcast(message); }, at - now);
            }

            /** `whom`: null for the hotel's own notices, '' for the party, a name for a whisper with them. */
            addChatMessage(sender, text, color = '#fbbf24', role = '', whom = null, own = false) {
                this.game.chat?.add({ sender, text, color, role, whom, own });
            }

            /** Teammates you can whisper to. */
            chatMates() {
                return this.party ? [...this.remotePlayers.keys()].filter((id) => id !== this.botId) : [];
            }

            /** What a teammate says hangs over their head for a moment. */
            popBubble(id, text) {
                const avatar = this.remotePlayers.get(id);
                if (!avatar) return;
                this.dropBubble(avatar);
                const sprite = bubbleSprite(text);
                if (!sprite) return;
                avatar.group.add(sprite);
                avatar.bubble = { sprite, left: CHAT.bubble }; avatar.nameplate.visible = false; // it takes the place of the name
            }

            dropBubble(avatar) {
                if (!avatar.bubble) return;
                const { sprite } = avatar.bubble;
                avatar.bubble = null; avatar.nameplate.visible = true;
                sprite.parent?.remove(sprite);
                sprite.material.map.dispose();
                sprite.material.dispose();
            }

            createRemoteAvatar(id, name) {
                const idx = this.remotePlayers.size % this.palette.length;
                const accentHex = this.palette[idx];
                const cssColor = '#' + accentHex.toString(16).padStart(6, '0');

                const creature = createCreature('explorer', { accent: accentHex });
                creature.play('idle');
                const group = creature.mesh;

                // The glow of the lantern in the teammate's right hand
                const heldLight = new RoomLight(0xffcb7d, 0.85, 8);
                heldLight.position.set(0.5, 1.0, 0.45);

                const nameplate = TextureFactory.createNameplateSprite(name, cssColor);
                nameplate.position.y = 2.38;

                group.add(heldLight, nameplate);
                this.game.scene.add(group);

                const avatar = {
                    id,
                    name,
                    cssColor,
                    accent: accentHex,
                    group,
                    creature,
                    speed: 0,
                    heldLight,
                    nameplate,
                    action: null,
                    down: false,
                    targetPos: this.game.playerPos.clone().add(new THREE.Vector3(1.2, 0, 0)),
                    targetYaw: Math.PI,
                    hp: 100,
                    hiding: false,
                    crouching: false,
                    lightOn: true,
                    roomNum: this.game.currentRoomNum,
                    lastSeen: performance.now()
                };
                group.position.copy(avatar.targetPos);
                group.visible = !this.game.dawn; // update() shows it again in the next run
                this.remotePlayers.set(id, avatar);
                this.updateCoopHUD();
                this.game.chat?.drawTabs();
                return avatar;
            }

            removeRemoteAvatar(id) {
                const av = this.remotePlayers.get(id);
                if (av) {
                    this.dropBubble(av);
                    this.game.leaveWardrobe?.(av);
                    this.game.disposeEntityMesh(av.group);
                    this.remotePlayers.delete(id);
                    this.game.letGoOfMate?.(id); // out of the Runner's carpet, if they were in it
                }
            }

            toggleAIBot() {
                this.botActive = !this.botActive;
                if (this.botActive) {
                    this.dressAvatar(this.createRemoteAvatar(this.botId, 'Hotel Buddy (AI)'), { hat: 'bellhop', coat: 'claret' });
                    this.addChatMessage('Hotel Buddy (AI)', 'Ready to explore The Hotel together!', '#34d399');
                    this.game.showBanner('🤖 A hotel buddy has joined you.');
                } else {
                    this.removeRemoteAvatar(this.botId);
                    this.game.showBanner('🤖 AI Co-Op Teammate left.');
                }
                this.updateCoopHUD();
            }

            disconnect(silent = false) {
                this.connections.forEach(c => { try { c.close(); } catch (e) {} });
                this.connections.clear();
                if (this.peer) {
                    try { this.peer.destroy(); } catch (e) {}
                    this.peer = null;
                }
                this.remotePlayers.forEach((av, id) => {
                    if (id !== this.botId) this.removeRemoteAvatar(id);
                });
                this.mode = 'solo';
                this.roomCode = '';
                document.getElementById('coop-room-badge').classList.add('hidden');
                document.getElementById('btn-disconnect-coop').classList.add('hidden');
                if (!silent) this.setStatus('Solo Mode (Disconnected)');
                this.updateCoopHUD();
            }

            /** A teammate's figure at a wardrobe (closeUpMethods.js): no name floats there, and no lamp shines from inside. */
            showClimbing(av, at, dt) {
                av.group.position.set(at.x, at.y, at.z);
                av.group.rotation.y = at.yaw;
                av.group.scale.y = 1;
                av.group.visible = !at.mine && !this.isApart(av);
                av.heldLight.intensity = !av.hiding && av.lightOn ? 0.85 : 0;
                av.nameplate.visible = false;
                if (av.bubble) {
                    av.bubble.left -= dt;
                    if (av.bubble.left <= 0) { this.dropBubble(av); av.nameplate.visible = false; }
                }
                av.action = null;
                av.speed = 0;
                av.down = false;
                const once = at.clip === 'closet_in' || at.clip === 'closet_out';
                av.creature.play(at.clip, { fade: 0.12, next: once ? '' : null });
                av.creature.update(dt, 0);
            }

            /** Whether a party member is somewhere we cannot walk to: teleported away, or behind a door that has shut. */
            isApart(avatar) {
                if (!this.party || avatar.id === this.botId || avatar.roomNum === this.game.currentRoomNum) return false;
                return !withinReach(this.game.hotel, this.game.firstOpenRoom, this.game.currentRoomNum, avatar.targetPos.z);
            }

            /**
             * Whether this game picks the monsters for its room. The leader does for everyone in the same room;
             * a player who has been teleported somewhere else on their own gets their own.
             */
            decidesMonsters(roomNum) {
                if (this.mode !== 'client') return true;
                if (!this.party || this.movedTogether) return false;
                const leader = this.remotePlayers.get(this.party.leader);
                if (!leader) return performance.now() - (this.partySince ?? 0) > 6000; // a leader who never says where they are leads nobody
                return leader.roomNum !== roomNum && leader.roomNum !== roomNum - 1;
            }

            /** Whether the leader stands in this room already. What rose there was announced before this player came, so their own game has to pick it once more. */
            leaderIsIn(roomNum) {
                return this.mode === 'client' && Boolean(this.party) && !this.movedTogether && this.remotePlayers.get(this.party.leader)?.roomNum === roomNum;
            }

            updateCoopHUD() {
                const box = document.getElementById('coop-hud-list');
                if (!box) return;
                // Players report many times a second; only touch the page when something shown here has changed.
                const shown = JSON.stringify([this.mode, this.roomCode, this.remotePlayers.size, ...[...this.remotePlayers.values()].map((av) => [av.name, av.cssColor, Math.ceil(av.hp), av.downed, av.hiding, Boolean(av.rolledAt), this.isApart(av) && av.roomNum])]);
                if (shown === this.shownHUD) return;
                this.shownHUD = shown;
                if (this.mode === 'solo' && this.remotePlayers.size === 0) {
                    box.classList.add('hidden');
                    return;
                }
                box.classList.remove('hidden');
                box.replaceChildren();
                if (this.roomCode) {
                    const header = document.createElement('div');
                    header.className = 'flex items-center justify-between text-emerald-300 font-bold pb-1 border-b border-emerald-800/50';
                    const code = document.createElement('span');
                    code.textContent = `👥 ROOM ${String(this.roomCode).slice(0, 8)}`;
                    const count = document.createElement('span');
                    count.textContent = playerCount(this.remotePlayers.size + 1);
                    header.append(code, count);
                    box.append(header);
                }
                this.remotePlayers.forEach(av => {
                    const place = this.isApart(av) ? ` · Door ${this.game.doorNo(av.roomNum)}` : '';
                    const statusIcon = (av.hp <= 0 ? (av.downed > 0 ? `🆘 Down · ${av.downed} s` : '💀') : (av.rolledAt ? '🌀 Rolled up' : av.hiding ? '🚪 Hiding' : `❤️ ${Math.ceil(av.hp)}`)) + place;
                    const row = document.createElement('div');
                    row.className = 'flex items-center justify-between text-amber-100';
                    const name = document.createElement('span');
                    name.className = 'truncate max-w-[115px] font-semibold';
                    name.style.color = /^#[0-9a-f]{6}$/i.test(av.cssColor) ? av.cssColor : '#d4af37';
                    name.textContent = String(av.name ?? 'Teammate').slice(0, 24);
                    const status = document.createElement('span');
                    status.className = 'font-mono-code text-[10px]';
                    status.textContent = statusIcon;
                    row.append(name, status);
                    box.append(row);
                });
            }

            /** Tells the others where this player is and how they are, about fifteen times a second. */
            tellState() {
                if ((this.party || this.connections.size > 0) && performance.now() - this.lastSyncTime > 65) {
                    this.lastSyncTime = performance.now();
                    this.broadcast({
                        type: 'state',
                        id: this.myId,
                        name: this.myName,
                        at: Math.round(performance.now()), // our clock: it keeps an even beat, the network does not
                        x: this.game.playerPos.x,
                        y: this.game.playerPos.y,
                        z: this.game.playerPos.z,
                        rz: this.game.playerPos.z - (this.game.currentRoomData?.origin.z ?? 0), // rooms start at different places for each player
                        yaw: this.game.yaw,
                        crouching: this.game.isCrouching || Boolean(this.game.seat), // whoever sits is lower as well
                        hiding: this.game.isHiding,
                        // where the wardrobe is, so that the others see you climb into the right one
                        ...(this.game.isHiding && this.game.hideView ? { closet: [this.game.hideView.closet.x, this.game.hideView.closet.z - (this.game.currentRoomData?.origin.z ?? 0)] } : {}),
                        hp: this.game.hp,
                        downed: Math.max(0, Math.ceil(this.game.down?.left ?? 0)),
                        lightOn: this.game.carriesLight(), // the flowers of the winter garden feel it
                        wet: this.game.soaked > 0,
                        rolled: Boolean(this.game.rolled),
                        gold: Math.max(0, Math.floor(this.game.gold || 0)),
                        hat: this.outfit.hat,
                        coat: this.outfit.coat,
                        roomNum: this.game.currentRoomNum
                    });
                }
            }

            update(dt, elapsed) {
                this.tellState();

                // Update AI Co-Op Bot if active (follows player, hides when Rush spawns!)
                if (this.botActive && this.remotePlayers.has(this.botId)) {
                    const bot = this.remotePlayers.get(this.botId);
                    const rushDanger = Boolean(this.game.rushEntity);
                    bot.hiding = rushDanger;
                    bot.crouching = this.game.isCrouching;
                    const desired = this.game.playerPos.clone().add(new THREE.Vector3(1.5, 0, 1.4));
                    if (this.game.currentRoomData) {
                        const hw = this.game.currentRoomData.width / 2 - 1.1;
                        desired.x = Math.max(-hw, Math.min(hw, desired.x));
                    }
                    bot.targetPos.lerp(desired, share(dt, 2.8));
                    const dx = this.game.playerPos.x - bot.group.position.x;
                    const dz = this.game.playerPos.z - bot.group.position.z;
                    bot.targetYaw = Math.atan2(dx, dz);
                }

                // 3. Smoothly interpolate & animate all 3D teammate avatars
                this.remotePlayers.forEach(av => {
                    const prev = av.group.position.clone();
                    // Someone arriving from another room, or a whole party moving, must not glide across the hotel.
                    const jump = !av.group.visible || av.group.position.distanceTo(av.targetPos) > 12;
                    const seen = followTeammate(av, performance.now(), jump); // evenly, between the last words from them
                    // Climbing into a wardrobe, shivering in it or climbing out: then the wardrobe says where they are.
                    const climbing = av.id !== this.botId ? this.game.updateTeammateCloset(av, dt, seen) : null;
                    if (climbing) { this.showClimbing(av, climbing, dt); return; }
                    if (!av.nameplate.visible && !av.bubble) av.nameplate.visible = true;
                    av.group.position.set(seen.x, jump ? (av.hp <= 0 ? 0.12 : 0) : approach(av.group.position.y, av.hp <= 0 ? 0.12 : 0, dt, 14), seen.z);
                    av.group.rotation.y = seen.yaw;
                    const down = av.hp <= 0;
                    av.group.scale.y = approach(av.group.scale.y, av.crouching && !down ? 0.84 : 1, dt, 12);
                    // A body lies where it fell. Only behind a door that has slammed shut nobody can reach it: hide its name too.
                    const leftBehind = down && av.targetPos.z > (this.game.hotel?.[this.game.firstOpenRoom]?.originZ ?? Infinity);
                    av.group.visible = (!av.hiding || Boolean(av.rolledAt)) && !leftBehind && !this.isApart(av);
                    av.heldLight.intensity = av.lightOn && !av.hiding && !down ? 0.85 : 0;
                    // Rolled up by the Runner: once the tongue is down over them, only their name shows, low over the roll.
                    const gone = Boolean(av.rolledAt) && performance.now() - av.rolledAt >= 520;
                    if (gone !== Boolean(av.gone)) { av.gone = gone; for (const child of av.group.children) if (child !== av.nameplate && child !== av.bubble?.sprite) child.visible = !gone; }
                    av.nameplate.position.y = down || gone ? 1.1 : (av.outfit?.hat ?? 'cap') === 'cap' ? 2.38 : 2.7;
                    if (av.bubble) {
                        av.bubble.left -= dt;
                        av.bubble.sprite.position.y = av.nameplate.position.y - 0.17;
                        av.bubble.sprite.material.opacity = Math.max(0, Math.min(1, av.bubble.left / 0.6));
                        if (av.bubble.left <= 0) this.dropBubble(av);
                    }

                    const moved = jump ? 0 : av.group.position.distanceTo(prev);
                    av.speed = approach(av.speed, moved / Math.max(dt, 0.001), dt, 12);
                    if (down) {
                        av.action = null;
                        av.speed = 0;
                        if (!av.down) av.creature.play('fall', { fade: 0.08, next: av.downed > 0 ? 'downed' : '' });
                    } else {
                        av.action = stepAction(av.action, av.speed, dt);
                        if (av.action?.started) av.creature.play(av.action.clip, { next: '' });
                        else av.creature.play(avatarLoop({ speed: av.speed, crouching: av.crouching, scared: Boolean(this.game.rushEntity || this.game.liveryEntity), was: av.creature.current?.getClip().name }), { fade: av.down ? 0 : 0.18 });
                    }
                    av.down = down;
                    av.creature.update(dt, av.speed);
                });
            }
        }

        /***********************************************************************
         * 5. MAIN HD 3D GAME ENGINE & STATE CONTROLLER
         ***********************************************************************/
        /** What the browser will tell us about this machine, to choose the first graphics preset. */
        function describeDevice() {
            let gpu = '';
            try {
                const gl = document.createElement('canvas').getContext('webgl');
                const info = gl?.getExtension('WEBGL_debug_renderer_info');
                gpu = String(gl?.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '');
                gl?.getExtension('WEBGL_lose_context')?.loseContext();
            } catch { /* no WebGL: the engine reports that itself */ }
            return { userAgent: navigator.userAgent, cores: navigator.hardwareConcurrency, memory: navigator.deviceMemory, gpu };
        }

        class DoorsHotelGame {
            constructor() {
                this.canvas = document.getElementById('game-canvas');
                this.device = describeDevice();
                this.settings = loadSettings(this.device);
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
                this.sound = new SoundEngine();
                this.sound.setVolume(this.settings.volume);
                this.highQuality = true;
                this.isLegacyGame = true;
                this.noclip = false;
                this.godmode = false;
                this.timeScale = 1;
                this.effectsFrom = new Map(); // what others have switched on here, and who
                this.sessionSeed = Math.floor(Math.random() * 999999) + 1;

                this.slowSeconds = 0;
                this.frameWindow = { time: 0, frames: 0 };

                // Three.js Scene + ACES Filmic Tone Mapping + Shadows
                this.scene = new THREE.Scene();
                this.scene.background = new THREE.Color(0x070403);
                this.scene.fog = new THREE.FogExp2(0x0a0605, 0.052);

                this.camera = new THREE.PerspectiveCamera(72, window.innerWidth / window.innerHeight, 0.08, 95);
                this.scene.add(this.camera);

                // Some embedded browsers (for example VS Code's built-in preview) refuse a high-performance, antialiased
                // context. Try progressively simpler contexts before giving up with a readable message.
                const rendererAttempts = [
                    { antialias: true, powerPreference: 'high-performance' },
                    { antialias: false },
                    { antialias: false, failIfMajorPerformanceCaveat: false, powerPreference: 'low-power' },
                ];
                let rendererError = null;
                for (const options of rendererAttempts) {
                    try {
                        this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, ...options });
                        break;
                    } catch (error) {
                        rendererError = error;
                        console.warn('WebGL context attempt failed:', options, error);
                    }
                }
                if (!this.renderer) {
                    throw new Error(`WebGL is unavailable in this browser (${rendererError?.message ?? 'no details'}). Open http://localhost:5173 in Chrome or Edge instead of an embedded preview`);
                }
                this.renderer.info.autoReset = false; // counted per frame, across shadows and post-processing
                this.renderer.setSize(window.innerWidth, window.innerHeight);
                this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
                this.renderer.outputEncoding = THREE.sRGBEncoding;
                this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
                this.renderer.toneMappingExposure = 1.0;
                this.renderer.shadowMap.enabled = true;
                this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
                // The rooms behind an open door are drawn only as far as the doorways show them (graphics/doorwayCull.js).
                cullBehindDoorways(this.renderer, this.scene, () => (this.noclip || !this.activeRooms?.length ? null : { camera: this.camera, rooms: this.activeRooms, hotel: this.hotel }));

                // HD pipeline: MSAA scene -> bloom -> grade/sRGB/vignette/grain (see graphics/PostFX.js).
                this.postFX = null;
                this.composer = null;
                this.bloomPass = null;
                try {
                    this.postFX = new PostFX(this.renderer, this.scene, this.camera);
                    this.composer = this.postFX.composer;
                    this.bloomPass = this.postFX.bloomPass;
                } catch (error) {
                    console.warn('Post-processing is unavailable; using direct rendering.', error);
                    this.postFX?.dispose();
                    this.postFX = null;
                    this.composer = null;
                    this.bloomPass = null;
                }

                this.viewmodel = new HeldItems(this.camera);
                this.multiplayer = new MultiplayerManager(this);
                this.chat = new ChatWindow({
                    mates: () => this.multiplayer.chatMates(),
                    mayOpen: () => Boolean(this.currentRoomData) && (this.isAlive || Boolean(this.down)) && !this.admin?.opened && !this.isMenuOpen(),
                    send: (text, whom) => this.multiplayer.sendChat(text, whom),
                });
                this.ownerSession = null;
                this.adminAccess = ''; // the account and role whose Admin commands are switched on
                this.admin = new Admin({ game: this, scene: this.scene, player: this, entities: null });
                this.accountMenu = new MultiplayerMenu({
                    onSession: (session) => {
                        this.ownerSession = session; // null after signing out
                        this.multiplayer.myName = session?.username.slice(0, 14) ?? 'Explorer';
                        const accountButton = document.getElementById('old-menu-account');
                        if (accountButton) accountButton.textContent = session ? `Account: ${session.username}` : 'Login / Sign Up';
                        // Also called when the server changes this account's role, so powers come and go with it.
                        const access = session && this.admin.hasAccess() ? `${session.username} ${findRole(session.role) ?? ''}` : '';
                        if (access === this.adminAccess) return;
                        if (this.adminAccess) this.dropAdminEffects();
                        if (access) this.admin.write(`Admin commands ready for ${access.trim()}.`, 'system');
                        else this.admin.close();
                        this.adminAccess = access;
                    },
                    onRoleUpdate: ({ username, role }) => {
                        const news = role === 'Player' ? `${username} no longer has a role.` : `${username} is now ${role}.`;
                        this.multiplayer.addChatMessage('Hotel', news, '#e8c872');
                        this.admin.write(news, 'system');
                        if (username === this.ownerSession?.username && this.admin.hasAccess()) this.showBanner(`You are now ${role}. Press / for the terminal, or type /help in chat.`, 6000);
                    },
                    onServerError: (message) => {
                        this.admin.write(message, 'error');
                        if (this.multiplayer.party) this.multiplayer.addChatMessage('Hotel', message, '#f87171');
                    },
                    onPartyStarted: (party) => {
                        const begin = (current) => {
                            const { ws, me } = this.accountMenu;
                            // Hide the lobby without closing it: closing would disconnect this player from the party.
                            this.accountMenu.root.hidden = true;
                            this.multiplayer.syncParty(current, me, (data, to) => ws.sendCoop(data, to));
                        };
                        if (party.finished && this.multiplayer.party?.seed !== party.runSeed) { // they are out already: a newcomer waits here for the next run
                            this.accountMenu.setLobbyStatus('They have just got out. You will come along on the next run.', 'ok');
                            return;
                        }
                        if (this.multiplayer.party?.code === party.code && this.multiplayer.party.seed === party.runSeed) { begin(party); return; } // the run that is going on
                        if (!floorIsKnown(party.runSeed)) { this.accountMenu.setLobbyStatus('This party is on a floor that your page does not know yet. Please reload the page.', 'error'); return; }
                        const floor = floorOfRun(party.runSeed);
                        if (this.modelsLoaded && this.floorIsReady(floor)) { begin(party); return; }
                        // Rooms and teammates built before the models are there would stay bare for the whole run, and
                        // whoever asks the leader where everybody is before that gets an answer they cannot use yet.
                        this.accountMenu.setPreparing(party.code);
                        this.loadFloor(floor).then(() => { this.accountMenu.setPreparing(null); const now = this.accountMenu.party; if (now?.started && now.code === party.code) begin(now); });
                    },
                    onPartyLeft: () => { this.callOffStart(); this.multiplayer.endParty(); },
                    onStart: () => this.startParty(),
                    onRegister: () => this.openGuestRegister(),
                    onParty: (party) => {
                        const floor = readFloor(party.floor);
                        if (floor > 1 && !this.isAlive) this.loadFloor(floor); // while everybody still stands at the desk
                        if (!this.startTicket) return;
                        if (this.startTicket.asked === floor) this.startTicket.seen = true; // the choice has come back from the server
                        else if (this.startTicket.seen && this.modelsLoaded) this.callOffStart(); // the leader wants to go somewhere else after all
                    },
                    onRules: (party, onChange) => this.openPartyRules(party, onChange),
                    onCoop: (from, data) => { if (this.multiplayer.party) this.multiplayer.handleMessage(from, data); },
                });
                this.accountMenu.restoreSession();

                // PBR Textures & Materials
                this.woodTex = TextureFactory.createWoodTexture('#3f2213', '#1f0e07');
                this.darkWoodTex = TextureFactory.createWoodTexture('#29150c', '#120804');
                this.ceilingTex = TextureFactory.createCeilingTexture();
                this.stoneTex = TextureFactory.createStoneTexture();
                this.paintingTexes = [0, 1, 2].map(v => TextureFactory.createPaintingTexture(v));

                this.brassMat = new THREE.MeshStandardMaterial({ color: 0xd9b24c, metalness: 0.82, roughness: 0.26 });
                this.woodMat = new THREE.MeshStandardMaterial({ map: this.woodTex, roughness: 0.62, metalness: 0.08 });
                this.darkWoodMat = new THREE.MeshStandardMaterial({ map: this.darkWoodTex, roughness: 0.68, metalness: 0.06 });
                this.props = new PropLibrary({
                    woodMat: this.woodMat, darkWoodMat: this.darkWoodMat, brassMat: this.brassMat,
                    paintingTexes: this.paintingTexes,
                    createDoorTexture: (numStr, isBoss) => TextureFactory.createDoorTexture(numStr, isBoss),
                });

                // Core Player State
                this.hp = 100;
                this.gold = 0;
                this.currentRoomNum = 0;
                this.oldNews = carryOldRun(); // the hotel has been rebuilt since: an older run goes on behind the same door
                this.savedRun = loadSavedRun();
                this.autosaveElapsed = 0;
                this.isAlive = false;
                this.isPaused = true;
                this.isCrouching = false;
                this.isSprinting = false;
                this.isHiding = false;
                this.speedBoostTimer = 0;
                this.starterChoice = 'lighter';
                this.screenShake = 0;
                this.stamina = 100;
                this.staminaRegenDelay = 0;
                this.exhausted = false;
                this.revivesLeft = 1;
                this.hurtPulse = 0;
                this.camHeight = 1.72;
                this.camFov = 72;
                this.lowFuelWarned = new Set();

                // Camera & Movement State
                this.playerPos = new THREE.Vector3(0, 1.7, -2.5);
                this.yaw = Math.PI;
                this.pitch = 0;
                this.moveState = { forward: false, backward: false, left: false, right: false };
                this.walkBobTimer = 0;
                this.lastStepSound = 0;

                // Inventory
                this.inventory = [];
                this.selectedSlot = 0;
                this.itemLightOn = false;
                this.userOverrodeTouchUI = false;
                this.touchUIVisible = false;

                // Dynamic Held Tool Lights
                this.playerPointLight = new THREE.PointLight(0xff7b29, 0, 9.5, 1.6);
                this.scene.add(this.playerPointLight);

                this.playerSpotLight = new THREE.SpotLight(0xfff5d6, 0, 28, Math.PI / 6.5, 0.68, 1.3);
                this.playerSpotLight.castShadow = true;
                this.playerSpotLight.shadow.mapSize.set(512, 512);
                this.playerSpotTarget = new THREE.Object3D();
                this.scene.add(this.playerSpotLight);
                this.scene.add(this.playerSpotTarget);
                this.playerSpotLight.target = this.playerSpotTarget;

                this.hemiLight = new THREE.HemisphereLight(0x5a3a2a, 0x160c0a, 0.72);
                this.scene.add(this.hemiLight);
                this.lights = new LightPool(this.scene);
                this.lights.watch(this.playerSpotLight);
                // No room is built in advance before the models are there: it would stay bare for the whole run.
                this.modelsReady = Promise.all([loadMonsterModels(), loadHotelModels()]).then(() => { this.modelsLoaded = true; this.warmup.restart(); });
                this.modelsReady.then(() => setTimeout(() => this.sound.prepareChaseTheme(), 2500)); // made quietly on the title screen
                // And the floor maps of the big rooms, one at a time, so that building one does not have to work it out.
                this.modelsReady.then(() => SET_ROOMS.forEach((kind, i) => setTimeout(() => {
                    const map = this.settings.plain ? null : floorMapOf(kind);
                    if (map) prepareCornerShade(map);
                }, 1200 + i * 90)));
                // Draws the wallpapers and carpets one by one while the title screen is up, so that no run has to wait for them.
                // Where the flowers of the Winter Garden can stand is worked out in the same quiet time.
                [...Object.keys(WINGS).flatMap((wing) => [() => wallpaperOf(wing), () => wallpaperOf(wing, true), () => carpetOf(wing), () => runnerOf(wing)]), () => floorOfKind('wood'), () => floorOfKind('stone'), () => plasterOf(false), () => plasterOf(true), () => prepareFlowers(setPlan('glasshouse'))].forEach((draw, i) => setTimeout(draw, 700 + i * 60));
                this.warmup = new ShaderWarmup(this.renderer, this.scene, this.camera, () => this.createShaderSamples());

                this.initAmbientParticles();

                this.hotel = [];
                this.hotelRooms = new Map(); // every room built so far, whether you can see it or not
                this.firstOpenRoom = 0;
                this.activeRooms = []; // the ones in sight
                this.interactables = [];
                this.currentRoomData = null;

                this.rushEntity = null;
                this.screechEntity = null;
                this.eyesEntity = null;
                this.figureEntity = null;
                this.seekEntity = null;
                this.lastEntityRoom = -10;
                this.nextLegacyEntityId = 1;

                this.runIsShared = false;
                this.difficulty = difficultyTier();

                this.clock = new THREE.Clock();
                this.statsElement = document.createElement('output');
                this.statsElement.className = 'legacy-stats';
                this.statsElement.hidden = true;
                document.body.append(this.statsElement);
                this.statsFrames = 0;
                this.statsElapsed = 0;
                this.setupEventListeners();
                // Optional screens must never take the whole game down if one of them fails.
                for (const [label, init] of [['settings panel', () => this.initSettingsPanel()], ['Cloakroom', () => this.initShop()], ['settings', () => this.applySettings()]]) {
                    try { init(); } catch (error) { console.error(`The ${label} failed to initialise:`, error); }
                }
                this.detectMobileOrSmallScreen();
                this.updateStartButton();
                // A run that ends in another tab cannot be resumed here any more.
                window.addEventListener('storage', () => { if (!this.isAlive) { this.savedRun = loadSavedRun(); this.updateStartButton(); } });
                this.updateInventoryUI();
                window.addEventListener('pagehide', () => this.autoSaveRun(true));
                document.addEventListener('visibilitychange', () => {
                    const hidden = document.visibilityState === 'hidden';
                    if (hidden) this.autoSaveRun(true);
                    const { masterGain, volume } = this.sound;
                    if (masterGain) masterGain.gain.value = hidden ? 0 : volume ?? 0.55; // no frame runs in a hidden tab to quieten the monsters
                });
                this.animate();
            }

            initAmbientParticles() {
                this.dustPoints = createDustField(260);
                this.scene.add(this.dustPoints);
            }

            setTouchUIVisible(visible) {
                this.touchUIVisible = Boolean(visible);
                const wrapper = document.getElementById('mobile-controls-wrapper');
                if (wrapper) wrapper.classList.toggle('hidden', !this.touchUIVisible);
            }

            detectMobileOrSmallScreen() {
                const hasTouchPoints = ('ontouchstart' in window) || navigator.maxTouchPoints > 0 || navigator.msMaxTouchPoints > 0;
                const coarse = window.matchMedia?.('(pointer: coarse)').matches ?? false;
                const noHover = window.matchMedia?.('(hover: none)').matches ?? false;
                const mobileUA = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
                const width = Math.min(window.innerWidth, document.documentElement.clientWidth || window.innerWidth);
                const height = Math.min(window.innerHeight, document.documentElement.clientHeight || window.innerHeight);
                const phoneSized = width <= 920 || (coarse && Math.max(width, height) <= 1024);
                if (!this.userOverrodeTouchUI) this.setTouchUIVisible((hasTouchPoints && (coarse || noHover || mobileUA)) || phoneSized);
            }

            setupEventListeners() {
                const handleViewportResize = () => {
                    this.camera.aspect = window.innerWidth / window.innerHeight;
                    this.camera.updateProjectionMatrix();
                    this.fitPixels(); // the window may stand on another screen now
                    this.renderer.setSize(window.innerWidth, window.innerHeight);
                    if (this.postFX) this.postFX.setSize(window.innerWidth, window.innerHeight);
                    else this.composer?.setSize(window.innerWidth, window.innerHeight);
                    this.detectMobileOrSmallScreen();
                };
                window.addEventListener('resize', handleViewportResize);
                // Another screen can have finer pixels while the window keeps its size: then there is no resize.
                const watchPixels = () => window.matchMedia?.(`(resolution: ${window.devicePixelRatio}dppx)`)?.addEventListener?.('change', () => { handleViewportResize(); watchPixels(); }, { once: true });
                watchPixels();
                window.addEventListener('orientationchange', handleViewportResize);

                const touchToggle = document.getElementById('btn-touch-toggle');
                touchToggle?.addEventListener('click', () => {
                    this.userOverrodeTouchUI = true;
                    this.setTouchUIVisible(!this.touchUIVisible);
                });

                document.getElementById('btn-gfx-toggle').addEventListener('click', () => this.openOptions());

                // Desktop Pointer Lock + Mouse Drag Look
                let isDraggingLook = false;
                let prevMouse = { x: 0, y: 0 };

                this.canvas.addEventListener('click', () => {
                    if (this.admin.opened) { this.admin.close(); return; } // one click goes back to the game
                    if (!(this.isAlive || (this.dawn && !this.dawn.over)) || this.isPaused) return;
                    this.sound.init();
                    if (document.pointerLockElement !== this.canvas && this.canvas.requestPointerLock) {
                        try { this.canvas.requestPointerLock()?.catch?.(() => {}); } catch (e) {}
                    }
                });

                this.canvas.addEventListener('mousedown', (e) => {
                    if (e.button === 0) {
                        isDraggingLook = true;
                        prevMouse.x = e.clientX;
                        prevMouse.y = e.clientY;
                    }
                });
                window.addEventListener('mouseup', () => { isDraggingLook = false; });

                window.addEventListener('mousemove', (e) => {
                    if (!(this.isAlive || (this.dawn && !this.dawn.over)) || this.isPaused || this.admin.opened) return;
                    if (document.pointerLockElement === this.canvas) {
                        this.yaw -= e.movementX * this.settings.sensitivity;
                        this.pitch = Math.max(-1.35, Math.min(1.35, this.pitch - e.movementY * this.settings.sensitivity));
                    } else if (isDraggingLook) {
                        const dx = e.clientX - prevMouse.x;
                        const dy = e.clientY - prevMouse.y;
                        prevMouse.x = e.clientX;
                        prevMouse.y = e.clientY;
                        const dragScale = this.settings.sensitivity * 1.75;
                        this.yaw -= dx * dragScale;
                        this.pitch = Math.max(-1.35, Math.min(1.35, this.pitch - dy * dragScale));
                    }
                });

                // Keep swipe-to-look gestures on touchscreens without drawing touch controls.
                let touchLookId = null;
                let prevTouch = { x: 0, y: 0 };
                this.canvas.addEventListener('touchstart', (e) => {
                    if (!(this.isAlive || (this.dawn && !this.dawn.over))) return;
                    this.sound.init();
                    for (let i = 0; i < e.changedTouches.length; i++) {
                        const t = e.changedTouches[i];
                        if (touchLookId === null) {
                            touchLookId = t.identifier;
                            prevTouch.x = t.clientX;
                            prevTouch.y = t.clientY;
                            break;
                        }
                    }
                }, { passive: false });

                this.canvas.addEventListener('touchmove', (e) => {
                    if (!(this.isAlive || (this.dawn && !this.dawn.over))) return;
                    e.preventDefault();
                    for (let i = 0; i < e.changedTouches.length; i++) {
                        const t = e.changedTouches[i];
                        if (t.identifier === touchLookId) {
                            const dx = t.clientX - prevTouch.x;
                            const dy = t.clientY - prevTouch.y;
                            prevTouch.x = t.clientX;
                            prevTouch.y = t.clientY;
                            this.yaw -= dx * 0.0055;
                            this.pitch = Math.max(-1.35, Math.min(1.35, this.pitch - dy * 0.0055));
                        }
                    }
                }, { passive: false });

                const endTouchLook = (e) => {
                    for (let i = 0; i < e.changedTouches.length; i++) {
                        if (e.changedTouches[i].identifier === touchLookId) touchLookId = null;
                    }
                };
                this.canvas.addEventListener('touchend', endTouchLook);
                this.canvas.addEventListener('touchcancel', endTouchLook);

                // T opens the chat, also while you lie on the floor and wait for help.
                window.addEventListener('keydown', (e) => {
                    if (e.code !== 'KeyT' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
                    if (['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)) return;
                    if (this.chat.open()) e.preventDefault();
                }, true);

                // Keyboard Controls (ignore while typing in chat/name inputs)
                window.addEventListener('keydown', (e) => {
                    if (document.activeElement && (document.activeElement.tagName === 'INPUT' || document.activeElement.tagName === 'TEXTAREA')) return;
                    if (this.dawn) { this.dawnKey(e); return; }
                    if (this.down && e.code === 'KeyX' && !e.repeat) { this.giveUp(); return; }
                    if (!this.isAlive) return;
                    // Leave browser shortcuts alone, so Ctrl+S or Cmd+D never doubles as movement.
                    if (e.ctrlKey || e.metaKey) return;
                    const code = e.code;
                    if (this.isMenuOpen()) { // the game behind a menu must not hear the keyboard
                        if (code === 'KeyO' && !e.repeat) this.closeOptions();
                        return;
                    }
                    if (this.arrival && !this.arrival.over) { if (!e.repeat) this.skipArrival(); return; }
                    // Rolled up by the Runner: A and D rock the roll, and nobody walks.
                    if (this.rolled && /^(Key[AD]|Arrow(Left|Right))$/.test(code)) { e.preventDefault(); if (!e.repeat) this.rockRoll(code === 'KeyA' || code === 'ArrowLeft' ? -1 : 1); return; }
                    // At the lever board the keys are its own: the feet stay where they are, and a held key does nothing more.
                    if (this.lockView && ((e.repeat && !/^(Arrow|Key[WASD]$)/.test(code)) || this.lockKey(code))) { e.preventDefault(); return; }
                    if (code === 'KeyW' || code === 'ArrowUp') this.moveState.forward = true;
                    if (code === 'KeyS' || code === 'ArrowDown') this.moveState.backward = true;
                    if (code === 'KeyA' || code === 'ArrowLeft') this.moveState.left = true;
                    if (code === 'KeyD' || code === 'ArrowRight') this.moveState.right = true;
                    if (code === 'ShiftLeft' || code === 'ShiftRight') this.isSprinting = true;
                    // Crouch is C only: Ctrl+W closes the browser tab and a page cannot prevent that.
                    // One press is one action; a held key must not hit a fake door or toggle a wardrobe repeatedly.
                    if (!e.repeat) {
                        if (code === 'KeyE') this.triggerInteraction();
                        if (code === 'KeyC') this.toggleCrouch();
                        if (code === 'KeyF') this.toggleEquippedLight();
                        if (code === 'KeyQ') this.useEquippedItem();
                        if (code === 'KeyO') this.openOptions();
                        if (code === 'KeyG') this.toggleGestures();
                    }
                    if (!e.repeat && code.startsWith('Digit')) { // the key that made a gesture must not go on to change what you hold
                        const num = parseInt(code.replace('Digit', ''), 10);
                        if (this.gesturesOpen) { this.makeGesture(GESTURES[num - 1]?.clip); return; }
                        if (num >= 1 && num <= 6) this.selectSlot(num - 1);
                    }
                });

                window.addEventListener('keyup', (e) => {
                    const code = e.code;
                    if (code === 'KeyW' || code === 'ArrowUp') this.moveState.forward = false;
                    if (code === 'KeyS' || code === 'ArrowDown') this.moveState.backward = false;
                    if (code === 'KeyA' || code === 'ArrowLeft') this.moveState.left = false;
                    if (code === 'KeyD' || code === 'ArrowRight') this.moveState.right = false;
                    if (code === 'ShiftLeft' || code === 'ShiftRight') this.isSprinting = false;
                });
                // Keys released while another window has focus never send keyup.
                window.addEventListener('blur', () => {
                    Object.assign(this.moveState, { forward: false, backward: false, left: false, right: false });
                    this.isSprinting = false;
                });

                // Touch Buttons
                document.getElementById('interact-prompt').addEventListener('click', (e) => { e.stopPropagation(); this.sound.init(); if (!this.payLodger()) this.triggerInteraction(); });
                // Without keys: a tap on the Night Auditor's strip settles up, and taps to the left and right rock the Runner's roll.
                document.getElementById('audit-bill')?.addEventListener('click', (e) => { e.stopPropagation(); this.sound.init(); this.settleAuditor(); });
                document.getElementById('roll-overlay')?.addEventListener('pointerdown', (e) => { e.preventDefault(); this.sound.init(); this.rockRoll(e.clientX < window.innerWidth / 2 ? -1 : 1); });

                document.getElementById('btn-fullscreen').addEventListener('click', () => {
                    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
                    else document.exitFullscreen?.().catch(() => {});
                });

                // Starter Loadout
                document.querySelectorAll('.starter-btn').forEach(btn => {
                    btn.addEventListener('click', () => {
                        document.querySelectorAll('.starter-btn').forEach(b => {
                            b.className = 'starter-btn p-2.5 rounded-xl bg-black/50 border border-amber-800/50 text-left transition';
                        });
                        btn.className = 'starter-btn p-2.5 rounded-xl bg-amber-600/30 border-2 border-amber-400 text-left transition';
                        this.starterChoice = btn.getAttribute('data-item');
                    });
                });

                // Revive / Restart

                document.getElementById('btn-revive').addEventListener('click', () => {
                    document.getElementById('death-modal').classList.add('hidden');
                    this.revivePlayer();
                });
                document.getElementById('btn-restart').addEventListener('click', () => this.pressRestart());
                document.getElementById('btn-end-rules').addEventListener('click', () => this.openRulesForNextRun());
                document.getElementById('btn-end-down').addEventListener('click', () => this.goDown());
                document.getElementById('options-abandon')?.addEventListener('click', () => this.askToAbandon());
                document.getElementById('options-leave-party')?.addEventListener('click', () => {
                    this.closeOptions();
                    this.accountMenu.ws?.leaveParty();
                });
                document.getElementById('options-account')?.addEventListener('click', () => {
                    this.closeOptions();
                    this.accountMenu.openAccount();
                });
                document.getElementById('btn-death-shop')?.addEventListener('click', () => this.openShop());

                // Multiplayer Co-Op Modal Listeners
                const coopModal = document.getElementById('coop-modal');
                const openCoop = () => {
                    this.sound.init();
                    if (document.pointerLockElement) document.exitPointerLock();
                    coopModal.classList.remove('hidden');
                };
                document.getElementById('btn-open-coop-start').addEventListener('click', () => {
                    if (document.pointerLockElement) document.exitPointerLock();
                    this.accountMenu.open();
                });
                document.getElementById('btn-coop-toggle').addEventListener('click', openCoop);
                document.getElementById('close-coop-modal').addEventListener('click', () => coopModal.classList.add('hidden'));

                document.getElementById('btn-host-coop').addEventListener('click', () => {
                    const name = document.getElementById('coop-player-name').value;
                    this.multiplayer.hostSession(name);
                });
                document.getElementById('btn-join-coop').addEventListener('click', () => {
                    const code = document.getElementById('coop-join-code').value;
                    const name = document.getElementById('coop-player-name').value;
                    this.multiplayer.joinSession(code, name);
                });
                document.getElementById('btn-copy-room-code').addEventListener('click', () => {
                    if (this.multiplayer.roomCode) {
                        navigator.clipboard?.writeText(this.multiplayer.roomCode).catch(() => {});
                        this.multiplayer.setStatus(`📋 Copied Room Code: ${this.multiplayer.roomCode}`);
                    }
                });
                document.getElementById('btn-disconnect-coop').addEventListener('click', () => this.multiplayer.disconnect());
                document.getElementById('btn-spawn-bot').addEventListener('click', () => {
                    if (!this.isAlive) {
                        document.getElementById('title-modal').classList.add('hidden');
                        document.getElementById('hud-layer').classList.remove('hidden');
                        this.startNewRun();
                    }
                    this.multiplayer.toggleAIBot();
                });

                document.querySelectorAll('.quick-chat-btn').forEach(btn => {
                    btn.addEventListener('click', () => {
                        this.multiplayer.sendChat(btn.getAttribute('data-msg'));
                        coopModal.classList.add('hidden');
                    });
                });
                const sendCustomChat = () => {
                    const inp = document.getElementById('coop-chat-input');
                    if (inp.value.trim()) {
                        this.multiplayer.sendChat(inp.value);
                        inp.value = '';
                    }
                };
                document.getElementById('btn-send-chat').addEventListener('click', sendCustomChat);
                document.getElementById('coop-chat-input').addEventListener('keydown', (e) => {
                    if (e.key === 'Enter') sendCustomChat();
                });

                // Owner Admin terminal
                document.getElementById('btn-admin-toggle').addEventListener('click', () => this.admin.toggle());

                // VS Code / Codespaces Modal
                const vsModal = document.getElementById('vscode-modal');
                document.getElementById('btn-vscode-guide').addEventListener('click', () => {
                    if (document.pointerLockElement) document.exitPointerLock();
                    vsModal.classList.remove('hidden');
                });
                document.getElementById('close-vscode-modal').addEventListener('click', () => vsModal.classList.add('hidden'));
                document.getElementById('btn-close-vscode-bottom').addEventListener('click', () => vsModal.classList.add('hidden'));

                // Export / Download Buttons
                document.getElementById('btn-download-start')?.addEventListener('click', () => this.downloadGameFile('export-status-start'));
                document.getElementById('btn-download-modal').addEventListener('click', () => this.downloadGameFile('export-status-modal'));
                document.getElementById('btn-download-hud')?.addEventListener('click', () => this.downloadGameFile(null));

                document.getElementById('btn-copy-start')?.addEventListener('click', () => this.copyGameSource('export-status-start'));
                document.getElementById('btn-copy-modal').addEventListener('click', () => this.copyGameSource('export-status-modal'));
            }

            /*******************************************************************
             * 6. RUN INITIALIZATION & INVENTORY
             *******************************************************************/
            showGameScreen() {
                for (const id of ['title-modal', 'death-modal', 'coop-modal', 'options-modal', 'shop-modal']) document.getElementById(id)?.classList.add('hidden');
                document.getElementById('title-modal').setAttribute('aria-hidden', 'true');
                document.getElementById('hud-layer').classList.remove('hidden');
            }

            /** The one way a leader begins a run for everybody. Returns whether it is under way. */
            startParty({ seed, floor = readFloor(this.accountMenu.party?.floor) } = {}) {
                const { ws, party } = this.accountMenu;
                if (!party || ws?.socket?.readyState !== WebSocket.OPEN) return false;
                if (this.modelsLoaded && this.floorIsReady(floor)) { this.callOffStart(); return ws.startParty(seed); }
                if (this.startTicket) return true; // it is on its way
                // A leader whose own building came later than the guests' would stand in Reception alone.
                const ticket = this.startTicket = { asked: floor, seen: readFloor(party.floor) === floor };
                this.accountMenu.setPreparing(party.code);
                this.loadFloor(floor).then(() => {
                    if (this.startTicket !== ticket) return; // called off
                    this.callOffStart();
                    const now = this.accountMenu.party;
                    if (now?.code === party.code && now.leader === this.accountMenu.me) this.startParty({ seed, floor });
                });
                return true;
            }

            /** Forgets a start that was still waiting for the models. */
            callOffStart() {
                if (!this.startTicket) return;
                this.startTicket = null;
                this.accountMenu.setPreparing(null);
                this.refreshRestartButton();
            }

            /** Begins a lobby party's run from Reception. The seed gives every player the same hotel. */
            enterSharedRun(seed) {
                this.sound.init();
                if (!this.modelsLoaded) {
                    this.modelsReady.then(() => { if (this.multiplayer.party?.seed === seed) this.enterSharedRun(seed); });
                    return;
                }
                if (this.waitsForFloor(seed, () => { if (this.multiplayer.party?.seed === seed) this.enterSharedRun(seed); })) return;
                this.showGameScreen();
                this.startNewRun(seed);
                this.showBanner('👥 Your party is in. Stay close to each other!', 5000);
            }

            /** A chat line that starts with "/" is an Admin command. It is never sent to the other players. */
            runChatCommand(line) {
                const result = this.admin.exec(line);
                if (!result) return;
                // Long answers such as /help need the terminal; everything else fits in the chat.
                if (result.length > 150 && this.admin.hasAccess()) this.admin.open();
                else this.multiplayer.addChatMessage('Hotel', result, '#e8c872');
            }

            /** Ends what others have switched on in this game ('god', 'noclip' or 'speed' → who it was) as soon as they are not `present` any more, and the speed when the party has none (`speed` null). */
            endEffectsOf(present, speed) {
                for (const [what, from] of [...this.effectsFrom]) {
                    if (present.includes(from) && !(what === 'speed' && speed === null)) continue;
                    this.effectsFrom.delete(what);
                    if (what === 'god') this.godmode = false;
                    else if (what === 'noclip') this.noclip = false;
                    else this.timeScale = 1;
                }
            }

            /** At the start of a shared run, or when joining one: everybody's clock runs alike. `speed` is { value, from }, kept by the server. */
            takePartySpeed(speed) {
                const value = Number(speed?.value ?? 1);
                this.timeScale = Number.isFinite(value) && value >= 0 && value <= 4 ? value : 1;
                this.effectsFrom.delete('speed');
                if (this.timeScale === 1) return;
                this.assisted = true;
                if (speed.from !== this.accountMenu.me) this.effectsFrom.set('speed', speed.from);
            }

            /** Undoes god mode, noclip and game speed, for when the account that could switch them is gone. */
            dropAdminEffects() {
                if (!this.admin.can('god')) { this.godmode = false; this.noclip = false; }
                if (!this.admin.can('speed')) this.timeScale = 1;
            }

            /** Moves the player within the current room, out of any wardrobe. */
            placePlayer(x, z) {
                this.forgetCloset();
                const { width, length, origin } = this.currentRoomData;
                const halfWidth = width / 2 - 0.9;
                this.playerPos.x = THREE.MathUtils.clamp(x, -halfWidth, halfWidth);
                this.playerPos.z = THREE.MathUtils.clamp(z, origin.z - length + 0.9, origin.z - 0.55);
            }

            /** Drops into a run already in progress, keeping whatever this player is carrying. */
            joinRunAt(seed, room, originZ) {
                if (this.waitsForFloor(seed, () => { if (!this.multiplayer.party || this.multiplayer.party.seed === seed) this.joinRunAt(seed, room, originZ); })) return;
                const kept = this.isAlive ? {
                    inventory: this.inventory.filter((item) => !isSpentKey(item, room)),
                    gold: this.gold, goldBanked: this.goldBanked, bankedSpent: this.bankedSpent, revivesLeft: this.revivesLeft, hp: this.hp, unhurtDoors: this.unhurtDoors,
                } : null;
                this.keptRegister = seed === this.sessionSeed ? { assisted: this.assisted, fell: this.fell, timesFallen: this.timesFallen } : null;
                const lastEntityRoom = this.lastEntityRoom;
                const visits = seed === this.sessionSeed ? this.visits : null;
                this.suppressSpawns = true;
                try { this.startNewRun(seed, room, originZ); } finally { this.suppressSpawns = false; this.keptRegister = null; }
                if (kept) Object.assign(this, kept);
                this.lastEntityRoom = lastEntityRoom; // the leader keeps the usual gap between monsters
                this.visits = visits; // and the Hotel's clocks run on
                this.selectedSlot = 0;
                this.showGameScreen();
                this.updateHUD();
                this.updateInventoryUI();
            }

            /** After a death in a shared run: come back where the party is instead of starting another hotel. */
            rejoinParty() {
                const puzzles = this.puzzleState(); // building the room again forgets it
                this.joinRunAt(this.sessionSeed, Math.min(this.lastRoom, this.currentRoomNum), this.currentRoomData.origin.z);
                this.restorePuzzles(puzzles);
                this.showBanner('👥 You are back with your party.');
            }

            startNewRun(overrideSeed = null, startRoom = 0, startOriginZ = 0, resume = false) {
                const nextSeed = overrideSeed || seedForFloor(Math.floor(Math.random() * 999999) + 1, loadHouseRules().floor);
                if (this.waitsForFloor(nextSeed, () => this.startNewRun(nextSeed, startRoom, startOriginZ, resume))) return;
                const saved = resume && this.savedRun?.mode === 'legacy' ? this.savedRun : null;
                this.waitingStart = null;
                this.leaveDawn();
                this.settlement = null;
                // Coming back to the same hotel with the party: what this player has taken there stays taken.
                const sameHotel = overrideSeed !== null && overrideSeed === this.sessionSeed && this.runIsShared === true && this.multiplayer.mode !== 'solo';
                if (!sameHotel || !this.taken) this.taken = new Map();
                this.runId = typeof saved?.runId === 'string' ? saved.runId : sameHotel && this.runId ? this.runId : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
                this.sessionSeed = nextSeed;
                this.openNight(saved, sameHotel, startRoom);
                this.lastEntityRoom = saved && Number.isFinite(saved.lastEntityRoom) ? saved.lastEntityRoom : -10;
                this.visits = saved?.visits ? createClocks(saved.visits) : null; // the Hotel's clocks (visitMethods.js)
                this.visitRest = 0;
                this.rusherRest = 0;
                this.runIsShared = this.multiplayer.mode !== 'solo';
                if (!this.multiplayer.party) { const { difficulty, rules } = saved ?? loadHouseRules(); this.difficulty = withRules(difficultyTier(difficulty), rules); }
                this.hp = 100;
                this.gold = 0;
                this.currentRoomNum = startRoom;
                this.isAlive = true;
                this.isPaused = false;
                this.forgetCloset();
                this.dropCarried();
                this.openRace(sameHotel);
                this.resetPuzzles();
                this.clearDown();
                this.openRegister(saved ?? this.keptRegister);
                this.timesFallen = this.keptRegister?.timesFallen ?? 0;
                this.revivedTimes = 0;
                this.mercy = 0;
                this.slowTimer = 0;
                this.speedBoostTimer = 0;
                Object.assign(this, { coffee: 0, shaky: 0, signUp: 0, signRest: 0 });
                this.isCrouching = false;
                this.screenShake = 0;
                this.inventory = [];
                this.stamina = 100;
                this.staminaRegenDelay = 0;
                this.exhausted = false;
                this.hurtPulse = 0;
                this.camHeight = 1.72;
                this.lowFuelWarned.clear();
                // A fresh run gets one free revive; resuming an autosave keeps whatever was left.
                this.revivesLeft = saved ? Math.max(0, Math.min(3, Number(saved.revivesLeft ?? 1))) : 1;
                this.goldBanked = saved ? Math.max(0, Math.floor(Number(saved.goldBanked) || 0)) : 0;
                this.bankedSpent = saved ? Math.max(0, Math.floor(Number(saved.bankedSpent) || 0)) : 0;
                document.getElementById('death-modal')?.classList.add('hidden');
                this.clearAllEntities();

                if (this.starterChoice === 'lighter') {
                    this.addItem({ id: 'lighter', name: 'Lighter', icon: '🔥', charges: 100, maxCharges: 100 });
                } else if (this.starterChoice === 'flashlight') {
                    this.addItem({ id: 'flashlight', name: 'Torch', icon: '🔦', charges: 100, maxCharges: 100 });
                } else if (this.starterChoice === 'vitamins') {
                    this.addItem({ id: 'vitamins', name: 'Night coffee', icon: '☕', charges: 3, maxCharges: 3 });
                } else if (this.starterChoice === 'lockpick') {
                    this.addItem({ id: 'lockpick', name: 'Hairpin', icon: '📌', charges: 2, maxCharges: 2 });
                }
                if (!saved) this.applyShopLoadout();

                this.selectedSlot = 0;
                this.itemLightOn = true;
                this.updateHUD();
                this.updateInventoryUI();

                this.closeHotel();
                this.firstOpenRoom = startRoom;
                const { originZ, entranceX } = this.hotel[startRoom];
                this.playerPos.set(entranceX, 1.7, originZ - 2.5);
                // Before the room is entered, so that a monster's warning replaces it and not the other way round.
                if (saved) this.showBanner(`Autosave restored at Door ${this.doorNo(startRoom)}.`);
                this.enterRoom(startRoom);
                this.yaw = 0;
                this.pitch = 0;

                if (saved) {
                    this.hp = Math.max(1, Math.min(100, Number(saved.hp) || 100));
                    this.gold = Math.max(0, Math.floor(Number(saved.gold) || 0));
                    this.inventory = Array.isArray(saved.inventory) ? saved.inventory.slice(0, 6).map((item) => ({
                        id: String(item?.id ?? '').slice(0, 32),
                        name: item?.id === 'key' ? String(item?.name ?? 'Room key').slice(0, 32) : itemName(item?.id), // names from an older save must not come back
                        icon: String(item?.icon ?? '•').slice(0, 4),
                        charges: Math.max(0, Number(item?.charges) || 0),
                        maxCharges: Math.max(1, Number(item?.maxCharges) || 1),
                        ...(item?.id === 'key' ? { door: doorOfKey(item) } : {}),
                    })).filter((item) => item.id && !isSpentKey(item, startRoom) && (item.charges > 0 || ['lighter', 'flashlight'].includes(item.id))) : this.inventory;
                    this.selectedSlot = Math.max(0, Math.min(Math.max(0, this.inventory.length - 1), Number(saved.selectedSlot) || 0));
                    this.itemLightOn = saved.itemLightOn !== false;
                    if (saved.playerPos) this.playerPos.set(Number(saved.playerPos.x) || 0, 1.7, Number.isFinite(Number(saved.playerPos.z)) ? originZ + Number(saved.playerPos.z) - (Number(saved.originZ) || 0) : originZ - 2.5); // a run from an older building has none: you stand at the entrance
                    // The hotel may have been rebuilt since: nobody wakes up inside a billiard table.
                    { const { x, z } = this.playerPos; const { width, length, colliders } = this.currentRoomData; if (Math.abs(x) > width / 2 - 0.5 || z < originZ - length + 0.5 || z > originZ - 0.5 || colliders.some((c) => x > c.minX - 0.3 && x < c.maxX + 0.3 && z > c.minZ - 0.3 && z < c.maxZ + 0.3)) this.playerPos.set(entranceX, 1.7, originZ - 1.2); }
                    this.yaw = Number.isFinite(Number(saved.yaw)) ? Number(saved.yaw) : 0;
                    this.pitch = Number.isFinite(Number(saved.pitch)) ? Math.max(-1.35, Math.min(1.35, Number(saved.pitch))) : 0;
                    this.restoreErrands(saved.errands, { saved: true });
                    this.restoreEnds(saved);
                    this.restoreFuses(saved.fuses);
                    const searched = readIndexes(saved.drawers, 8);
                    this.currentRoomData.interactables.forEach((item) => {
                        if (item.type !== 'drawer' || !searched.includes(item.drawerIndex)) return;
                        if (item.find?.kind === 'roomkey' && !this.inventory.some((held) => keyFits(held, item.find.door))) return; // older saves could name the wrong drawer
                        item.markLooted();
                    });
                    const gone = Array.isArray(saved.gone) ? saved.gone : [];
                    this.currentRoomData.interactables.forEach((item) => { if (item.once && gone.includes(item.once)) item.markGone(); });
                    this.unhurtDoors = Math.max(0, Math.floor(Number(saved.unhurtDoors) || 0));
                    this.keepClearOfMonsters();
                    this.restoreKeyRing(saved.ring);
                    this.restoreRound(saved.round);
                }
                this.updateHUD();
                this.updateInventoryUI();
                this.saveRunSnapshot();

                if (this.arrival) this.sound.stopArrival(); // whoever joins late is fetched out of the revolving door
                this.arrival = null;
                if (startRoom === 0 && !saved) this.startArrival(() => this.showBanner(floorRecord(this.sessionSeed).words.welcome));
            }

            hasSavedRun() {
                const room = Number(this.savedRun?.currentRoomNum);
                const seed = Number(this.savedRun?.sessionSeed);
                return this.savedRun?.mode === 'legacy' && this.savedRun.building === BUILDING
                    && Number.isInteger(room) && room >= 0 && floorIsKnown(seed) && room <= lastRoomOf(seed)
                    && Number.isSafeInteger(seed) && seed > 0;
            }

            resumeSavedRun() {
                this.savedRun = loadSavedRun(); // it may have ended in another tab meanwhile
                if (!this.hasSavedRun()) return false;
                const saved = this.savedRun;
                const originZ = Number(saved.originZ);
                this.startNewRun(saved.sessionSeed, Number(saved.currentRoomNum), Number.isFinite(originZ) ? originZ : 0, true);
                return true;
            }

            /** Whether the big button goes on with the saved run. On a floor without saves it always starts afresh, and the saved run stays where it is. */
            wouldResume() { return this.hasSavedRun() && FLOORS[loadHouseRules().floor].saves; }

            updateStartButton() {
                const news = document.getElementById('game-start-status');
                if (news && this.oldNews) { news.hidden = false; news.dataset.kind = 'info'; news.textContent = this.oldNews.words; this.oldNews = null; } // told once
                const button = document.getElementById('btn-start-game');
                const label = button?.querySelector('span');
                const fresh = document.getElementById('btn-new-run');
                if (fresh) { fresh.hidden = !this.wouldResume(); fresh.textContent = 'New run'; }
                const now = document.getElementById('old-menu-rules-now');
                if (now) { const { difficulty, rules, floor } = loadHouseRules(); now.textContent = rulesInWords(difficulty, rules, floor); }
                if (label) label.textContent = this.wouldResume() ? `Resume at Door ${doorName(this.savedRun.currentRoomNum, this.savedRun.sessionSeed)}` : FLOORS[loadHouseRules().floor].words.start;
            }

            saveRunSnapshot() {
                if (!this.ownsAutosave()) return false; // shared runs never replace the solo autosave
                if (!this.isAlive || !this.currentRoomData || this.currentRoomNum < 0 || this.currentRoomNum > this.lastRoom) return false;
                const saved = saveRunData({
                    mode: 'legacy',
                    building: BUILDING,
                    runId: this.runId,
                    sessionSeed: this.sessionSeed,
                    currentRoomNum: this.currentRoomNum,
                    originZ: this.currentRoomData?.origin?.z ?? 0,
                    hp: this.hp,
                    gold: this.gold,
                    inventory: this.inventory,
                    revivesLeft: this.revivesLeft,
                    goldBanked: this.goldBanked || 0,
                    bankedSpent: this.bankedSpent || 0,
                    lastEntityRoom: this.lastEntityRoom,
                    visits: this.visits ?? undefined,
                    lost: lostState(this.lostBag),
                    lampsLit: this.lampsLit,
                    difficulty: this.difficulty.label,
                    rules: this.difficulty.rules ?? [],
                    errands: this.errandState(),
                    ...this.endState(),
                    fuses: this.fuseState(), // the last room: fuses, levers and the lift
                    drawers: this.currentRoomData.interactables.filter((item) => item.type === 'drawer' && item.looted).map((item) => item.drawerIndex),
                    gone: this.currentRoomData.interactables.filter((item) => item.once && item.gone).map((item) => item.once),
                    selectedSlot: this.selectedSlot,
                    itemLightOn: this.itemLightOn,
                    playerPos: { x: this.playerPos.x, z: this.playerPos.z },
                    yaw: this.yaw,
                    pitch: this.pitch,
                    assisted: this.assisted === true,
                    fell: this.fell === true,
                    unhurtDoors: this.unhurtDoors ?? 0,
                    ring: this.ringNews(),
                    round: this.roundNews(),
                });
                const indicator = document.getElementById('autosave-indicator');
                if (indicator) {
                    indicator.textContent = saved ? 'Autosaved' : 'Autosave unavailable';
                    indicator.title = saved ? 'Your current run is saved on this device.' : 'Browser storage is unavailable or full. Your run may not be recoverable.';
                    if (saved) {
                        this.savedRun = loadSavedRun();
                        indicator.dataset.savedAt = String(Date.now());
                        clearTimeout(this.autosaveLabelTimer);
                        this.autosaveLabelTimer = setTimeout(() => {
                            if (indicator) indicator.textContent = 'Autosave ready';
                        }, 1800);
                    }
                }
                return saved;
            }

            ownsAutosave() {
                if (!floorRecord(this.sessionSeed).saves) return false; // a race never touches the run you have saved
                return ownsAutosave({
                    mode: this.multiplayer.mode, sharedRun: this.runIsShared,
                    seed: this.sessionSeed, savedSeed: this.hasSavedRun() ? this.savedRun.sessionSeed : null,
                });
            }

            autoSaveRun(force = false) {
                if (!this.isAlive) return;
                if (!force && this.autosaveElapsed < 2.5) return;
                this.autosaveElapsed = 0;
                this.saveRunSnapshot();
            }

            /** Shows the end-of-run panel with run stats and whether the one-time revive is still available. */
            /** Writes the run into the statistics and brings its gold to the bank: only what an earlier death in it has not brought there already. */
            settleRun(escaped, abandoned = false) {
                const spent = this.bankedSpent || 0; // banked at an earlier death and then paid to Mister Lost: found all the same
                const { stats, isNewBest } = recordRunResult({ door: Math.min(this.lastRoom, this.currentRoomNum), floor: this.floorNow, seconds: this.race?.spent, gold: this.gold, escaped, abandoned, again: isSettled(this.runId) });
                const factor = goldFactor(this.difficulty.label, this.difficulty.rules);
                const { amount: toBank, wallet } = bankRun({ id: this.runId, gold: this.gold + spent, banked: (this.goldBanked || 0) + spent, known: this.paidRun === this.runId, bonus: escaped ? floorRecord(this.sessionSeed).bonus : 0, factor });
                this.goldBanked = this.gold;
                this.paidRun = this.runId;
                return { stats, isNewBest, factor, toBank, wallet };
            }

            showRunEndModal({ title, cause, tip, escaped = false, killer = '' }) {
                const portrait = document.getElementById('death-portrait');
                const picture = escaped ? null : killerPortrait(killer);
                portrait.hidden = !picture;
                if (picture) portrait.src = picture;
                const { stats, isNewBest, factor, toBank, wallet } = this.settlement ?? this.settleRun(escaped);
                this.settlement = null;
                this.renderShop();
                document.getElementById('death-modal').dataset.outcome = escaped ? 'escaped' : 'died';
                document.getElementById('run-end-stamp').textContent = escaped ? 'Checked out' : 'Never left';
                document.getElementById('death-header').textContent = title;
                document.getElementById('death-cause').textContent = cause;
                document.getElementById('end-advice').textContent = tip;
                let statsEl = document.getElementById('run-stats');
                if (!statsEl) {
                    statsEl = document.createElement('div');
                    statsEl.id = 'run-stats';
                    document.getElementById('end-advice').insertAdjacentElement('afterend', statsEl);
                }
                const best = this.doorNo({ 2: stats.bestBelow, 3: stats.bestStairs }[this.floorNow] ?? stats.bestDoor);
                statsEl.textContent = `${isNewBest && !escaped ? 'New best door! ' : ''}Best: Door ${best} ${this.race && stats.fastStairs ? ` · Fastest way out ${clockText(stats.fastStairs)}` : ''} · Deaths ${stats.deaths} · Escapes ${stats.escapes}${toBank ? ` · +${toBank} gold banked${factor === 1 ? '' : ` at ${Math.round(factor * 100)}%`} (${wallet.bank} in the bank)` : ''}`;
                const reviveButton = document.getElementById('btn-revive');
                const canRevive = !escaped && this.revivesLeft > 0;
                reviveButton.classList.toggle('hidden', !canRevive);
                document.getElementById('death-modal').classList.remove('hidden');
                this.refreshRestartButton();
            }

            restartChoice() {
                const lobby = this.accountMenu.party;
                return restartChoice({
                    inParty: Boolean(this.multiplayer.party), leads: this.multiplayer.mode === 'host',
                    company: (lobby?.members.length ?? 1) + (lobby?.bots?.length ?? 0) >= 2,
                    escaped: this.currentRoomNum > this.lastRoom, soloSave: this.runIsShared && this.hasSavedRun(),
                });
            }

            /** The party can change or end while the end screen is up, and its button has to follow. */
            refreshRestartButton() {
                if (document.getElementById('death-modal').classList.contains('hidden')) return;
                const choice = this.restartChoice();
                const restart = document.getElementById('btn-restart');
                const next = { again: () => readFloor(this.accountMenu.party?.floor), new: () => loadHouseRules().floor, resume: () => floorOfRun(this.savedRun?.sessionSeed ?? 1) }[choice]?.() ?? 1;
                const loading = Boolean((this.floors?.has(next) && !this.floors.get(next).loaded) || (choice === 'again' && this.startTicket)); // the way upstairs stays open
                restart.disabled = choice === 'wait' || loading;
                document.getElementById('btn-end-rules').hidden = !['again', 'new'].includes(choice); // only for whoever starts the next run
                document.getElementById('btn-end-down').hidden = !(this.currentRoomNum > this.lastRoom && this.floorNow === 1 && ['again', 'new'].includes(choice) && !loading); // the other button of the lift
                restart.textContent = loading ? FLOORS[next].words.loading : {
                    wait: 'Waiting for the leader', again: 'Another night', rejoin: 'Rejoin your party',
                    resume: `Resume your run at Door ${doorName(this.savedRun?.currentRoomNum ?? 0, this.savedRun?.sessionSeed)}`,
                    new: 'Another night',
                }[choice];
            }

            /** From the page after an escape: the next run starts one floor further down. */
            goDown() {
                const choice = this.restartChoice();
                if (choice === 'again') { this.accountMenu.ws?.setFloor(2); this.goingDown = true; }
                else { saveHouseRules({ ...loadHouseRules(), floor: 2 }); this.updateStartButton(); }
                document.getElementById('btn-end-down').hidden = true;
                this.pressRestart();
                this.goingDown = false;
            }

            pressRestart() {
                const choice = this.restartChoice();
                if (choice === 'wait') return;
                if (choice === 'again') { // the panel stays up until the run starts
                    const button = document.getElementById('btn-restart');
                    button.disabled = true;
                    setTimeout(() => this.refreshRestartButton(), 3500);
                    this.startParty(this.goingDown ? { floor: 2 } : {});
                    return;
                }
                if (choice === 'rejoin') { this.rejoinParty(); return; }
                if (this.multiplayer.party) { // everyone else has gone
                    this.accountMenu.ws?.leaveParty();
                    this.multiplayer.endParty();
                }
                this.showGameScreen();
                if (choice !== 'resume' || !this.resumeSavedRun()) this.startNewRun();
            }

            /** Returns whether anything was added: false when the stack or the bag is full. */
            addItem(newItem) {
                if (isStacked(newItem.id)) newItem = { ...newItem, maxCharges: MOST_OF_A_KIND };
                const existing = this.inventory.find(i => i.id === newItem.id);
                let added = true;
                if (existing?.id === 'key' && existing.door !== newItem.door) {
                    Object.assign(existing, newItem); // one key at a time; the other is back on its dresser when that room is built again
                } else if (existing) {
                    const before = existing.charges;
                    existing.maxCharges = Math.max(existing.maxCharges, newItem.maxCharges);
                    existing.charges = Math.min(existing.maxCharges, existing.charges + newItem.charges);
                    added = existing.charges > before;
                } else if (this.inventory.length < 6) {
                    this.inventory.push(newItem);
                } else added = false;
                this.updateInventoryUI();
                return added;
            }

            /** A key leaves the bag once its door has been opened, by whoever it was. */
            dropSpentKeys(room) {
                for (let i = this.inventory.length - 1; i >= 0; i--) if (isSpentKey(this.inventory[i], room)) this.removeSlot(i);
                this.updateInventoryUI();
            }

            /** Takes a slot out of the bag without changing which item is held. */
            removeSlot(index) {
                this.inventory.splice(index, 1);
                if (index < this.selectedSlot) this.selectedSlot -= 1;
                if (this.selectedSlot >= this.inventory.length) this.selectedSlot = Math.max(0, this.inventory.length - 1);
            }

            hasItem(id) {
                return this.inventory.some(i => i.id === id && i.charges > 0);
            }

            consumeItem(id, amount = 1) {
                const idx = this.inventory.findIndex(i => i.id === id);
                if (idx === -1) return false;
                this.inventory[idx].charges -= amount;
                if (this.inventory[idx].charges <= 0) this.removeSlot(idx);
                this.updateInventoryUI();
                return true;
            }

            selectSlot(index) {
                this.selectedSlot = index;
                this.updateInventoryUI();
            }

            useEquippedItem() {
                if (!this.isAlive) return; // lying down, only a teammate can help
                if (this.rolled) return; // your arms are inside the carpet
                if (this.payLodger()) return;
                if (this.settleAuditor?.()) return; // the Night Auditor's account is yours to settle
                const item = this.inventory[this.selectedSlot];
                if (!item) return;

                if (item.id === 'lighter' || item.id === 'flashlight') {
                    if (this.refusesWet(item)) return;
                    this.itemLightOn = !this.itemLightOn;
                    this.sound.playHeldLight?.(item.id, this.itemLightOn);
                } else if (item.id === 'vitamins') {
                    this.consumeItem('vitamins', 1);
                    this.coffee = COFFEE.awake;
                    this.shaky = 0;
                    this.sound.playPickupChime();
                    this.showBanner('☕ Bitter and hot. For a while nothing takes your breath away.');
                    this.updateHUD();
                } else if (item.id === 'crucifix') {
                    if (this.signRest > 0) return; // your arm needs a moment
                    this.signUp = SIGN.up;
                    this.signRest = SIGN.up + SIGN.rest;
                    this.sound.playRustle?.();
                    this.showBanner('🔕 You hold up the sign. Whoever reaches you now has to leave.', 2600);
                }
                this.updateInventoryUI();
            }

            toggleEquippedLight() {
                if (this.rolled) return;
                const item = this.inventory[this.selectedSlot];
                if (!item || !['lighter', 'flashlight'].includes(item.id)) {
                    this.showBanner('Take a lighter or a torch in your hand first.');
                    return;
                }
                if (this.refusesWet(item)) return;
                this.itemLightOn = !this.itemLightOn;
                this.sound.playHeldLight?.(item.id, this.itemLightOn);
                this.updateInventoryUI();
            }

            /** A lighter the Drizzle has wetted will not strike until it has dried. Returns whether it was one. */
            refusesWet(item) {
                if (item.id !== 'lighter' || !(this.lighterWet > 0)) return false;
                this.sound.playDampLighter?.();
                this.showBanner(DRIZZLE_WORDS.damp, 2600);
                return true;
            }

            updateInventoryUI() {
                const bar = document.getElementById('inventory-bar');
                this.fuelMeters = [];
                bar.replaceChildren(...Array.from({ length: 6 }, (_, i) => {
                    const item = this.inventory[i];
                    const slot = document.createElement('button');
                    slot.type = 'button';
                    slot.className = `hud-slot${item ? '' : ' is-empty'}${item && i === this.selectedSlot ? ' is-held' : ''}`;
                    if (item) slot.innerHTML = iconFor(item.id); // a fixed drawing; the texts below are set as text
                    const text = (tag, words) => { const part = document.createElement(tag); part.textContent = words; slot.append(part); };
                    text('i', i + 1);
                    if (item) {
                        text('span', item.name);
                        if (slotNote(item)) text('b', slotNote(item));
                        else if (item.id === 'lighter' && this.lighterWet > 0) text('b', 'wet');
                        if (fuelLevel(item) !== null) {
                            const meter = document.createElement('div');
                            meter.className = 'hud-fuel';
                            meter.append(document.createElement('u'));
                            slot.append(meter);
                            this.fuelMeters.push({ item, meter, shown: -1 });
                        }
                    }
                    slot.addEventListener('click', () => { // the first click takes it into the hand, the next one uses it
                        if (i === this.selectedSlot) this.useEquippedItem(); else this.selectSlot(i);
                    });
                    return slot;
                }));
                this.updateFuelMeters();
            }

            /** Lamps burn all the time, so their meters follow, but the page is only touched when a step is visible. */
            updateFuelMeters() {
                this.fuelMeters?.forEach((entry) => {
                    const percent = Math.round(fuelLevel(entry.item) * 50) * 2;
                    if (percent === entry.shown) return;
                    entry.shown = percent;
                    entry.meter.firstChild.style.width = `${percent}%`;
                    entry.meter.classList.toggle('is-low', percent <= 20);
                });
            }

            updateHUD() {
                document.getElementById('hp-text').textContent = Math.ceil(this.hp);
                document.querySelector('.player-vitals')?.classList.toggle('is-low', this.hp > 0 && this.hp <= 30);
                document.getElementById('hp-bar').style.width = `${Math.max(0, this.hp)}%`;
                document.getElementById('gold-count').textContent = this.gold;
                document.getElementById('room-number-hud').textContent = this.doorNo(this.currentRoomNum);
                const hour = document.getElementById('hud-hour');
                if (hour) { hour.textContent = hudHour(this.currentRoomNum, floorRecord(this.sessionSeed)); hour.hidden = !hour.textContent; }
                const adminRoom = document.getElementById('admin-room-value');
                const adminHp = document.getElementById('admin-hp-value');
                const adminEntity = document.getElementById('admin-entity-value');
                if (adminRoom) adminRoom.textContent = `${this.doorNo(this.currentRoomNum)} / ${this.doorNo(this.lastRoom)}`;
                if (adminHp) adminHp.textContent = `${Math.ceil(this.hp)} / 100`;
                if (adminEntity) {
                    const activeEntity = this.liveryEntity ? 'LIVERY' : this.rushEntity ? ({ ambush: 'GIRANDOLE', clatter: 'CLATTER' }[this.rushEntity.kind] ?? 'ROSACE')
                        : this.seekEntity ? 'LATCHKEY' : this.figureEntity ? (this.figureEntity.kind === 'stoker' ? 'STOKER' : 'BUTLER')
                            : this.eyesEntity ? 'GAZELIER' : this.screechEntity ? 'LATCHLING' : 'CLEAR';
                    const quiet = this.gloamEntity ? 'GLOAM' : this.porterEntity ? 'PORTER' : this.linenEntity ? 'LINEN' : this.sitterEntity ? 'SITTER' : 'CLEAR';
                    adminEntity.textContent = activeEntity === 'CLEAR' ? quiet : activeEntity;
                }
                document.getElementById('crouch-badge').classList.toggle('hidden', !this.isCrouching);
                document.getElementById('speed-badge').classList.toggle('hidden', this.speedBoostTimer <= 0);


            }

            /** Kept for the Admin terminal and older callers: true = High preset, false = Low preset. */
            setGraphicsQuality(enabled) {
                this.applyGraphicsPreset(enabled ? 'high' : 'low');
            }

            applyGraphicsPreset(name) {
                const preset = GRAPHICS_PRESETS[name];
                if (!preset) return;
                const { label, lights, ...flags } = preset;
                Object.assign(this.settings, flags, { preset: name });
                this.applySettings();
            }

            /**
             * Turns the graphics down a step when the game has run clearly below 30 frames a second for a while.
             * Only while someone is really playing: a hidden tab or a long pause between frames says nothing.
             */
            watchFrameRate(frameDelta) {
                const frames = this.frameWindow;
                if (!this.settings.autoQuality || !this.isAlive || document.hidden || !this.warmup.done || frameDelta > 0.4) {
                    frames.time = frames.frames = 0;
                    return;
                }
                frames.time += frameDelta;
                frames.frames += 1;
                if (frames.time < 2) return;
                const rate = frames.frames / frames.time;
                frames.time = frames.frames = 0;
                this.slowSeconds = rate < 27 ? this.slowSeconds + 2 : 0; // a browser that saves energy, or a television, stops at 30 by itself
                if (this.slowSeconds < 6) return;
                this.slowSeconds = 0;
                const lighter = lighterSettings(this.settings);
                if (!lighter) return;
                Object.assign(this.settings, lighter);
                this.applySettings();
                this.showBanner('Graphics turned down to keep the game smooth. You can change this in Options [O].', 5000);
            }

            /** Draws as many pixels as this screen can show and the settings allow. */
            fitPixels() {
                const { pixelRatioCap, renderScale } = this.settings;
                const pixelRatio = Math.max(0.5, Math.min(window.devicePixelRatio || 1, pixelRatioCap) * renderScale);
                this.renderer.setPixelRatio(pixelRatio);
                this.composer?.setPixelRatio(pixelRatio);
            }

            /** Pushes this.settings into the renderer, post-processing, audio, camera and HUD, then saves. */
            applySettings(save = true) {
                const s = this.settings;
                // Post-processing also provides the sRGB conversion, so it stays on whenever bloom or grade is wanted.
                const wasHighQuality = this.highQuality;
                this.highQuality = Boolean(s.bloom || s.grain);
                setPlainSurfaces(s.plain);
                setDetail(s); // contact shadows, lamp light on the walls and wood grain
                const { lights } = GRAPHICS_PRESETS[s.plain ? 'lowest' : s.shadows ? 'high' : s.bloom || s.grain ? 'medium' : 'low']; // by what is on, so moving one slider changes nothing else
                const lightsChanged = this.lights.setBudget(lights);
                this.lights.softLamps = !s.plain; // the big rooms' lamps stay plain on 'lowest'
                if (lightsChanged || wasHighQuality !== this.highQuality || this.renderer.shadowMap.enabled !== s.shadows) this.warmup.restart();
                if (this.renderer.shadowMap.enabled !== s.shadows) {
                    this.renderer.shadowMap.enabled = s.shadows;
                    // Three.js r128 only notices a shadow change when a material is rebuilt.
                    [this.scene, ...[...this.hotelRooms.values()].map((room) => room.group)].forEach((top) => top.traverse((object) => {
                        [object.material].flat().forEach((material) => { if (material) material.needsUpdate = true; });
                    }));
                    this.props.refreshMaterials();
                }
                this.renderer.toneMappingExposure = s.brightness;
                this.fitPixels();
                if (this.postFX) {
                    this.postFX.setBloomStrength(s.bloom ? 0.3 : 0);
                    this.postFX.setGrainEnabled(s.grain);
                }
                if (this.dustPoints) this.dustPoints.visible = s.dust;
                this.hotelRooms.forEach((room) => this.applyGlowSetting(room));
                this.sound.setVolume(s.volume);
                this.sound.setMusicLevel(s.music);
                if (!this.isActuallySprinting) this.camera.fov = this.camFov = s.fov;
                this.camera.updateProjectionMatrix();
                this.statsElement.hidden = !s.showFps;
                this.syncSettingsPanel();
                if (save) saveSettings(s);
            }

            /** Shows or hides every fake glow in a room: chandeliers, sconces, lamps and light shafts. */
            applyGlowSetting(room) {
                room.group.traverse((object) => {
                    if (object.userData.isGlow) object.visible = this.settings.haloes;
                });
            }

            /** Remembers what this player has taken out of a room, for when the same hotel is built again. */
            noteTaken(roomNum, what) {
                if (!this.taken) return;
                if (!this.taken.has(roomNum)) this.taken.set(roomNum, new Set());
                this.taken.get(roomNum).add(what);
            }

            /** Solo runs freeze while Options or the account screen is open. Shared runs keep going for everyone else. */
            isMenuPaused() {
                return this.multiplayer.mode === 'solo' && this.isMenuOpen();
            }

            isMenuOpen() {
                return [this.optionsModal, this.shopModal, this.guestRegister?.root, this.houseRules?.root].some((modal) => modal && !modal.classList.contains('hidden')) || !this.accountMenu.root.hidden;
            }

            initSettingsPanel() {
                const modal = document.getElementById('options-modal');
                if (!modal) return;
                this.optionsModal = modal;
                const customize = (key, value) => {
                    this.settings[key] = value;
                    if (['bloom', 'grain', 'dust', 'shadows', 'haloes', 'plain', 'renderScale'].includes(key)) this.settings.preset = 'custom';
                    this.applySettings();
                };
                modal.querySelectorAll('[data-gfx-preset]').forEach((button) => {
                    button.addEventListener('click', () => {
                        if (button.dataset.gfxPreset === 'custom') return;
                        this.settings.autoQuality = false; // their choice stands, even if it runs slowly
                        this.applyGraphicsPreset(button.dataset.gfxPreset);
                    });
                });
                modal.querySelectorAll('[data-opt]').forEach((input) => {
                    const key = input.dataset.opt;
                    input.addEventListener(input.type === 'checkbox' ? 'change' : 'input', () => {
                        customize(key, input.type === 'checkbox' ? input.checked : Number(input.value));
                    });
                });
                document.getElementById('options-reset')?.addEventListener('click', () => {
                    const seenHints = this.settings.seenHints;
                    this.settings = { ...defaultSettings(this.device), seenHints };
                    this.applySettings();
                });
                const close = () => this.closeOptions();
                document.getElementById('close-options-modal')?.addEventListener('click', close);
                modal.addEventListener('mousedown', (event) => { if (event.target === modal) close(); });
                window.addEventListener('keydown', (event) => {
                    if (event.code === 'Escape' && !modal.classList.contains('hidden')) close();
                });
                // Settings screens must stay usable while typing or dragging sliders.
                modal.addEventListener('keydown', (event) => {
                    if (event.code === 'Escape') close();
                    event.stopPropagation();
                });
            }

            syncSettingsPanel() {
                const modal = this.optionsModal;
                if (!modal) return;
                const s = this.settings;
                modal.querySelectorAll('[data-gfx-preset]').forEach((button) => {
                    button.classList.toggle('active', button.dataset.gfxPreset === s.preset);
                });
                modal.querySelectorAll('[data-opt]').forEach((input) => {
                    const value = s[input.dataset.opt];
                    if (input.type === 'checkbox') input.checked = Boolean(value);
                    else if (Number(input.value) !== value) input.value = value;
                });
                const formats = {
                    renderScale: (v) => `${Math.round(v * 100)}%`, brightness: (v) => v.toFixed(2), fov: (v) => `${Math.round(v)}°`,
                    sensitivity: (v) => v.toFixed(4), volume: (v) => `${Math.round(v * 100)}%`, music: (v) => (v ? `${Math.round(v * 100)}%` : 'off'),
                };
                modal.querySelectorAll('[data-out]').forEach((out) => {
                    const key = out.dataset.out;
                    out.textContent = formats[key]?.(s[key]) ?? String(s[key]);
                });
                const hudButton = document.getElementById('btn-gfx-toggle');
                if (hudButton) hudButton.textContent = '⚙ Options [O]';
            }

            initShop() {
                const modal = document.getElementById('shop-modal');
                if (!modal) return;
                this.shopModal = modal;
                document.getElementById('old-menu-shop')?.addEventListener('click', () => this.openShop());
                document.getElementById('old-menu-rules')?.addEventListener('click', () => this.openHouseRules());
                document.getElementById('old-menu-register')?.addEventListener('click', () => this.openGuestRegister());
                document.getElementById('close-shop-modal')?.addEventListener('click', () => this.closeShop());
                modal.querySelectorAll('[data-shop]').forEach((button) => button.addEventListener('click', () => this.showShopTab(button.dataset.shop)));
                modal.addEventListener('mousedown', (event) => { if (event.target === modal) this.closeShop(); });
                modal.addEventListener('keydown', (event) => {
                    if (event.code === 'Escape') this.closeShop();
                    event.stopPropagation();
                });
                window.addEventListener('keydown', (event) => {
                    if (event.code === 'Escape' && !modal.classList.contains('hidden')) this.closeShop();
                });
                this.renderShop();
            }

            renderShop(message = '') {
                const list = document.getElementById('shop-list');
                const wallet = loadWallet();
                const bankText = String(wallet.bank);
                document.getElementById('shop-bank').textContent = bankText;
                const menuBank = document.getElementById('old-menu-bank');
                if (menuBank) menuBank.textContent = wallet.bank ? `${wallet.bank} gold` : '';
                document.getElementById('shop-status').textContent = message;
                if (!list) return;
                list.replaceChildren(...SHOP_ITEMS.map((item) => {
                    const owned = wallet.loadout[item.id] || 0;
                    const row = document.createElement('div');
                    row.className = 'shop-item';
                    const icon = document.createElement('div'); icon.className = 'icon'; icon.innerHTML = iconFor(item.id); // fixed drawings only, see hudParts.js
                    const info = document.createElement('div');
                    const name = document.createElement('div'); name.className = 'name'; name.textContent = item.name;
                    const blurb = document.createElement('div'); blurb.className = 'blurb'; blurb.textContent = item.blurb;
                    info.append(name, blurb);
                    if (owned) {
                        const note = document.createElement('div'); note.className = 'owned'; note.textContent = `Packed for your next run: ${owned}`;
                        info.append(note);
                    }
                    const button = document.createElement('button');
                    button.type = 'button'; button.className = 'opt-btn';
                    button.textContent = `${item.price} gold`;
                    button.setAttribute('aria-label', `Buy ${item.name} for ${item.price} gold`);
                    if (owned >= item.max) button.textContent = 'Packed';
                    button.disabled = wallet.bank < item.price || owned >= item.max;
                    button.addEventListener('click', () => {
                        const result = buyItem(item.id);
                        this.renderShop(result.ok ? `Packed ${item.name} for your next run.` : result.reason);
                        if (result.ok) this.sound.playPickupChime?.();
                    });
                    row.append(icon, info, button);
                    return row;
                }));
            }

            /** The rules for runs on your own; the leader of a party chooses at the party desk. */
            openHouseRules() {
                this.sound.init();
                this.houseRules ??= new HouseRules({ onTurn: () => this.sound.playPage() });
                this.houseRules.open({ ...loadHouseRules(), onChange: (chosen) => { saveHouseRules(chosen); this.updateStartButton(); } });
            }
            openPartyRules({ difficulty, rules, floor }, onChange, withLevels = false) {
                this.houseRules ??= new HouseRules({ onTurn: () => this.sound.playPage() });
                this.houseRules.open({ difficulty, rules, floor, withLevels, onChange });
            }
            /** From the end page, for the next run. */
            openRulesForNextRun() {
                const { party, ws } = this.accountMenu;
                if (!this.multiplayer.party || !party) { this.openHouseRules(); return; }
                let last = party.difficulty ?? 'Normal';
                let level = readFloor(party.floor);
                this.openPartyRules({ difficulty: last, rules: party.rules, floor: level }, ({ difficulty, rules, floor }) => {
                    if (floor !== level) { level = floor; ws?.setFloor(floor); } else if (difficulty !== last) { last = difficulty; ws?.setDifficulty(difficulty); } else ws?.setRules(rules);
                }, true);
            }
            openGuestRegister() {
                this.sound.init();
                this.guestRegister ??= new GuestRegister({ onTurn: () => this.sound.playPage() });
                this.guestRegister.open();
            }

            openShop() {
                if (!this.shopModal) return;
                this.sound.init();
                this.renderShop();
                this.shopModal.classList.remove('hidden');
                this.showShopTab('gear');
            }

            /** 'gear' for the next run, or 'outfit': the hat stand with its mirror, built the first time it is looked at. */
            showShopTab(tab) {
                const stand = document.getElementById('outfit-shop');
                const outfit = tab === 'outfit';
                this.shopModal.querySelectorAll('[data-shop]').forEach((button) => button.classList.toggle('active', button.dataset.shop === tab));
                document.getElementById('shop-list').hidden = outfit;
                stand.hidden = !outfit;
                document.getElementById('shop-status').textContent = '';
                if (!outfit) { this.outfitShop?.close(); return; }
                this.outfitShop ??= new OutfitShop(stand, {
                    say: (text) => { document.getElementById('shop-status').textContent = text; },
                    onBuy: () => this.sound.playCoins(5),
                    onChange: (worn) => {
                        this.multiplayer.outfit = worn;
                        const { bank } = loadWallet();
                        document.getElementById('shop-bank').textContent = String(bank);
                        const menuBank = document.getElementById('old-menu-bank');
                        if (menuBank) menuBank.textContent = bank ? `${bank} gold` : '';
                    },
                });
                const wanted = this.outfitShop;
                this.modelsReady.then(() => { if (!stand.hidden && !this.shopModal.classList.contains('hidden')) wanted.open(); });
            }

            closeShop() {
                this.shopModal?.classList.add('hidden');
                this.outfitShop?.close();
            }

            /** Adds purchased gear and revives to a fresh run. Never applied when resuming an autosave. */
            applyShopLoadout() {
                const loadout = takeLoadout();
                const packed = [];
                for (const item of SHOP_ITEMS) {
                    const count = loadout[item.id] || 0;
                    if (!count) continue;
                    if (item.id === 'revive') {
                        this.revivesLeft += count;
                        packed.push(count > 1 ? `${item.name} ×${count}` : item.name);
                    } else if (item.give) {
                        // Hand over every pack that was paid for: widen the stack instead of letting addItem() trim it.
                        const charges = item.give.charges * Math.min(count, item.max);
                        const existing = this.inventory.find((held) => held.id === item.give.id);
                        const maxCharges = Math.max(item.give.maxCharges, charges + (existing?.charges ?? 0));
                        if (existing) existing.maxCharges = Math.max(existing.maxCharges, maxCharges);
                        this.addItem({ ...item.give, charges, maxCharges });
                        packed.push(item.name);
                    }
                }
                if (packed.length) this.showBanner(`🧳 From the shop: ${packed.join(', ')}.`, 5000);
                this.renderShop();
            }

            openOptions() {
                if (!this.optionsModal) return;
                if (document.pointerLockElement) document.exitPointerLock();
                this.syncSettingsPanel();
                document.getElementById('options-leave-party')?.classList.toggle('hidden', !this.multiplayer.party);
                document.getElementById('options-abandon')?.classList.toggle('hidden', !this.inARun());
                this.armAbandon(false);
                // Changing account closes the party connection, so leave the party first.
                document.getElementById('options-account')?.classList.toggle('hidden', Boolean(this.multiplayer.party));
                Object.assign(this.moveState, { forward: false, backward: false, left: false, right: false });
                this.isSprinting = false;
                this.optionsModal.classList.remove('hidden');
            }

            /** Whether there is a run to give up: also while you lie on the floor and wait for help. */
            inARun() { return Boolean(this.currentRoomData && (this.isAlive || this.down)); }

            armAbandon(armed) {
                const button = document.getElementById('options-abandon');
                if (!button) return;
                clearTimeout(this.abandonTimer);
                button.dataset.armed = armed ? 'yes' : '';
                button.textContent = armed ? `${this.multiplayer.party ? 'Leave the party and the run' : `Give up at Door ${this.doorNo(this.currentRoomNum)}`}? Click again` : 'Abandon run';
                if (armed) this.abandonTimer = setTimeout(() => this.armAbandon(false), 4000);
            }

            /** A run cannot be brought back, so it takes two clicks. */
            askToAbandon() {
                if (document.getElementById('options-abandon')?.dataset.armed === 'yes') this.abandonRun();
                else this.armAbandon(true);
            }

            /** Gives the run up and goes back to the title screen. The gold goes to the bank as it does at the end of any run; the rest of a party plays on. */
            abandonRun() {
                this.armAbandon(false);
                this.closeOptions();
                if (!this.inARun()) return;
                const door = this.doorNo(Math.min(this.lastRoom, this.currentRoomNum));
                const { toBank } = this.settleRun(false, true);
                this.settlement = null;
                this.isAlive = false;
                this.forgetSavedRun();
                if (this.multiplayer.party) {
                    this.accountMenu.ws?.leaveParty();
                    this.multiplayer.endParty();
                }
                this.arrival = null;
                this.sound.stopArrival();
                this.sound.setMusic(null);
                this.forgetCloset();
                this.dropCarried();
                this.resetPuzzles();
                this.clearDown();
                this.clearAllEntities();
                this.clearLivery();
                this.race = null;
                this.entityHazard = null;
                this.closeHotel();
                this.currentRoomData = null; // as before the first run: there is no room to stand in
                if (document.pointerLockElement) document.exitPointerLock();
                for (const id of ['death-modal', 'hud-layer']) document.getElementById(id).classList.add('hidden');
                const title = document.getElementById('title-modal');
                title.classList.remove('hidden');
                title.removeAttribute('aria-hidden');
                this.updateStartButton();
                this.renderShop();
                const status = document.getElementById('game-start-status');
                delete status.dataset.kind;
                status.textContent = `You gave up at Door ${door}.${toBank ? ` ${toBank} gold went to your bank.` : ''}`;
                status.hidden = false;
            }

            closeOptions() {
                this.optionsModal?.classList.add('hidden');
            }



            /**
             * Notes from housekeeping: a short, one-time line of advice the first time a new danger or mechanic shows up.
             * Seen hints are remembered between runs so veterans are not nagged.
             */
            maybeShowHint(id) {
                const hints = {
                    drawers: 'Search the drawers. Batteries, bandages and charms are hidden inside, and one holds the key when a door is locked.',
                    dark: 'In the dark something climbs on to jingling keys. If yours jingle by themselves, stand still for a moment.',
                    locked: 'A locked door needs its key or a hairpin. The key lies in one of the drawers in the room.',
                    lost: `Somebody will be glad of that. Mister Lost sits behind Door ${this.doorNo(placeOf('lostproperty', this.sessionSeed))} and lets you choose something for it.`,
                    dupe: 'One of these two doors was made the wrong way round. Look at its number and at its handle.',
                    rush: COVER_WORDS.rosace.tip, clatter: COVER_WORDS.clatter.tip, ambush: COVER_WORDS.girandole.tip, eyes: COVER_WORDS.gazelier.tip,
                    porter: 'Keep walking while you hear squeaking wheels, and get round him. He takes whatever stands still and looks into wardrobes.',
                    linen: 'Something on the ceiling is drawn to light. Put your lamp out with F and wait until the rustling has passed.',
                    sitter: 'She only moves when nobody looks at her. Keep your eyes on her, walk backwards, and use the door behind you.',
                    gloam: 'Gloam cannot touch a flame. Keep your lighter or your torch lit (it burns faster nearby), or hide.',
                    drizzle: DRIZZLE_WORDS.tip,
                    wakeup: WAKEUP_WORDS.tip,
                    auditor: AUDIT_WORDS.tip,
                    runner: RUNNER_WORDS.hint,
                    seek: 'It is fast on the straight and helpless at a bolted door. Shut the doors behind you with E.',
                    boilerhouse: 'Four shovels have to hang on their hooks again. The Stoker cannot bear an open furnace: open one, and be somewhere else.',
                    winder: 'Five fuses lie about in here. Put them into the box beside the cage, flick its four levers, pull the main one, and keep away from the Stoker until the cage has come up.',
                    finale: 'Five fuses lie about in here. Put them into the box beside the lift, flick its four levers, pull the main one, and keep away from the Butler until the lift has come.',
                    library: 'Four overdue books stick out of the shelves somewhere, each with a sign on its spine. Put each one into the gap with the same sign, and the door opens.',
                    dining: 'Guests sit, staff carry. Bring each table its dish, and take a chair when the Butler comes.',
                    checkout: 'The switchboard stands on the front desk. Lift the receiver and listen. Then plug the cord into the name of the room you have heard.',
                    longhall: CALL_WORDS.tip, glasshouse: FLOWER_WORDS.tip,
                    gate: 'Iron bars before the door. Look along the walls for the lever that lifts them.',
                    lowHealth: 'You are badly hurt. Dressers often hold bandages.',
                    lowFuel: 'Your light is fading. Dressers often hold fresh batteries.',
                    stamina: 'Sprinting burns stamina. Use short bursts and recover while walking or standing still.',
                };
                const text = hints[id];
                const seen = this.settings.seenHints;
                if (!text || seen.includes(id)) return;
                seen.push(id);
                saveSettings(this.settings);
                let el = document.getElementById('house-hint');
                if (!el) {
                    el = document.createElement('div');
                    el.id = 'house-hint';
                    el.setAttribute('role', 'status');
                    document.body.appendChild(el);
                }
                el.replaceChildren(Object.assign(document.createElement('b'), { textContent: 'A note from housekeeping' }), text);
                el.classList.add('show');
                clearTimeout(this.hintTimeout);
                this.hintTimeout = setTimeout(() => el.classList.remove('show'), 7000);
            }

            showBanner(text, duration = 3800) {
                const banner = document.getElementById('event-banner');
                if (!banner) return;
                const { kind, words } = readMessage(text);
                banner.textContent = words;
                banner.dataset.kind = kind;
                banner.style.opacity = '1';
                clearTimeout(this.bannerTimeout);
                this.bannerTimeout = setTimeout(() => {
                    banner.style.opacity = '0';
                }, duration);
            }

            /*******************************************************************
             * 7. DETERMINISTIC HD 3D HOTEL ROOM GENERATOR (CO-OP SYNCED)
             *******************************************************************/
            disposeRoomResources(room) {
                if (!room?.group) return;
                const geometries = new Set();
                const materials = new Set();
                room.group.traverse((object) => {
                    if (object.isInstancedMesh) object.dispose(); // its list of places belongs to this room alone
                    if (object.geometry) geometries.add(object.geometry);
                    const objectMaterials = Array.isArray(object.material) ? object.material : [object.material];
                    objectMaterials.forEach((material) => { if (material) materials.add(material); });
                });

                this.scene.remove(room.group);
                // Prop geometry/materials from PropLibrary are cached and reused by every room: never dispose those.
                geometries.forEach((geometry) => { if (!geometry.userData?.shared) geometry.dispose(); });
                const sharedMaterials = new Set([this.brassMat, this.woodMat, this.darkWoodMat]);
                materials.forEach((material) => {
                    if (sharedMaterials.has(material) || material.userData?.shared) return;
                    if (material.userData?.disposeMap) material.map?.dispose();
                    material.dispose();
                });
            }

            /** Takes the whole building down: for a new run, or when a teleport starts you off somewhere else. */
            closeHotel() {
                this.multiplayer?.remotePlayers?.forEach((avatar) => { avatar.wardrobe = null; }); // their wardrobes go with the rooms
                this.hotelRooms.forEach((room) => this.disposeRoomResources(room));
                this.hotelRooms.clear();
                this.activeRooms = [];
                this.interactables = [];
                this.lastZ = undefined;
                this.hotel = layOutHotel(this.sessionSeed);
            }

            /**
             * Builds one more room of the hotel, nearest first, until all of them stand. After that no door has anything to load.
             * The next few doors come one a frame, the rest only every fourth frame, so that a run does not begin with a stutter.
             */
            prepareNextRoom() {
                if (!this.modelsLoaded || this.hotelRooms.size > this.lastRoom) return false;
                this.buildTurn = ((this.buildTurn ?? 0) + 1) % 4;
                for (let away = 1; away <= this.lastRoom; away++) {
                    for (const roomNum of [this.currentRoomNum + away, this.currentRoomNum - away]) {
                        if (roomNum < 0 || roomNum > this.lastRoom || this.hotelRooms.has(roomNum)) continue;
                        if (away > 3 && this.buildTurn) return false;
                        this.createRoom(roomNum);
                        return true;
                    }
                }
                return false;
            }

            /** The rooms you can walk through: from the last door that shut behind you to the furthest one you have opened. */
            openRooms() {
                return this.hotel.slice(this.firstOpenRoom, Math.min(this.lastRoom, this.currentRoomNum) + 1);
            }

            /**
             * Leaves out the rooms you cannot see at the moment: those that lie wholly behind you. And only the room the
             * shadow lamp hangs in casts shadows with its wall pieces: of those many copies three.js cannot tell which a
             * view of the lamp takes in, so every room's were drawn six times over.
             */
            cullRooms() {
                this.viewFrustum ??= new THREE.Frustum();
                this.viewMatrix ??= new THREE.Matrix4();
                this.camera.updateMatrixWorld();
                this.viewFrustum.setFromProjectionMatrix(this.viewMatrix.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse));
                const lamp = this.lights.slots[0];
                const lampZ = (lamp.source ? lamp.light : this.camera).position.z; // where no lamp casts, the room you stand in, for the flashlight
                this.activeRooms.forEach((room) => {
                    room.bounds ??= new THREE.Box3(new THREE.Vector3(-room.width / 2 - 1, -1, room.origin.z - room.length - 3), new THREE.Vector3(room.width / 2 + 1, 16, room.origin.z + 1));
                    const seen = room.bounds.containsPoint(this.camera.position) || this.viewFrustum.intersectsBox(room.bounds);
                    const lit = lampZ <= room.origin.z && lampZ >= room.origin.z - room.length;
                    if (seen === room.seen && lit === room.lit) return;
                    room.seen = seen;
                    room.lit = lit;
                    room.instanced ??= (() => { const all = []; room.group.traverse((part) => { if (part.isInstancedMesh) { part.userData.casts = part.castShadow; all.push(part); } }); return all; })();
                    room.instanced.forEach((part) => { part.visible = seen; part.castShadow = lit && part.userData.casts; });
                });
            }

            updateHotelView(force = false) {
                const open = this.openRooms();
                if (!open.length) return;
                const at = roomAt(open, this.playerPos.z).roomNum;
                if (!force && at === this.viewedFrom) return;
                this.viewedFrom = at;
                const shown = open.filter(({ roomNum }) => Math.abs(roomNum - at) <= 2).map(({ roomNum }) => this.createRoom(roomNum));
                this.activeRooms.forEach((room) => { if (!shown.includes(room)) this.scene.remove(room.group); });
                shown.forEach((room) => {
                    if (!room.group.parent) this.scene.add(room.group);
                    if (room.entranceLeaf) room.entranceLeaf.visible = room.roomNum === this.firstOpenRoom;
                });
                this.activeRooms = shown;
                this.interactables = shown.flatMap((room) => (room === this.currentRoomData ? room.interactables : room.interactables.filter((item) => item.type !== 'door')));
            }

            /** A wall with a hole for a door or a niche at `doorX` (null: no hole, or a list of doors from left to right). The wallpaper lines up as on a plain wall. */
            createEndWall(width, height, doorX, material, { half, top: over } = DOORWAY) {
                const wall = new THREE.Group();
                const part = (left, right, bottom, top) => {
                    if (right - left < 0.01 || top - bottom < 0.01) return;
                    const geometry = new THREE.PlaneGeometry(right - left, top - bottom);
                    const { uv } = geometry.attributes;
                    for (let i = 0; i < uv.count; i++) uv.setXY(i, (left + uv.getX(i) * (right - left) + width / 2) / PAPER_METRES, (bottom + uv.getY(i) * (top - bottom)) / height);
                    const mesh = new THREE.Mesh(geometry, material);
                    mesh.position.set((left + right) / 2, (bottom + top) / 2, 0);
                    mesh.receiveShadow = true;
                    mesh.userData.shell = true; // graphics/doorwayCull.js leaves walls, floor and ceiling alone
                    wall.add(mesh);
                };
                let from = -width / 2;
                for (const x of doorX === null ? [] : [doorX].flat()) {
                    part(from, x - half, 0, height);
                    part(x - half, x + half, over, height);
                    from = x + half;
                }
                part(from, width / 2, 0, height);
                return wall;
            }

            /** Builds a room where the floor plan puts it, once per run, without showing it yet. */
            createRoom(roomNum) {
                const standing = this.hotelRooms.get(roomNum);
                if (standing) return standing;
                const { originZ, entranceX, exitX } = this.hotel[roomNum];
                const originVec = new THREE.Vector3(0, 0, originZ);
                const { rng, roomType, subtitle, width, length, height, variation, floor: floorKind, kit: depthKit, gate, secret, clock } = window.LegacyRoomGeneration.createRoomPlan(roomNum, this.sessionSeed);
                const group = new THREE.Group();
                group.position.copy(originVec);

                const interactables = [];
                const roomLights = [];
                // World-space footprints the player cannot walk through (room-local centre + half extents).
                const colliders = [];
                const tickers = []; // props with an animated `userData.tick(elapsed)` (clock pendulums, spinning key)
                const addCollider = (cx, cz, hx, hz) => colliders.push({
                    minX: originVec.x + cx - hx, maxX: originVec.x + cx + hx,
                    minZ: originVec.z + cz - hz, maxZ: originVec.z + cz + hz,
                });

                const isDark = roomType === 'dark';
                const setting = sceneOf(roomType, this.sessionSeed);
                const plan = setPlan(setting); // the library, the courtyard and the exit bring their own scene from Blender
                const wing = wingOf(roomNum, this.sessionSeed);
                const hall = plan ? null : planHallway({ roomNum, roomType, variation, width, length, height, seed: this.sessionSeed, entranceX, exitDoors: roomType === 'dupe' ? [-2.4, 2.4] : [exitX], gate, secret, clock, floor: floorKind, kit: depthKit });
                const places = plan ?? hall; // both say where the wardrobes and dressers stand

                // Floor
                const floorMat = !depthKit && (roomType === 'courtyard' || roomType === 'finale')
                    ? new THREE.MeshStandardMaterial({ map: this.stoneTex, roughness: 0.42, metalness: 0.12 })
                    : depthKit ? new THREE.MeshStandardMaterial({ ...groundOf(wing), bumpScale: 0.05, roughness: DEPTHS[wing].ground === 'slabs' ? 0.42 : 0.86, metalness: 0.03 })
                    : hall && floorKind !== 'carpet' ? new THREE.MeshStandardMaterial({ ...floorOfKind(floorKind), bumpScale: 0.03, roughness: floorKind === 'wood' ? 0.48 : 0.8, metalness: 0.04 }) // waxed boards
                    : new THREE.MeshStandardMaterial({ ...carpetOf(wing), bumpScale: 0.04, roughness: 0.9, metalness: 0.02 });
                const across = hall && floorKind !== 'carpet' ? FLOOR_METRES : CARPET_METRES;
                const floor = new THREE.Mesh(plan && setting !== 'library' ? new THREE.PlaneGeometry(width, length) : patternedPlane(width, length, across, across), floorMat); // the library walks on its own carpet, at its true size
                floor.rotation.x = -Math.PI / 2;
                floor.position.set(0, SPECIAL_ROOMS[roomType]?.deep ? -SPECIAL_ROOMS[roomType].deep : SCENE_AIR[setting]?.deep ? -SCENE_AIR[setting].deep : plan?.water ? Math.min(...plan.water.map(({ y = 0 }) => y)) - 1.6 : plan && setting !== 'library' ? -0.04 : 0, -length / 2); // their own ground lies on top
                floor.receiveShadow = true;
                floor.userData.shell = true;
                group.add(floor);

                const flood = hall && depthKit ? DEPTHS[wing].flood : null; // the Drowned Cellars stand under water
                if (flood) { const water = createWater({ x: 0, z: -length / 2, width, length, ...flood }); group.add(water); tickers.push(water); }
                if (!plan && floorKind === 'carpet') {
                    [-width / 2 + 0.55, width / 2 - 0.55].forEach(bx => {
                        const trimFloor = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.02, length), this.darkWoodMat);
                        trimFloor.position.set(bx, 0.01, -length / 2);
                        trimFloor.receiveShadow = true;
                        group.add(trimFloor);
                    });
                }

                // Ceiling
                const ceilMat = roomType === 'courtyard'
                    ? new THREE.MeshBasicMaterial({ color: 0x050914 })
                    : depthKit ? new THREE.MeshStandardMaterial({ color: DEPTHS[wing].tones[1], roughness: 0.95 })
                    : new THREE.MeshStandardMaterial({ map: this.ceilingTex, roughness: 0.72, metalness: 0.05 });
                const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(width, length), ceilMat);
                ceiling.rotation.x = Math.PI / 2;
                ceiling.position.set(0, height, -length / 2);
                ceiling.userData.shell = true;
                if (roomType !== 'courtyard') group.add(ceiling);

                // Walls
                const wallMat = roomType === 'courtyard'
                    ? new THREE.MeshStandardMaterial({ color: 0x07090d, roughness: 0.95 })
                    : roomType === 'finale' ? new THREE.MeshStandardMaterial({ color: 0x140b08, roughness: 0.95 })
                    : plan ? new THREE.MeshStandardMaterial({ color: 0x120a07, roughness: 0.95 })
                    : new THREE.MeshStandardMaterial({ ...(HALL_SHAPES[variation]?.staff ? plasterOf(isDark) : wallpaperOf(wing, isDark)), bumpScale: 0.035, roughness: 0.82, metalness: 0.04 });

                const niche = hasSetPieces('hall') ? hall?.niche : null;
                const leftWall = this.createEndWall(length, height, niche?.side === -1 ? -niche.z - length / 2 : null, wallMat, NICHE);
                leftWall.rotation.y = Math.PI / 2; leftWall.position.set(-width / 2, 0, -length / 2);
                const rightWall = this.createEndWall(length, height, niche?.side === 1 ? niche.z + length / 2 : null, wallMat, NICHE);
                rightWall.rotation.y = -Math.PI / 2; rightWall.position.set(width / 2, 0, -length / 2);
                const byRevolvingDoor = setting === 'checkout'; // the last room of the hotel has no door in its far wall (checkoutMethods.js)
                const frontWall = this.createEndWall(width, height, roomType === 'dupe' ? [-2.4, 2.4] : byRevolvingDoor ? null : exitX, wallMat);
                frontWall.position.z = -length;
                group.add(leftWall, rightWall, frontWall);

                // Closed off behind the player too: other rooms can only be seen through an open door.
                const lift = roomType === 'reception' && this.hangLift(group); // shut: nobody comes in by it any more
                const hasEntrance = roomNum > 0 || roomType === 'backhall'; // there you came in through a door that is shut now
                const backWall = this.createEndWall(width, height, hasEntrance ? -entranceX : null, wallMat);
                backWall.rotation.y = Math.PI;
                group.add(backWall);
                let entranceLeaf = null;
                if (hasEntrance) {
                    const entrance = this.props.entrance();
                    entranceLeaf = entrance.children[entrance.children.length - 1]; // shut only where you cannot go back
                    entrance.position.set(entranceX, 0, -0.14);
                    entrance.rotation.y = Math.PI;
                    group.add(entrance);
                } else {

                    if (!lift && !hasSetPieces('hall')) { // the kit brings the real lift
                        const elevFrame = new THREE.Mesh(new THREE.BoxGeometry(3.2, 3.4, 0.25), this.darkWoodMat);
                        elevFrame.position.set(0, 1.7, -0.12);
                        group.add(elevFrame);
                    }
                }

                // Panels, pilasters, ceiling, guest doors and everything that stands or hangs along the walls
                const theRunner = Boolean(hall) && runnerRooms(this.sessionSeed).has(roomNum); // its carpet lies here instead of the hall's own rugs
                if (hall) {
                    for (const kit of ['hall', 'parts', 'service', 'backstairs', depthKit].filter(Boolean)) {
                        const here = hall.placements.filter(({ file = 'hall', piece }) => file === kit && !(theRunner && (piece === 'runner_a' || piece === 'runner_b')));
                        if (here.length) group.add(placeSetPieces(kit, here));
                    }
                    const rain = createWindowRain(hasSetPieces('hall') ? hall.placements.filter(({ piece }) => piece === 'window') : []);
                    if (rain) group.add(rain);
                    if (hall.numbers.length) group.add(createDoorNumbers(hall.numbers));
                    hall.lamps.forEach(({ x, y, z, rotY, model }) => {
                        const sconce = (model && copyPiece(model)) || this.createWallSconceMesh();
                        sconce.position.set(x, y, z);
                        sconce.rotation.y = rotY;
                        group.add(sconce);
                    });
                    hall.props.forEach(({ kind, x, z, rotY }) => {
                        const prop = this.props.furniture(kind, roomNum);
                        prop.position.set(x, 0, z);
                        prop.rotation.y = rotY;
                        group.add(prop);
                        if (prop.userData.tick) tickers.push(prop);
                    });
                    hall.colliders.forEach((c) => addCollider((c.minX + c.maxX) / 2, (c.minZ + c.maxZ) / 2, (c.maxX - c.minX) / 2, (c.maxZ - c.minZ) / 2));
                    standFurniture(group, hall.furniture, tickers); // the newer pieces (world/furnishings.js)
                    furnitureColliders(hall.furniture).forEach((box) => addCollider(...box));
                    hall.nooks.forEach(({ x, y, z, fire }) => {
                        const glow = new RoomLight(depthKit ? styleOf(wing).glow : fire ? 0xff7a35 : 0xffb45a, fire ? 1.5 : 0.8, fire ? 8 : 5);
                        glow.position.set(x, y, z);
                        glow.userData.nook = true;
                        group.add(glow);
                    });
                    if (hall.runner && !theRunner) {
                        const long = length - 0.5;
                        const rug = new THREE.Mesh(patternedPlane(RUNNER.wide, long, RUNNER.wide, long / Math.round(long / RUNNER.metres)), new THREE.MeshStandardMaterial({ ...runnerOf(wing), bumpScale: 0.04, roughness: 0.95 }));
                        rug.rotation.x = -Math.PI / 2; rug.position.set(0, 0.02, -length / 2);
                        rug.receiveShadow = true;
                        group.add(rug);
                    }
                }

                // Chandeliers & Lights
                // As in the halls: the cold Cellars keep their colour, and so does the Long Corridor with its sickly gas light.
                const scene = plan ? furnishSetRoom(group, setting, depthKit || roomType === 'longhall' ? 0 : 0.2) : null;
                if (scene) {
                    roomLights.push(...scene.lamps);
                    tickers.push(...scene.tickers);
                    plan.colliders.forEach((c) => addCollider((c.minX + c.maxX) / 2, (c.minZ + c.maxZ) / 2, (c.maxX - c.minX) / 2, (c.maxZ - c.minZ) / 2));
                } else if (!isDark) {
                    hall.hanging.forEach(({ kind, z: lz }, i) => {
                        // A chandelier, the three green shades over a billiard table, or a bare bulb in its cage under the pipes
                        const bulb = kind === 'bulb' ? copyPiece('service:bulb_cage') : null;
                        const hung = kind === 'lamp' ? copyPiece(`${depthKit}:lamp_hang`) : null; // modelled where it hangs
                        const chandGroup = bulb || hung ? new THREE.Group() : (kind === 'billiard' && copyPiece('parts:billiard_lamp')) || this.createChandelierMesh();
                        if (hung) { hung.position.y = 0.1 - height; chandGroup.add(hung); }
                        if (bulb) { bulb.rotation.x = Math.PI / 2; bulb.position.y = -0.9; chandGroup.add(bulb); }
                        chandGroup.position.set(0, kind === 'billiard' ? 0 : height - 0.1, lz);
                        group.add(chandGroup);

                        const pLight = softLamp(new RoomLight(kind === 'bulb' ? 0xe6dca0 : kind === 'billiard' ? 0xffe0a0 : styleOf(wing).lamp, hall.hanging.length > 2 ? 0.79 : 0.97, 18), depthKit ? 0 : 0.2);
                        pLight.position.set(0, height - 1.0, lz);
                        pLight.wantsShadow = i === 0; // costs nothing while Dynamic shadows is off
                        group.add(pLight);

                        // Fake volumetrics: a halo around the lamp and a soft shaft of light falling to the floor.
                        const halo = createHalo(styleOf(wing).glow, 2.6, 0.5);
                        halo.position.set(0, height - 0.95, lz);
                        const shaft = createLightShaft(styleOf(wing).glow, height - 1.1, Math.min(3.0, width * 0.26), 0.07);
                        shaft.position.set(0, height - 0.95, lz);
                        group.add(halo, shaft);
                        roomLights.push({ light: pLight, baseIntensity: pLight.intensity, group: chandGroup, halo, shaft, breaks: true });
                    });
                }

                // Wardrobes
                places.wardrobes.filter((_, i) => i % 2 === 0 || !this.difficulty.rules?.includes('single_occupancy')).forEach(cp => {
                    const closetMesh = this.createClosetMesh();
                    closetMesh.position.set(cp.x, 0, cp.z);
                    closetMesh.rotation.y = cp.rotY;
                    group.add(closetMesh);
                    const sideways = Math.abs(Math.sin(cp.rotY)) > 0.5; // 1.85 wide and 1.25 deep, turned against a side wall or not
                    addCollider(cp.x, cp.z, sideways ? 0.72 : 1.02, sideways ? 1.02 : 0.72);

                    const closet = this.createCloset(closetMesh, cp.x, originVec.z + cp.z, cp.rotY);
                    interactables.push({
                        type: 'closet',
                        closet,
                        worldPos: new THREE.Vector3(cp.x, 1.5, cp.z).add(originVec),
                        title: 'Wardrobe',
                        desc: 'Climb in between the coats',
                        onInteract: () => this.toggleClosetHide(closet)
                    });
                });

                // Dressers & Keys
                const keyNeeded = roomType === 'locked';
                let keySpawned = false;

                places.dressers.forEach((spot, idx) => {
                    const dresserObj = this.createDresserMesh(idx + roomNum);
                    dresserObj.group.position.set(spot.x, 0, spot.z);
                    dresserObj.group.rotation.y = spot.rotY;
                    group.add(dresserObj.group);
                    const alongWall = Math.abs(Math.sin(spot.rotY)) > 0.5;
                    addCollider(spot.x, spot.z, alongWall ? 0.6 : 1.16, alongWall ? 1.16 : 0.6);

                    const hasKeyHere = keyNeeded && !keySpawned && idx === roomNum % 2; // either dresser may hold it
                    if (hasKeyHere) keySpawned = true;

                    this.fitDrawers(dresserObj.group, spot, idx, roomNum, originVec, hasKeyHere ? roomNum + 1 : null, interactables);
                });

                if (hall) this.clickLocks(roomNum, hall, originVec, tickers);

                if (niche) this.setupSecret(group, originVec, niche, interactables, roomNum);
                if (roomType === 'lostproperty') this.setupLostProperty(group, originVec, plan, interactables);
                if (roomType === 'finale') this.setupPowerHouse(group, originVec, interactables, addCollider, rng, plan, this.floorNow === 2 ? scene?.lift : null);

                // Exit Doors
                const nextNumStr = this.doorNo(roomNum + 1);
                let mainDoorPivot = null;

                if (roomType === 'dupe') {
                    const realOnLeft = rng() < 0.5;
                    const plug = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 3.52), new THREE.MeshBasicMaterial({ color: 0x030202 }));
                    plug.position.set(realOnLeft ? 2.4 : -2.4, 1.76, -length - 0.03);
                    group.add(plug);
                    [-2.4, 2.4].forEach((dx, idx) => {
                        const isReal = (idx === 0 && realOnLeft) || (idx === 1 && !realOnLeft);
                        const doorAssembly = this.createDoorAssembly(nextNumStr, false); // the right number on both
                        doorAssembly.frame.position.set(dx, 0, -length + 0.14);
                        group.add(doorAssembly.frame);
                        if (isReal) mainDoorPivot = doorAssembly.pivot; else this.turnDoorRound(doorAssembly.pivot);

                        interactables.push({
                            type: 'door',
                            worldPos: new THREE.Vector3(dx, 1.5, -length + 0.6).add(originVec),
                            title: `Door ${nextNumStr}`,
                            desc: 'Open',
                            onInteract: () => {
                                if (this.auditorHoldsDoor?.(roomObj)) return;
                                if (isReal) this.openNextDoor(doorAssembly.pivot, originVec, length);
                                else this.openFalseDoor({ pivot: doorAssembly.pivot, plug, x: dx, room: roomObj });
                            }
                        });
                    });
                } else if (!byRevolvingDoor) {
                    const errand = roomType === 'finale' ? null : errandIn(setting); // the last doors have the fuse box, not the sacks of coal (errandMethods.js keeps them)
                    const isLocked = keyNeeded || Boolean(errand) || setting === 'lobby'; // the errands and the guest book say what is needed, and unlock it
                    const doorAssembly = scene?.lift ?? this.createDoorAssembly(nextNumStr, roomType === 'library' || roomType === 'finale');
                    if (!scene?.lift) {
                        doorAssembly.frame.position.set(0, 0, -length + 0.14);
                        group.add(doorAssembly.frame);
                    }
                    mainDoorPivot = doorAssembly.pivot;
                    if (this.race) this.hangDoorClock(mainDoorPivot);

                    if (Object.hasOwn(SPECIAL_ROOMS, roomType)) {
                        const over = new RoomLight(0xffc27a, 1.1, 8);
                        over.position.set(0, 3.3, -length + 1.6);
                        group.add(over);
                    }
                    if (isDark || roomType === 'seek') {
                        const guideLight = new RoomLight(NIGHT_LAMP, 1.35, 11);
                        guideLight.position.set(0, 2.5, -length + 1.1);
                        group.add(guideLight);
                    }

                    interactables.push({
                        type: 'door',
                        locked: isLocked,
                        worldPos: new THREE.Vector3(0, 1.5, -length + 0.6).add(originVec),
                        title: isLocked ? `Locked Door ${nextNumStr} 🔒` : `${roomType === 'finale' ? `The ${this.liftWord()} · ` : ''}Door ${nextNumStr}`,
                        desc: isLocked ? 'It needs its key or a hairpin' : roomType === 'finale' ? 'The way out. It needs power' : 'Open to enter the next room',
                        onInteract: (interObj) => {
                            if (this.auditorHoldsDoor?.(roomObj)) return; // on account: nothing is used up on it either
                            if (roomObj.errands && !this.errandExit(roomObj.errands)) return;
                            if (roomType === 'finale' && !this.liftReady()) return;
                            if (roomObj.lobby && !this.lobbyExit(roomObj.lobby)) return;
                            if (roomObj.timeclock && !roomObj.timeclock.stamped) { this.sound.playLockClick(0.9); this.showBanner(`🕰️ Nobody ${roomNum ? 'leaves' : 'starts'} without a stamp. The time clock hangs beside the door.`); return; }
                            if (roomObj.gate && !roomObj.gate.open) { this.sound.playLockClick(0.9); this.showBanner('🔒 Iron bars. Somewhere in this room must be a lever.'); return; }
                            if (interObj.locked && !errand) {
                                if (this.inventory.some((item) => keyFits(item, roomNum + 1))) {
                                    this.consumeItem('key', 1);
                                    interObj.locked = false;
                                    this.sound.playPickupChime();
                                    this.showBanner(`🔓 Unlocked Door ${nextNumStr} with the Key!`);
                                } else if (this.hasItem('lockpick')) {
                                    this.consumeItem('lockpick', 1);
                                    interObj.locked = false;
                                    this.sound.playUnlock();
                                    this.ringServants();
                                    this.showBanner(`🔔 The hairpin springs the lock of Door ${nextNumStr}, and the servants' bells ring. Somebody will come sooner now.`, 4600);
                                } else {
                                    this.sound.playLocked?.();
                                    this.showBanner('🔒 Locked. The key must be in one of the drawers.');
                                    return;
                                }
                            }
                            this.openNextDoor(doorAssembly.pivot, originVec, length);
                        }
                    });
                }

                const roomObj = {
                    roomNum, roomType, variation, floorKind, depth: depthKit ? wing : null, flooded: Boolean(flood), sunk: floor.position.y < -0.1, setting, group, origin: originVec.clone(), width, length, height, interactables, roomLights, mainDoorPivot, colliders, tickers, subtitle, entranceLeaf, plan, lift: scene?.lift ?? null,
                    hall, // what planHallway made of an ordinary hall: the Wake-Up Call reads its doors and clocks, the Drizzle its hanging lamps
                };
                if (errandIn(setting) && roomType !== 'finale') this.setupErrands(roomObj);
                if (roomType === 'reception') this.setupLobby(roomObj);
                if (byRevolvingDoor) this.setupCheckout(roomObj);
                if (roomType === 'glasshouse') this.plantFlowers(roomObj, plan);
                if (roomType === 'longhall') this.numberGuestDoors(roomObj);
                if (roomType === 'seek') this.hangKeyRing(roomObj);
                if (depthKit && hall) this.layRails(roomObj); // where Clatter can come
                if (depthKit && hall && roomNum > 0) this.hangDrips(roomObj, hall, depthKit, exitX, entranceX);
                if (depthKit === 'works' && hall && !roomObj.drips?.length) this.leakSteam(roomObj, hall); // one thing to look out for at a time
                roomObj.windows = hall?.placements.filter(({ piece }) => piece === 'window') ?? [];
                if (hall?.clock && this.race) this.setupWindingClock(roomObj, group, originVec, hall.clock, interactables, tickers);
                if (plan?.timeclock) this.setupTimeClock(roomObj, group, originVec, plan.timeclock, interactables);
                if (hall?.lever) this.setupGate(roomObj, group, originVec, length, exitX, hall.lever, interactables);
                // Shadows under the furniture, darker corners and the light of the wall lamps (graphics/contactShade.js).
                // A big room from Blender has a map of its floor: the floor darkens towards what stands on it, and where water or a drop
                // lies somewhere under your feet, the shadows stop at the edge of the floor. Nothing of it is drawn on 'lowest'.
                const map = plan && !this.settings.plain ? floorMapOf(setting) : null;
                const drop = roomObj.sunk;
                shadeRoom(group, { width, length, height, walls: !plan, floor: !flood && (!drop || Boolean(map)), ceiling: roomType !== 'courtyard', lamps: depthKit ? [] : hall?.lamps, map, drop }); // warm light on the paper is for upstairs, not for the cold lamps below

                if (theRunner) this.layCarpet(roomObj);
                this.hotelRooms.set(roomNum, roomObj);
                if (lampsOut(this.difficulty.rules, roomType)) this.blowOut(roomObj);
                const taken = this.taken?.get(roomNum);
                if (taken) interactables.forEach((item) => { if (taken.has(item.once ?? `drawer-${item.drawerIndex}`)) (item.markGone ?? item.markLooted)(); });
                this.applyGlowSetting(roomObj);
                return roomObj;
            }

            /** The run reaches a room: its door has just opened, or a teleport ended there. */
            enterRoom(roomNum, lateIn = false) {
                const roomObj = this.createRoom(roomNum);
                const { roomType, subtitle, roomLights } = roomObj;
                this.clearRoomBoundEntities();
                if (this.hotel[roomNum].sealed) {
                    this.firstOpenRoom = roomNum;
                    this.forgetDrip?.(); // the hall it lives in is shut off now
                    Object.assign(this.playerPos, throughDoor(this.playerPos, this.hotel[roomNum])); // whoever stood beside the door comes through it, not through the wall
                    this.lastZ = undefined;
                    if (this.rushEntity) { this.disposeEntityMesh(this.rushEntity.mesh); this.rushEntity = null; } // it stays outside
                }
                this.leaveErrands(roomObj.errands);
                this.currentRoomData = roomObj;
                this.activeInteractable = null; // a key press before the next frame must not reach the old room's door
                this.dropSpentKeys(roomNum);
                if (roomNum > 0) this.noteDoor(roomNum);
                this.raceEnters(roomNum);
                document.getElementById('room-subtitle').textContent = subtitle;
                document.getElementById('library-hud').classList.toggle('hidden', !(roomObj.errands || roomObj.board || roomType === 'finale'));
                this.lockView = null;
                document.getElementById('lock-help')?.classList.add('hidden');
                this.strikeClock(roomNum); // first, so that whatever else happens here is said after it
                this.setAir(roomObj);
                this.airElsewhere = false;
                const wingName = newWing(roomNum, this.sessionSeed);
                if (wingName) this.showBanner(`✨ ${wingName}`, 4200);

                this.heardRoom = null; // animate() sets hum, rain and floor from the room you stand in
                this.sound.setMusic(roomType === 'seek' ? 'dark' : roomObj.depth && !['library', 'finale', 'dark'].includes(roomType) ? 'cellar' : roomType);
                roomLights.forEach((entry) => { if (!entry.dead) entry.dim = lampsOut(this.difficulty.rules, roomType) ? 0 : 1; });
                this.updateHotelView(true);
                this.lights.snap();
                if (roomObj.errands) this.enterErrands(roomObj);
                if (roomObj.board) this.enterBoard(roomObj);
                if (roomType === 'finale') {
                    this.updatePowerHUD();
                    this.spawnHunter(roomObj);
                    this.showBanner(`🔒 The last ${this.liftWord()}, and no power. Find five fuses for the box beside it. ${this.hunterName(true)} is here too: crouch!`, 6500);
                }

                if (roomType === 'longhall') this.meetConcierge(roomObj);

                // A note from housekeeping for the first time each kind of room shows up.
                const roomHint = roomNum === 1 ? 'drawers' : roomObj.gate ? 'gate' : (['dark', 'locked', 'dupe', 'library', 'dining', 'finale', 'longhall', 'glasshouse'].includes(roomType) ? sceneOf(roomType, this.sessionSeed) : null);
                if (roomHint) setTimeout(() => { if (this.currentRoomData === roomObj && this.isAlive) this.maybeShowHint(roomHint); }, 1800);

                // One player picks each room's monsters and tells the others in it.
                if (roomNum > 0 && !this.suppressSpawns && (lateIn || this.multiplayer.decidesMonsters(roomNum))) {
                    this.evaluateRoomEntitySpawns(roomObj, lateIn); // from the seed, so it is the same one, and nobody else is told
                }
            }

            /** Fog, dust, the moon and the light from everywhere, as they are in this room. */
            setAir(roomObj) {
                const { roomNum, roomType } = roomObj;
                const isDark = roomType === 'dark';
                this.lights.setMoon(roomType === 'courtyard' ? roomObj : null);
                const special = SPECIAL_ROOMS[roomType] ?? SCENE_AIR[roomObj.setting];
                if (roomType === 'courtyard') {
                    this.scene.fog.color.setHex(0x050a14); this.scene.fog.density = 0.02;
                    this.dustPoints.material.color.setHex(0x93c5fd); this.dustPoints.material.size = 0.07;
                } else if (roomType === 'seek') {
                    this.scene.fog.color.setHex(0x06100c); this.scene.fog.density = 0.032;
                    this.dustPoints.material.color.setHex(0xffd89e); this.dustPoints.material.size = 0.055;
                } else if (roomType === 'finale' && !special) {
                    this.scene.fog.color.setHex(0x0a0807); this.scene.fog.density = 0.026;
                    this.dustPoints.material.color.setHex(0xffd89e); this.dustPoints.material.size = 0.05;
                } else if (special) {
                    this.scene.fog.color.setHex(special.fog[0]); [, this.scene.fog.density] = special.fog;
                    this.dustPoints.material.color.setHex(special.dust[0]); [, this.dustPoints.material.size] = special.dust;
                } else if (roomType === 'library') {
                    this.scene.fog.color.setHex(0x0b0706); this.scene.fog.density = 0.026;
                    this.dustPoints.material.color.setHex(0xffd89e); this.dustPoints.material.size = 0.055;
                } else if (isDark) {
                    this.scene.fog.color.setHex(0x020203); this.scene.fog.density = 0.092;
                    this.dustPoints.material.color.setHex(0x94a3b8); this.dustPoints.material.size = 0.045;
                } else {
                    this.scene.fog.color.setHex(styleOf(wingOf(roomNum, this.sessionSeed)).fog); this.scene.fog.density = 0.05;
                    this.dustPoints.material.color.setHex(0xffd89e); this.dustPoints.material.size = 0.055;
                }
                this.scene.background.copy(this.scene.fog.color);
                this.haze = this.scene.fog.density;
                const sky = special?.sky ?? (roomObj.plan && !roomObj.depth ? [0x5a3a2a, 0x160c0a] : styleOf(wingOf(roomNum, this.sessionSeed)).sky);
                this.hemiLight.color.setHex(sky[0]);
                this.hemiLight.groundColor.setHex(sky[1]);
            }

            /*******************************************************************
             * 7B. 3D PROP BUILDERS
             *******************************************************************/
            // The prop meshes live in src/props/Props.js (shared, cached geometry and materials).

            createChandelierMesh(crimsonMode = false) { return this.props.chandelier(crimsonMode); }
            createWallSconceMesh() { return this.props.sconce(); }
            createFramedPaintingMesh(variant) { return this.props.painting(variant); }
            createDoorAssembly(numStr, isBoss = false) { return this.props.door(numStr, isBoss); }
            createClosetMesh() { return this.props.wardrobe(); }
            createDresserMesh(variant = 0) { return this.props.dresser(variant); }
            createGlowingKeyPickup() { return this.props.keyPickup(); }

            /** Doors swing on their hinge; the lift gate at the end slides aside. `progress` goes from 0 (shut) to 1. */
            setDoorOpen(pivot, progress) {
                const done = Math.min(1, progress);
                if (pivot.userData.slide) pivot.position.x = pivot.userData.slide * done * done * (3 - 2 * done);
                else pivot.rotation.y = done * Math.PI * 0.56;
            }

            openNextDoor(doorPivot, currentOrigin, currentLength, fromNetwork = false) {
                if (doorPivot && doorPivot.userData.opened) return;
                if (doorPivot) {
                    doorPivot.userData.opened = true;
                    this.swingDoor(doorPivot);
                }

                if (doorPivot?.userData?.slide) this.sound.playSlideGate?.(); else this.sound.playDoorOpen(); // the lift's gate is of iron
                this.currentRoomNum++;
                this.updateHUD();

                const nextOrigin = currentOrigin.clone().add(new THREE.Vector3(0, 0, -currentLength));
                if (!fromNetwork) {
                    this.multiplayer.broadcast({
                        type: 'doorOpened',
                        newRoomNum: this.currentRoomNum,
                        nextOriginZ: nextOrigin.z
                    });
                }

                if (this.currentRoomNum > this.lastRoom) {
                    this.triggerVictory();
                    return;
                }
                this.enterRoom(this.currentRoomNum, this.multiplayer.leaderIsIn(this.currentRoomNum));
                this.saveRunSnapshot();
            }

            syncDoorAdvance(newRoomNum, nextOriginZ) {
                if (this.currentRoomData && this.currentRoomData.mainDoorPivot) {
                    if (!this.currentRoomData.mainDoorPivot.userData.opened) this.swingDoor(this.currentRoomData.mainDoorPivot);
                    this.currentRoomData.mainDoorPivot.userData.opened = true;
                    if (this.currentRoomData.errands) this.openErrandExit(this.currentRoomData.errands); // for everyone
                    this.raiseGate(this.currentRoomData);
                }
                if (this.currentRoomData?.mainDoorPivot?.userData?.slide) this.sound.playSlideGate?.(); else this.sound.playDoorOpen();
                // The door stays open, so you can follow in your own time and stay hidden for as long as you like.
                // Only a door that slams shut behind the party brings everyone along at once.
                const together = newRoomNum > this.lastRoom || this.hotel[newRoomNum].sealed;
                if (together) {
                    this.forgetCloset();
                }
                this.currentRoomNum = newRoomNum;
                this.updateHUD();
                if (this.currentRoomNum > this.lastRoom) {
                    this.triggerVictory();
                    return;
                }
                this.showBanner(`👥 Teammate opened Door ${this.doorNo(newRoomNum)}!`); // first, so a monster's warning replaces it
                this.enterRoom(this.currentRoomNum, this.multiplayer.leaderIsIn(this.currentRoomNum));
                // Noclip skips the walls that would otherwise carry a player into the new room.
                if (this.noclip && together && this.playerPos.z > nextOriginZ) this.playerPos.set(0, 1.7, nextOriginZ - 0.55);
                this.saveRunSnapshot();
            }

            /*******************************************************************
             * 8. SCULPTED 3D ENTITIES & CO-OP SYNCED AI
             *******************************************************************/






















            /*******************************************************************
             * 9. PLAYER ACTIONS, ADMIN & CLEAN FILE DOWNLOADER
             *******************************************************************/
            /** Getting your breath back: walking, faster while standing still, and just as well in a wardrobe or bent over a lock. */
            catchBreath(dt, moving = false) {
                this.staminaRegenDelay = Math.max(0, this.staminaRegenDelay - dt);
                if (this.staminaRegenDelay > 0) return;
                this.stamina = Math.min(100, this.stamina + (moving ? 13 : 24) * dt);
                if (this.exhausted && this.stamina >= 30) this.exhausted = false;
            }

            toggleCrouch() {
                if (this.isHiding) return;
                this.isCrouching = !this.isCrouching;
                this.updateHUD();
            }

            triggerInteraction() {
                if (this.rolled) return; // nothing to reach from inside the carpet
                if (this.tearDrip()) return;
                if (this.isHiding) { this.toggleClosetHide(); return; }
                if (this.lockView) { if (this.lockView.kind === 'levers') this.lockKey('KeyE'); else this.closeLockView(); return; }
                if (this.activeInteractable) this.activeInteractable.onInteract(this.activeInteractable);
                else this.dropErrand(); // E away from everything puts down what you carry
            }

            damagePlayer(amount, entityName, advice) {
                if (!this.isAlive || this.godmode || (this.mercy > 0 && entityName !== 'Admin')) return;
                if (entityName !== 'Admin') amount = this.scaledDamage(amount);
                this.hp = Math.max(0, this.hp - amount);
                this.unhurtDoors = 0;
                this.hurtPulse = Math.min(1, Math.max(this.hurtPulse || 0, amount >= 10 ? 1 : 0.35));
                this.updateHUD();
                if (this.hp > 0 && this.hp < 30) this.maybeShowHint('lowHealth');

                const vig = document.getElementById('vignette-layer');
                vig.classList.add('damage-pulse');
                setTimeout(() => vig.classList.remove('damage-pulse'), 350);

                if (this.hp <= 0) {
                    this.isAlive = false;
                    if (this.lockView?.kind === 'levers') { this.lockView = null; document.getElementById('lock-help').classList.add('hidden'); }
                    this.forgetDrip?.();
                    this.endMiscount(); // nobody lies on the floor in the dark
                    this.fell = true;
                    this.forgetSavedRun();
                    const { roomNum } = this.roomOfPlayer(); // a friend may have opened the next door already, or you were on your way back
                    const end = {
                        title: 'Room not vacated',
                        killer: entityName,
                        cause: `${entityName}, behind Door ${this.doorNo(roomNum)}${this.atHour(roomNum)}`,
                        tip: advice,
                    };
                    if (this.fallDown(end)) return; // the party may still help you up
                    if (document.pointerLockElement) document.exitPointerLock();
                    // Let the jumpscare be seen first. A revive or a new run in that moment cancels the end screen.
                    if (this.jumpscare) setTimeout(() => { if (!this.isAlive && this.currentRoomNum <= this.lastRoom) this.showRunEndModal(end); }, this.jumpscare.seconds * 1000);
                    else this.showRunEndModal(end);
                }
            }

            forgetSavedRun() {
                // A copy of this very run goes too: one is written when the party is lost for a moment.
                if (!this.ownsAutosave() && loadSavedRun()?.runId !== this.runId) return;
                clearRunData();
                this.savedRun = null;
                this.updateStartButton();
            }

            triggerVictory() {
                this.isAlive = false;
                this.noteEscape();
                this.settlement = this.settleRun(true); // before the walk into the morning, which may be cut short
                this.clearDown(); // the way out takes everyone along, also those who lie on the floor
                document.getElementById('death-modal').classList.add('hidden');
                this.forgetSavedRun();
                const seed = this.sessionSeed;
                const { words, ending } = floorRecord(seed);
                const { lift } = this.currentRoomData;
                const white = document.getElementById('ride-white');
                if (ending === 'clockout' && white) { white.style.transition = 'opacity 2.6s'; white.style.opacity = '1'; } // out into the morning
                const goesOut = lift ? RIDE_SECONDS : this.leaveByDoor(); // seconds until you are in the open: up with the coal cage, or through the revolving door
                if (lift) this.startRide(lift);
                setTimeout(() => { // that comes first
                    if (this.isAlive || this.sessionSeed !== seed) return; // another run has begun meanwhile
                    this.ride = null;
                    this.viewmodel.root.visible = true;
                    const checkOut = () => {
                        if (white) white.style.transition = '';
                        if (!this.dawn) white?.style.setProperty('opacity', '0');
                        if (document.pointerLockElement) document.exitPointerLock();
                        this.showRunEndModal({
                            title: words.out,
                            cause: `${words.by}, with ${this.gold} gold${this.race ? `, in ${clockText(this.race.spent)}` : ''}`,
                            tip: words.tip,
                            escaped: true,
                        });
                    };
                    if (!goesOut || !this.startDawn(checkOut)) checkOut();
                }, goesOut ? goesOut * 1000 + 150 : ending === 'clockout' ? 3200 : 1100);
            }



            /** Which floor this run is on, and the number that stands on a door of it. */
            get floorNow() { return floorOfRun(this.sessionSeed); }
            get lastRoom() { return lastRoomOf(this.sessionSeed); }
            doorNo(room) { return doorName(room, this.sessionSeed); }
            /** What a floor needs beyond the hotel's own rooms is loaded when somebody wants to go there. */
            loadFloor(level) {
                if (level === 1) return this.modelsReady;
                this.floors ??= new Map(); // number → { ready, loaded, missing, triedAt }
                if (this.floors.has(level)) return this.floors.get(level).ready;
                const floor = { loaded: false, missing: false, triedAt: 0 };
                floor.ready = Promise.all([this.modelsReady, loadHotelModels(level), loadMonsterModels(level)]).then(([, rooms, creatures]) => {
                    floor.loaded = true; // whatever has not come is built from the simple props
                    floor.missing = !(rooms && creatures);
                    floor.triedAt = performance.now();
                    if (floor.missing) this.showBanner(`Not everything of ${FLOORS[level].name} has arrived. Check your connection; the next run there asks for it again.`, 7000);
                    this.refreshRestartButton();
                    this.warmup.restart();
                    if (level === 2) Object.keys(DEPTHS).flatMap((depth) => [() => wallpaperOf(depth), () => groundOf(depth), () => wallpaperOf(depth, true)]).forEach((draw, i) => setTimeout(draw, 40 + i * 60));
                });
                this.floors.set(level, floor);
                this.refreshRestartButton(); // a second press would send everybody back to the start
                return floor.ready;
            }
            /** Whether a floor is here. What did not arrive is asked for again when the next run starts, but at most once a minute, so that nobody waits for ever. */
            floorIsReady(level) {
                if (level === 1) return Boolean(this.modelsLoaded);
                const floor = this.floors?.get(level);
                if (floor?.loaded && floor.missing && performance.now() - floor.triedAt > 60_000) { this.floors.delete(level); return false; }
                return Boolean(floor?.loaded);
            }
            /** Whether a run with this seed has to wait for its floor. If so, `go` is called as soon as it is here. */
            waitsForFloor(seed, go) {
                const level = floorOfRun(seed);
                if (level === 1 || (this.floors?.get(level)?.loaded && seed === this.sessionSeed) || this.floorIsReady(level)) return false; // whoever comes back into the same building waits for nothing
                this.showBanner(FLOORS[level].words.loading, 6000);
                const ticket = this.waitingStart = {};
                this.loadFloor(level).then(() => { if (this.waitingStart === ticket) go(); }); // unless something else has been started meanwhile
                return true;
            }

            legacyRoomPlan(roomNum) {
                return window.LegacyRoomGeneration.createRoomPlan(roomNum, this.sessionSeed);
            }

            nextEntityId(type) {
                return `entity-${type}-${this.nextLegacyEntityId++}`;
            }

            /**
             * Moves this player to a room. In a party the others stay where they are, unless the caller tells them too.
             * `together` means the leader is coming along, so the leader's game picks the monsters.
             */
            warpToRoom(roomNum, fromNetwork = false, together = false) {
                const target = Math.trunc(Number(roomNum));
                if (!Number.isInteger(target) || target < 0 || target > this.lastRoom) return false;
                this.assisted = true;
                if (!fromNetwork && this.multiplayer.mode === 'client' && !this.multiplayer.party) return false; // the old peer-to-peer mode follows its host
                this.clearAllEntities();
                this.entityHazard = null;
                if (target < this.lastEntityRoom) this.lastEntityRoom = -10; // going back must not switch encounters off
                if (this.arrival) this.sound.stopArrival();
                this.arrival = null;
                this.closeHotel();
                this.firstOpenRoom = target;
                this.currentRoomNum = target;
                this.updateHUD();
                if (!fromNetwork && !this.multiplayer.party) this.multiplayer.broadcast({ type: 'warp', room: target }); // before any monster it spawns
                this.multiplayer.movedTogether = together;
                this.enterRoom(target);
                this.multiplayer.movedTogether = false;
                this.playerPos.set(this.hotel[target].entranceX, 1.7, this.hotel[target].originZ - 2.2);
                // Arrive facing the exit door, out of any wardrobe and without effects from the room left behind.
                this.yaw = 0;
                this.pitch = 0;
                this.slowTimer = 0;
                this.forgetCloset();
                this.dropCarried();
                this.saveRunSnapshot();
                if (this.multiplayer.party) this.tellPuzzle('ask'); // whoever is here already says what has been done
                return true;
            }

            removeLegacyEntity(query) {
                const asked = String(query ?? '').trim().toLowerCase();
                const type = { clatter: 'rush', stoker: 'figure' }[asked] ?? asked; // the names they have in the Cellars
                if (type === 'all') {
                    this.dismissConcierge();
                    this.hotelRooms?.forEach((room) => this.sendRunnerFlat?.(room.runner));
                    this.clearAllEntities();
                    this.entityHazard = null;
                    return 'All active encounters cleared.';
                }
                const entities = [
                    ['rush', this.rushEntity?.isAmbush ? null : this.rushEntity], ['ambush', this.rushEntity?.isAmbush ? this.rushEntity : null],
                    ['screech', this.screechEntity], ['eyes', this.eyesEntity],
                    ['figure', this.figureEntity], ['seek', this.seekEntity], ['chaser', this.seekEntity], ['gloam', this.gloamEntity],
                    ['livery', this.liveryEntity], ['porter', this.porterEntity], ['linen', this.linenEntity], ['sitter', this.sitterEntity], ['concierge', this.conciergeEntity],
                    ['drizzle', this.drizzleEntity], ['wakeup', this.wakeupEntity], ['auditor', this.auditorEntity], ['runner', this.runnerEntity],
                ];
                const match = entities.find(([name, entity]) => entity && (name === type || entity.id?.toLowerCase() === type));
                if (!match) return `Nobody called ${asked} is about.`;
                if (match[1] === this.seekEntity) this.forgetKeyRing();
                if (match[0] === 'concierge') this.dismissConcierge();
                else if (['porter', 'linen', 'sitter'].includes(match[0])) this.clearGuest(match[0]);
                else if (match[0] === 'drizzle') this.clearDrizzle();
                else if (match[0] === 'wakeup') this.clearWakeup();
                else if (match[0] === 'auditor') this.clearAuditor();
                else if (match[0] === 'runner') this.sendRunnerFlat(match[1]); // the carpet stays: it lies down
                else this.disposeEntityMesh(match[1].mesh);
                for (const slot of Object.keys(this)) if (this[slot] === match[1]) this[slot] = null;
                this.entityHazard = null;
                if (match[0] === 'screech') document.getElementById('screech-indicator').classList.add('hidden');
                this.updateHUD();
                return `Removed ${asked in { clatter: 1, stoker: 1 } ? asked : match[0]}.`;
            }

            updateStats(frameDelta) {
                if (this.statsElement.hidden) return;
                this.statsFrames++;
                this.statsElapsed += frameDelta;
                if (this.statsElapsed < 0.5) return;
                const fps = Math.round(this.statsFrames / Math.max(this.statsElapsed, 0.001));
                const { calls, triangles } = this.renderer.info.render;
                this.statsElement.textContent = `FPS ${fps}  /  CALLS ${calls}  /  TRIANGLES ${triangles.toLocaleString()}  /  ROOM ${this.doorNo(this.currentRoomNum)}`;
                this.statsFrames = 0;
                this.statsElapsed = 0;
            }


            getCleanSourceHTML() {
                const clone = document.documentElement.cloneNode(true);
                clone.querySelectorAll('head style').forEach(styleEl => {
                    if (styleEl.id !== 'hotel-styles') styleEl.remove();
                });
                const showIds = ['title-modal'];
                const hideIds = [
                    'hud-layer', 'death-modal', 'vscode-modal', 'admin-panel', 'coop-modal',
                    'closet-overlay', 'interact-prompt', 'screech-indicator',
                    'library-hud', 'crouch-badge', 'speed-badge', 'coop-hud-list', 'coop-room-badge', 'btn-disconnect-coop'
                ];
                showIds.forEach(id => clone.querySelector('#' + id)?.classList.remove('hidden'));
                hideIds.forEach(id => clone.querySelector('#' + id)?.classList.add('hidden'));

                ['inventory-bar', 'chat-feed', 'coop-hud-list'].forEach(id => {
                    const el = clone.querySelector('#' + id);
                    if (el) el.innerHTML = '';
                });
                ['export-status-start', 'export-status-modal'].forEach(id => {
                    const el = clone.querySelector('#' + id);
                    if (el) el.textContent = '';
                });
                const gameCanvas = clone.querySelector('#game-canvas');
                if (gameCanvas) { gameCanvas.removeAttribute('width'); gameCanvas.removeAttribute('height'); gameCanvas.removeAttribute('style'); }
                const vignette = clone.querySelector('#vignette-layer');
                if (vignette) vignette.className = '';
                const banner = clone.querySelector('#event-banner');
                if (banner) banner.style.opacity = '0';

                return '<!DOCTYPE html>\n' + clone.outerHTML;
            }

            downloadGameFile(statusElementId) {
                try {
                    const fullHtml = this.getCleanSourceHTML();
                    const blob = new Blob([fullHtml], { type: 'text/html;charset=utf-8' });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = 'index.html';
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                    setTimeout(() => URL.revokeObjectURL(url), 1500);

                    const msg = '✅ Saved index.html! Ready to upload to GitHub or open in Codespaces.';
                    if (statusElementId) document.getElementById(statusElementId).textContent = msg;
                    if (this.isAlive) this.showBanner(msg);
                } catch (err) {
                    const errMsg = '⚠️ Direct download blocked—use "Copy Full Code" instead!';
                    if (statusElementId) document.getElementById(statusElementId).textContent = errMsg;
                    if (this.isAlive) this.showBanner(errMsg);
                }
            }

            copyGameSource(statusElementId) {
                try {
                    const fullHtml = this.getCleanSourceHTML();
                    const ta = document.createElement('textarea');
                    ta.value = fullHtml;
                    ta.style.position = 'fixed'; ta.style.opacity = '0';
                    document.body.appendChild(ta);
                    ta.focus(); ta.select();
                    const ok = document.execCommand('copy');
                    document.body.removeChild(ta);
                    const msg = ok ? '📋 Copied! Paste into index.html in GitHub Codespaces or VS Code.' : '⚠️ Copy blocked—select from code editor.';
                    if (statusElementId) document.getElementById(statusElementId).textContent = msg;
                    if (this.isAlive) this.showBanner(msg);
                } catch (err) {
                    if (statusElementId) document.getElementById(statusElementId).textContent = '⚠️ Copy failed—please copy from code editor.';
                }
            }

            /*******************************************************************
             * 10. MAIN RENDER & GAMEPLAY LOOP
             *******************************************************************/
            animate() {
                requestAnimationFrame(() => this.animate());
                const frameDelta = this.clock.getDelta();
                const dt = Math.min(frameDelta, 0.1) * this.timeScale;
                const elapsed = this.clock.elapsedTime;
                this.lastFrameDt = Math.min(frameDelta, 0.1);
                this.hurtPulse = Math.max(0, (this.hurtPulse || 0) - this.lastFrameDt * 2.4);
                this.autosaveElapsed += frameDelta;
                this.autoSaveRun();
                this.updateStats(frameDelta);
                this.watchFrameRate(frameDelta);
                if (!this.ride && !this.dawn) this.updateRace(frameDelta);

                if (this.ride) {
                    this.multiplayer.tellState(); // whoever joins now has to wait for the next run
                    this.updateRide(this.lastFrameDt);
                    this.sound.updateVoices([]);
                    this.renderFrame();
                    return;
                }
                if (this.dawn) {
                    this.multiplayer.tellState(); // the others have to know that you are out
                    this.updateDawn(this.lastFrameDt, elapsed);
                    this.sound.updateVoices([]);
                    this.renderFrame();
                    return;
                }
                if (!this.isAlive || !this.currentRoomData || this.isMenuPaused()) {
                    // The rest of the party keeps playing: keep their avatars moving and let them see who is down.
                    if (this.multiplayer.party && this.currentRoomData) { this.multiplayer.update(dt, elapsed); this.updateKeyRing(dt); this.updateErrands(dt); this.updateConcierge(dt); this.updateBoard(dt); this.updatePowerHouse(dt); this.updateCover(dt, elapsed); this.updateHunter(dt); this.updateLeavingEntities(dt); this.stepVisits?.(dt); } // none of them waits for whoever is down, not the lift of the last room nor its hunter either
                    this.halt(); // nobody walks on behind a menu
                    this.updateDown(this.lastFrameDt);
                    this.sound.updateVoices([]);
                    this.renderFrame();
                    return;
                }

                this.signUp = Math.max(0, this.signUp - dt);
                this.signRest = Math.max(0, this.signRest - dt);
                this.shaky = Math.max(0, this.shaky - dt);
                if (this.coffee > 0) {
                    this.coffee -= dt;
                    if (this.coffee <= 0) { this.shaky = COFFEE.shaky; this.showBanner('The coffee wears off, and your hands begin to shake.', 2600); }
                }
                if (this.shaky > 0) this.screenShake = Math.max(this.screenShake, 0.012);
                if (this.speedBoostTimer > 0) {
                    this.speedBoostTimer -= dt;
                    if (this.speedBoostTimer <= 0) this.updateHUD();
                }

                // The storm outside: loud in the courtyard, dull behind the windows
                const flash = updateWeather(elapsed);
                const outside = this.currentRoomData.roomType === 'courtyard';
                if (flash > 0.9 && !this.thundered && this.floorNow === 1 && !this.onLine) this.sound.playThunder(outside ? 1 : 0.34); // down in the Cellars nobody hears it, and on the telephone it would sound like a call from the Courtyard
                this.thundered = flash > 0.9 || (this.thundered && flash > 0);
                if (outside) this.lights.moon.intensity = 0.85 + flash * 1.4;

                // Ambient particles
                if (this.settings.dust && this.dustPoints) {
                    const posAttr = this.dustPoints.geometry.attributes.position;
                    for (let i = 0; i < posAttr.count; i++) {
                        let y = posAttr.getY(i) - 0.14 * dt;
                        if (y < 0.05) y = 4.6;
                        posAttr.setY(i, y);
                    }
                    posAttr.needsUpdate = true;
                    this.dustPoints.position.set(this.playerPos.x, 0, this.playerPos.z);
                    updateDustField(this.dustPoints, elapsed, this.renderer, this.camera);
                }

                // Movement & Hide
                if (this.isHiding || this.hideView || this.seat || this.lockView) this.catchBreath(dt);
                if (!this.isHiding && !this.hideView && !this.seat && !this.lockView && !this.miscount && !(this.arrival && !this.arrival.over)) {
                    let strafe = (this.moveState.right ? 1 : 0) - (this.moveState.left ? 1 : 0);
                    let forward = (this.moveState.forward ? 1 : 0) - (this.moveState.backward ? 1 : 0);
                    const isMoving = strafe !== 0 || forward !== 0;

                    // Sprinting spends stamina. Running dry forces a short exhausted jog until it recovers.
                    if (this.roomOfPlayer().roomType === 'seek') { this.stamina = 100; this.exhausted = false; } // in the Long Way Round nobody runs out of breath
                    const wantsSprint = this.isSprinting && isMoving && !this.isCrouching && forward >= 0;
                    const sprinting = wantsSprint && !this.exhausted && this.stamina > 0;
                    if (sprinting) {
                        this.stamina = Math.max(0, this.stamina - (this.coffee > 0 || this.difficulty.rules?.includes('running_shoes') ? 0 : this.speedBoostTimer > 0 ? 11 : 20) * (this.seekEntity ? CHASE_STAMINA : 1) * dt);
                        this.staminaRegenDelay = 0.8;
                        if (this.stamina <= 0) {
                            this.exhausted = true;
                            this.showBanner('😮‍💨 Out of breath! Catch your breath before sprinting again.', 2200);
                            this.maybeShowHint('stamina');
                        }
                    } else {
                        this.catchBreath(dt, isMoving);
                    }
                    this.isActuallySprinting = sprinting;

                    let baseSpeed = this.isCrouching ? 3.25 : (sprinting ? 8.8 : (this.exhausted ? 5.0 : 6.25));
                    if (this.speedBoostTimer > 0) baseSpeed *= 1.45;
                    if (this.slowTimer > 0) {
                        this.slowTimer -= dt;
                        baseSpeed *= 0.5;
                    }

                    let wantX = 0;
                    let wantZ = 0;
                    if (isMoving) {
                        const length = Math.hypot(strafe, forward);
                        strafe /= length;
                        forward /= length;
                        const sin = Math.sin(this.yaw);
                        const cos = Math.cos(this.yaw);
                        wantX = (-sin * forward + cos * strafe) * baseSpeed;
                        wantZ = (-cos * forward - sin * strafe) * baseSpeed;
                    }
                    this.stepCycle(dt, isMoving, this.walk(wantX, wantZ, dt), baseSpeed, sprinting);

                    if (!this.noclip) {
                        const open = this.openRooms();
                        keepInside(this.playerPos, this.lastZ ?? this.playerPos.z, open, this.lastZ === undefined ? null : this.lastX);
                        this.activeRooms.forEach((room) => this.resolveFurnitureCollisions(room));
                    }
                } else {
                    this.halt();
                    this.isActuallySprinting = false;
                }
                this.lastZ = this.playerPos.z;
                this.lastX = this.playerPos.x;
                this.pushDoor();
                this.updateHotelView();
                this.prepareNextRoom();

                // Camera + Shake
                this.screenShake = Math.max(0, this.screenShake - dt * 0.9);
                const { x: shakeX, y: shakeY } = tremor(elapsed, this.screenShake);
                // Smooth crouch height, sprint FOV kick and a slight lean when strafing.
                const targetHeight = this.isCrouching ? 1.05 : 1.72;
                const eyes = (this.eyeSpring ??= {});
                this.camHeight = settle(eyes, this.camHeight, targetHeight, dt, eyes.rising ? 8 : 14); // getting up off the floor takes longer
                if (Math.abs(targetHeight - this.camHeight) < 0.03) eyes.rising = false;
                const strafeInput = (this.moveState.right ? 1 : 0) - (this.moveState.left ? 1 : 0);
                const busy = this.isHiding || Boolean(this.lockView) || Boolean(this.arrival && !this.arrival.over); // hands and eyes are elsewhere
                const pace = Math.hypot(this.playerPos.x - (this.feelFrom?.x ?? this.playerPos.x), this.playerPos.z - (this.feelFrom?.z ?? this.playerPos.z)) / Math.max(dt, 0.001);
                this.feelFrom = { x: this.playerPos.x, z: this.playerPos.z };
                const sway = stepFeel(this.feel ??= createFeel(), dt, {
                    phase: this.walkBobTimer, speed: busy || pace > 25 ? 0 : pace, strafe: busy ? 0 : strafeInput, crouching: this.isCrouching,
                    yaw: this.yaw, pitch: this.pitch, time: elapsed, bob: this.settings.headBob && !busy,
                    hurt: Math.max(this.exhausted ? 0.8 : 0, Math.min(1, Math.max(0, (45 - this.hp) / 35))),
                });
                this.camera.position.set(this.playerPos.x + shakeX + Math.cos(this.yaw) * sway.x, this.camHeight + sway.y + shakeY, this.playerPos.z - Math.sin(this.yaw) * sway.x);
                if (this.updateArrival(dt) || this.updateHideView(dt) || this.updateSeat(dt) || this.updateLockView(dt)) { this.camera.position.x += shakeX; this.camera.position.y += shakeY; }
                this.updatePuzzles(dt);
                this.updateHelping(dt);
                this.updateLostProperty(dt);

                const lookDir = new THREE.Vector3(-Math.sin(this.yaw) * Math.cos(this.pitch), Math.sin(this.pitch), -Math.cos(this.yaw) * Math.cos(this.pitch)).normalize();
                this.camera.lookAt(this.camera.position.clone().add(lookDir));
                this.camera.rotateZ(sway.roll);
                const targetFov = this.settings.fov + (this.isActuallySprinting && !this.isHiding ? 6 : 0) + (this.speedBoostTimer > 0 ? 2 : 0);
                if (targetFov !== this.camFov) {
                    this.camFov = settle((this.lensSpring ??= {}), this.camFov, targetFov, dt, 11);
                    this.camera.fov = this.camFov;
                    this.camera.updateProjectionMatrix();
                }
                this.updateStaminaHUD();
                // Badly hurt or out of breath: you hear yourself.
                this.nextBreath = (this.nextBreath ?? 0) - dt;
                if ((this.hp < 35 || this.exhausted) && this.nextBreath <= 0) { this.nextBreath = this.exhausted ? 1.1 : 2.3; this.sound.playBreath(this.exhausted ? 1 : 0.7); }

                // 3D Viewmodel & Lights
                const equipped = this.inventory[this.selectedSlot];
                this.activeRooms.flatMap((room) => room.roomLights ?? []).forEach((entry, index) => {
                    const base = entry.baseIntensity ?? entry.light.intensity;
                    entry.baseIntensity = base;
                    entry.light.intensity = base * (entry.dim ?? 1) * (0.92 + Math.sin(elapsed * 37 + index) * 0.05 + (Math.random() < 0.015 ? -0.35 : 0));
                    const level = Math.max(0, entry.light.intensity / base);
                    if (entry.halo) entry.halo.material.opacity = entry.halo.userData.baseOpacity * Math.min(1.2, level);
                    if (entry.shaft) entry.shaft.material.opacity = entry.shaft.userData.baseOpacity * Math.min(1.2, level);
                });
                this.activeRooms.forEach((room) => room.tickers?.forEach((prop) => prop.userData.tick?.(elapsed)));
                const lampOn = this.itemLightOn && !(equipped?.id === 'lighter' && this.lighterWet > 0); // a wet lighter does not burn
                this.viewmodel.update(equipped, lampOn, busy, elapsed, dt, sway);

                this.playerPointLight.intensity = 0;
                this.playerSpotLight.intensity = 0;
                if (equipped && lampOn && equipped.charges > 0 && !this.isHiding) {
                    // Low fuel makes the flame stutter, so running dry is telegraphed instead of sudden.
                    const lowFuel = equipped.charges < 15 ? 0.55 + 0.45 * Math.abs(Math.sin(elapsed * 17)) * (Math.random() < 0.85 ? 1 : 0.2) : 1;
                    const burns = this.difficulty.rules?.includes('night_light') ? 0 : dt;
                    if (equipped.id === 'lighter') {
                        this.playerPointLight.intensity = (2.1 + Math.sin(elapsed * 22) * 0.2) * lowFuel;
                        this.playerPointLight.distance = 11;
                        this.playerPointLight.position.copy(this.camera.position).add(lookDir.clone().multiplyScalar(0.45));
                        equipped.charges = Math.max(0, equipped.charges - burns * 0.4);
                    } else if (equipped.id === 'flashlight') {
                        this.playerSpotLight.intensity = 3.1 * lowFuel;
                        this.playerSpotLight.position.copy(this.camera.position);
                        this.playerSpotTarget.position.copy(this.camera.position).add(lookDir.clone().multiplyScalar(12));
                        equipped.charges = Math.max(0, equipped.charges - burns * 0.7);
                    }
                    if (!['lighter', 'flashlight'].includes(equipped.id)) { /* lockpicks and the like have no battery */ }
                    else if (equipped.charges < 20 && equipped.charges > 0 && !this.lowFuelWarned.has(equipped.id)) {
                        this.lowFuelWarned.add(equipped.id);
                        this.showBanner(`🪫 Your ${equipped.name} is running low. Search dressers for fresh batteries.`);
                        this.maybeShowHint('lowFuel');
                    } else if (equipped.charges <= 0 && !this.lowFuelWarned.has(`${equipped.id}-out`)) {
                        this.lowFuelWarned.add(`${equipped.id}-out`);
                        this.showBanner(`🌑 Your ${equipped.name} is out of power. Find batteries in a dresser.`);
                    } else if (equipped.charges >= 20) {
                        this.lowFuelWarned.delete(equipped.id);
                        this.lowFuelWarned.delete(`${equipped.id}-out`);
                    }
                }

                // Proximity Interactables
                const closest = this.seat && !this.seat.leaving ? this.seat.item : this.hideView || this.seat || this.lockView || this.miscount || this.rolled || (this.arrival && !this.arrival.over) ? null : chooseTarget(this.camera.position, lookDir, [...this.interactables, ...this.fallenTeammates()]) ?? this.putDownPrompt();
                this.activeInteractable = closest;
                const promptEl = document.getElementById('interact-prompt');
                if (this.hideView) {
                    this.showRentPrompt(promptEl);
                } else {
                    const asks = Boolean(closest) && !this.lockView;
                    // Written only when something changes: a write on every frame made the page's style script go over the whole page every frame.
                    if (promptEl.classList.contains('hidden') === asks) promptEl.classList.toggle('hidden', !asks);
                    if (asks) {
                        const title = document.getElementById('interact-title'), desc = document.getElementById('interact-desc');
                        if (title.textContent !== closest.title) title.textContent = closest.title;
                        if (desc.textContent !== closest.desc) desc.textContent = closest.desc;
                    }
                }

                this.cullRooms();
                this.updateCloseUps(dt);
                this.updateGlass(dt);
                this.playRingMusic(); // the chase ends with the ring, not with the room
                this.sound.updateMusic();
                const standsIn = this.roomOfPlayer();
                const here = standsIn.roomType;
                if (standsIn !== this.heardRoom) { this.heardRoom = standsIn; if (this.airElsewhere) { this.setAir(standsIn); this.airElsewhere = standsIn !== this.currentRoomData; } this.sound.setRoomMood(standsIn.depth && !SPECIAL_ROOMS[here] ? standsIn.depth : here); this.sound.floor = floorUnder(standsIn); }
                this.sound.updateRoomSounds(soundsOf(standsIn), Boolean(standsIn.depth));
                this.sound.updateStorm?.(stormAround(this, standsIn)); // rain and wind in the courtyard and at the windows

                // Update Co-Op Multiplayer Avatars & Entities
                this.multiplayer.update(dt, elapsed);
                this.updateEntities(dt, elapsed, lookDir);
                this.updateFrights(dt, flash, lookDir);
                this.noteResidents();
                // The haze opens while Rush or Ambush is about, so that you see him come down the halls.
                const haze = (this.haze ?? this.scene.fog.density) * (this.rushEntity ? 0.42 : this.liveryEntity ? 0.6 : 1);
                this.scene.fog.density = approach(this.scene.fog.density, haze, dt, 2.5);
                this.sound.updateVoices(voicesOf(this));
                this.renderFrame();
            }

            /** Pushes the player (a circle on the floor plane) out of furniture footprints so they slide along it. */
            resolveFurnitureCollisions(room) {
                if (!room?.colliders?.length) return;
                const radius = 0.38;
                const p = this.playerPos;
                for (const box of room.colliders) {
                    const nx = Math.max(box.minX, Math.min(p.x, box.maxX));
                    const nz = Math.max(box.minZ, Math.min(p.z, box.maxZ));
                    let dx = p.x - nx;
                    let dz = p.z - nz;
                    const distSq = dx * dx + dz * dz;
                    if (distSq >= radius * radius) continue;
                    if (distSq > 1e-8) {
                        const dist = Math.sqrt(distSq);
                        p.x += (dx / dist) * (radius - dist);
                        p.z += (dz / dist) * (radius - dist);
                    } else {
                        // Centre is inside the box: leave through the nearest face.
                        const left = p.x - box.minX, right = box.maxX - p.x, back = p.z - box.minZ, front = box.maxZ - p.z;
                        const min = Math.min(left, right, back, front);
                        if (min === left) p.x = box.minX - radius;
                        else if (min === right) p.x = box.maxX + radius;
                        else if (min === back) p.z = box.minZ - radius;
                        else p.z = box.maxZ + radius;
                    }
                }
            }

            updateStaminaHUD() {
                if (!this.staminaBar) {
                    this.staminaBar = document.getElementById('stamina-bar');
                    this.staminaTrack = document.getElementById('stamina-track');
                }
                if (!this.staminaBar) return;
                this.staminaBar.style.width = `${Math.max(0, Math.min(100, this.stamina)).toFixed(1)}%`;
                this.staminaBar.classList.toggle('exhausted', this.exhausted);
                this.updateFuelMeters();
                // Fade the bar away while full so the HUD stays quiet.
                if (this.staminaTrack) this.staminaTrack.style.opacity = this.stamina >= 99.5 && !this.exhausted ? '0' : '1';
            }

            /** 0..1 dread level: drives chromatic aberration, vignette pulse and desaturation in PostFX. */
            getFearLevel() {
                if (!this.isAlive) return 0;
                let fear = 0;
                const near = (mesh, range) => {
                    if (!mesh?.position) return 0;
                    return Math.max(0, 1 - mesh.position.distanceTo(this.playerPos) / range);
                };
                if (this.rushEntity && this.rushEntity.delayTimer <= 0) fear = Math.max(fear, 0.35 + near(this.rushEntity.mesh, 26) * 0.65);
                else if (this.rushEntity) fear = Math.max(fear, 0.3);
                if (this.seekEntity) fear = Math.max(fear, 0.45 + near(this.seekEntity.mesh, 20) * 0.55);
                if (this.figureEntity) fear = Math.max(fear, near(this.figureEntity.mesh, 11) * 0.8);
                if (this.screechEntity) fear = Math.max(fear, 0.3);
                if (this.eyesEntity) fear = Math.max(fear, 0.3);
                for (const guest of [this.porterEntity, this.linenEntity, this.sitterEntity]) if (guest) fear = Math.max(fear, 0.25 + near(guest.mesh, 14) * 0.55);
                if (this.gloamEntity) fear = Math.max(fear, 0.35 + Math.max(0, 1 - Math.abs(this.gloamEntity.front - this.playerPos.z) / 14) * 0.5);
                if (this.isHiding && this.lodger?.asks) fear = Math.max(fear, 0.4);
                return Math.min(1, fear);
            }

            renderFrame() {
                this.renderer.info.reset();
                this.updateJumpscare(this.lastFrameDt || 0.016);
                this.lights.casting = this.renderer.shadowMap.enabled;
                this.lights.update(this.camera.position, this.lastFrameDt || 0.016); // also says which shadow maps are drawn anew
                updateContactShadows(this.scene);
                if (!this.warmup.done) {
                    this.warmup.next(this.lastFrameDt < 0.03 ? 4 : 1); // more at once while the computer keeps up
                    this.playerSpotLight.shadow.autoUpdate = this.lights.slots[0].light.shadow.autoUpdate = true;
                }
                this.drawFrame();
                this.warmup.keep();
            }

            /** One of everything that is drawn during a run, for ShaderWarmup. */
            createShaderSamples() {
                const box = new THREE.BoxGeometry(1, 1, 1);
                const standard = (options) => new THREE.Mesh(box, new THREE.MeshStandardMaterial(options));
                const wall = ({ map, bumpMap }, bumpScale) => standard({ map, bumpMap, bumpScale });
                const books = new THREE.InstancedMesh(box, new THREE.MeshStandardMaterial(), 1);
                const points = new THREE.Points(box, new THREE.PointsMaterial({ size: 0.0001, transparent: true }));
                const caster = standard({ map: this.woodTex });
                caster.castShadow = true;
                const { props } = this;
                const samples = [
                    caster, books, points, standard({}), standard({ side: THREE.DoubleSide, transparent: true }),
                    wall(wallpaperOf('crimson'), 0.05), wall(carpetOf('crimson'), 0.04),
                    standard({ map: this.ceilingTex }), standard({ map: this.stoneTex }),
                    new THREE.Mesh(box, new THREE.MeshBasicMaterial()), new THREE.Mesh(box, new THREE.MeshBasicMaterial({ transparent: true, side: THREE.DoubleSide })), new THREE.Mesh(box, new THREE.MeshBasicMaterial({ map: this.woodTex, transparent: true })),
                    ...creatureSamples(), ...hotelModelSamples(), ...coverSamples(), ...errandSamples(), ...callSamples(), ...petalSamples(), ...shadeSamples(), ...drizzleSamples(), ...runnerSamples(),
                    // What would otherwise have its shader built the first time it is seen: a bath, a wet window, the rain in the yard, the torch.
                    waterSample(), createWindowRain([{ x: 0, z: 0 }]), rainSample(), ...heldSamples(),
                    TextureFactory.createNameplateSprite('Hotel', '#38bdf8'), createHalo(), createLightShaft(),
                    props.wardrobe(), props.dresser(0).group, props.dresser(1).group, props.dresser(2).group, props.chandelier(false), props.chandelier(true),
                    props.sconce(), props.painting(0), props.painting(1), props.painting(2), props.door('000').frame, props.entrance(), props.keyPickup(),
                    props.pottedPlant(), props.seatingSet(), props.floorLamp(), props.grandfatherClock(), props.consoleTable(), props.rug(1, 1),
                ];
                samples.forEach((sample) => sample.traverse((part) => { if (part.isRoomLight) part.intensity = 0; }));
                return samples;
            }

            drawFrame() {
                if (this.highQuality && this.postFX) {
                    try {
                        this.postFX.update({
                            dt: this.lastFrameDt || 0.016,
                            elapsed: this.clock.elapsedTime,
                            hpFraction: this.isAlive ? this.hp / 100 : 1,
                            fear: this.getFearLevel(),
                            hurt: this.hurtPulse || 0,
                        });
                        this.postFX.render();
                        return;
                    } catch (error) {
                        console.warn('Post-processing failed; switching to direct rendering.', error);
                        this.postFX.dispose();
                        this.postFX = null;
                        this.composer = null;
                        this.bloomPass = null;
                    }
                }
                this.renderer.render(this.scene, this.camera);
            }


        }

        // Install extracted entity methods immediately: this module is imported dynamically
        // after DOMContentLoaded, so waiting for that event would never install them.
        installLegacyEntityMethods(DoorsHotelGame);
        installCloseUps(DoorsHotelGame);
        installPuzzles(DoorsHotelGame);
        installErrands(DoorsHotelGame);
        installMotion(DoorsHotelGame);
        installTeamwork(DoorsHotelGame);
        installRegister(DoorsHotelGame);
        installShop(DoorsHotelGame);
        installNight(DoorsHotelGame);
        installArrival(DoorsHotelGame);
        installDawn(DoorsHotelGame);
        installCheckout(DoorsHotelGame);
        installRace(DoorsHotelGame);
        window.DoorsHotelGame = DoorsHotelGame;

        const initializeHotel = () => {
            const openModal = (id) => document.getElementById(id)?.classList.remove('hidden');
            const closeModal = (id) => document.getElementById(id)?.classList.add('hidden');

            document.getElementById('btn-start-game')?.addEventListener('click', async (event) => {
                const button = event.currentTarget;
                const status = document.getElementById('game-start-status');
                if (status) status.dataset.kind = 'error';
                if (!window.doorsGame) {
                    console.error('The 3D game engine is still unavailable.');
                    status.hidden = false;
                    status.textContent = 'The 3D engine did not finish loading. Check the browser console and refresh.';
                    return;
                }
                button.disabled = true;
                button.setAttribute('aria-busy', 'true');
                button.querySelector('span').textContent = 'Preparing the hotel…';
                status.hidden = true;
                try {
                    window.doorsGame.sound.init();
                    await window.doorsGame.modelsReady;
                    const { savedRun } = window.doorsGame;
                    const resumes = window.doorsGame.wouldResume();
                    const floor = resumes ? floorOfRun(savedRun.sessionSeed) : loadHouseRules().floor;
                    if (!window.doorsGame.floorIsReady(floor)) await window.doorsGame.loadFloor(floor);
                        if (window.doorsGame.multiplayer.party || window.doorsGame.isAlive || (window.doorsGame.accountMenu.party?.started && !window.doorsGame.accountMenu.party.finished)) return; // a party has begun meanwhile
                    if (!resumes || !window.doorsGame.resumeSavedRun()) window.doorsGame.startNewRun();
                    if (!window.doorsGame.currentRoomData || !window.doorsGame.isAlive) {
                        throw new Error('The first room did not finish generating.');
                    }
                    document.getElementById('title-modal').classList.add('hidden');
                    document.getElementById('title-modal').setAttribute('aria-hidden', 'true');
                    document.getElementById('hud-layer').classList.remove('hidden');
                    const lockRequest = window.doorsGame.canvas.requestPointerLock?.();
                    lockRequest?.catch?.(() => {});
                } catch (error) {
                    console.error('Could not start the hotel:', error);
                    window.doorsGame.isAlive = false;
                    document.getElementById('title-modal').classList.remove('hidden');
                    document.getElementById('title-modal').removeAttribute('aria-hidden');
                    document.getElementById('hud-layer').classList.add('hidden');
                    status.hidden = false;
                    status.textContent = `Could not start the hotel: ${error instanceof Error ? error.message : 'unknown startup error'}`;
                } finally {
                    button.disabled = false;
                    button.removeAttribute('aria-busy');
                    window.doorsGame?.updateStartButton();
                }
            });
            document.getElementById('btn-open-coop-start')?.addEventListener('click', () => {
                window.doorsGame?.sound?.init();
                window.doorsGame?.accountMenu?.open();
            });
            // Starting over throws the autosave away, so ask once before doing it.
            document.getElementById('btn-new-run')?.addEventListener('click', (event) => {
                const game = window.doorsGame;
                if (!game) return;
                const button = event.currentTarget;
                if (button.dataset.armed !== 'yes') {
                    button.dataset.armed = 'yes';
                    button.textContent = `Discard Door ${doorName(game.savedRun?.currentRoomNum ?? 0, game.savedRun?.sessionSeed)}? Click again`;
                    setTimeout(() => { button.dataset.armed = ''; game.updateStartButton(); }, 4000);
                    return;
                }
                button.dataset.armed = '';
                discardSavedRun(); // its gold goes to the bank, as at the end of every run
                game.savedRun = null;
                document.getElementById('btn-start-game').click();
            });
            document.getElementById('old-menu-options')?.addEventListener('click', () => window.doorsGame?.openOptions());
            document.getElementById('options-fullscreen')?.addEventListener('click', () => {
                if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
                else document.exitFullscreen?.();
            });
            for (const id of ['old-menu-account', 'old-menu-login']) document.getElementById(id)?.addEventListener('click', () => window.doorsGame?.accountMenu?.openAccount());

            try {
                if (typeof THREE === 'undefined') throw new Error('Three.js did not load');
                window.doorsGame = new DoorsHotelGame();
            } catch (error) {
                console.error('Unknown Hotel startup failed:', error);
                document.getElementById('title-modal')?.classList.remove('hidden');
                const message = `The 3D engine could not start: ${error instanceof Error ? error.message : 'WebGL initialization failed'}. Check WebGL support and the browser console.`;
                const status = document.getElementById('game-start-status');
                if (status) {
                    status.hidden = false;
                    status.dataset.kind = 'error';
                    status.textContent = message;
                }
                // Without the engine these buttons would silently do nothing; tell the player why instead.
                for (const id of ['btn-start-game', 'old-menu-options', 'old-menu-shop', 'btn-open-coop-start', 'old-menu-account', 'old-menu-login']) {
                    document.getElementById(id)?.addEventListener('click', () => {
                        if (status) { status.hidden = false; status.dataset.kind = 'error'; status.textContent = message; }
                    });
                }
            }
        };
        whenDomReady(document, initializeHotel);
