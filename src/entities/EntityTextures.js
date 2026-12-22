import * as THREE from 'three';

/** A lit keyhole in a smear of black wax: the walls watch you on the way to Seek. */
export function createSeekEyeTexture() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 128;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#08070b';
    ctx.beginPath();
    ctx.ellipse(128, 56, 58, 44, 0, 0, Math.PI * 2);
    ctx.fill();
    // Drips, longer toward the middle.
    for (const [x, length, width] of [[84, 70, 7], [100, 96, 9], [121, 112, 8], [142, 122, 10], [160, 90, 7], [174, 74, 6]]) {
        ctx.beginPath();
        ctx.moveTo(x - width, 56);
        ctx.quadraticCurveTo(x - width * 0.4, length * 0.8, x - width * 0.7, length);
        ctx.arc(x, length, width * 0.7, Math.PI, 0, true);
        ctx.quadraticCurveTo(x + width * 0.4, length * 0.8, x + width, 56);
        ctx.fill();
    }
    const keyhole = (grow) => {
        ctx.beginPath();
        ctx.arc(128, 42, 13 + grow, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(122 - grow, 48); ctx.lineTo(134 + grow, 48); ctx.lineTo(142 + grow, 84 + grow); ctx.lineTo(114 - grow, 84 + grow);
        ctx.fill();
    };
    ctx.fillStyle = '#b98a3c';
    keyhole(5);
    ctx.fillStyle = '#f4f9ff';
    keyhole(0);

    const tex = new THREE.CanvasTexture(c);
    tex.encoding = THREE.sRGBEncoding;
    return tex;
}