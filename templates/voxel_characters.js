/**
 * Procedural 3D Three.js Voxel Shoulder Characters & Soft Swirling Smoke Summon VFX.
 * Fully deterministic: drive `update(t, ...)` purely from timeline time `t` and a seeded PRNG (`mulberry32`).
 */
import * as THREE from './three.module.min.js';

function makeVoxelTexture(drawFn, w = 64, h = 64) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');
  drawFn(ctx, w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestFilter;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeFaceSet({ skin, brow, eye, hair, cheek }) {
  const makeState = (mouthMode, blink) => makeVoxelTexture((ctx) => {
    ctx.fillStyle = skin;
    ctx.fillRect(0, 0, 64, 64);
    ctx.fillStyle = 'rgba(0,0,0,0.06)';
    ctx.fillRect(0, 0, 64, 4);
    ctx.fillRect(0, 58, 64, 6);

    ctx.fillStyle = hair;
    ctx.fillRect(0, 0, 64, 14);
    ctx.fillRect(0, 14, 10, 8);
    ctx.fillRect(54, 14, 10, 8);

    ctx.fillStyle = brow;
    ctx.fillRect(11, 20, 14, 4);
    ctx.fillRect(39, 20, 14, 4);

    if (blink) {
      ctx.fillStyle = '#0F172A';
      ctx.fillRect(12, 31, 14, 4);
      ctx.fillRect(38, 31, 14, 4);
    } else {
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(11, 26, 15, 10);
      ctx.fillRect(38, 26, 15, 10);
      ctx.fillStyle = eye;
      ctx.fillRect(16, 27, 8, 9);
      ctx.fillRect(40, 27, 8, 9);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(17, 28, 3, 3);
      ctx.fillRect(41, 28, 3, 3);
    }

    ctx.fillStyle = cheek;
    ctx.fillRect(8, 39, 8, 5);
    ctx.fillRect(48, 39, 8, 5);

    if (mouthMode === 0) {
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(22, 46, 20, 6);
      ctx.fillStyle = '#0F172A';
      ctx.fillRect(22, 45, 20, 2);
    } else if (mouthMode === 1) {
      ctx.fillStyle = '#3B0A0A';
      ctx.fillRect(24, 45, 16, 9);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(26, 45, 12, 3);
      ctx.fillStyle = '#F87171';
      ctx.fillRect(27, 50, 10, 4);
    } else {
      ctx.fillStyle = '#3B0A0A';
      ctx.fillRect(21, 43, 22, 13);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(23, 43, 18, 4);
      ctx.fillStyle = '#F87171';
      ctx.fillRect(25, 51, 14, 5);
    }
  });

  return { idle: makeState(0, false), talk1: makeState(1, false), talk2: makeState(2, false), blink: makeState(0, true) };
}

function makeChestTexture(badgeMode, colors) {
  return makeVoxelTexture((ctx) => {
    ctx.fillStyle = colors.trimHex;
    ctx.fillRect(0, 0, 64, 64);
    ctx.fillStyle = colors.primaryHex;
    ctx.fillRect(6, 6, 52, 52);

    if (badgeMode === 'alert') {
      ctx.fillStyle = colors.accentHex;
      ctx.fillRect(28, 16, 8, 22);
      ctx.fillRect(28, 42, 8, 8);
    } else {
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(14, 18, 6, 26);
      ctx.fillRect(20, 34, 6, 10);
      ctx.fillRect(26, 24, 6, 12);
      ctx.fillRect(32, 24, 6, 12);
      ctx.fillRect(38, 34, 6, 10);
      ctx.fillRect(44, 18, 6, 26);
      ctx.fillStyle = colors.accentHex;
      ctx.fillRect(6, 52, 52, 6);
    }
  });
}

/**
 * Create a voxel shoulder mascot (`role: 'devil' | 'angel' | 'red' | 'blue'`).
 */
export function createVoxelCharacter(role = 'angel', customColors = {}) {
  const isDevil = role === 'devil' || role === 'red';
  const palette = {
    primaryHex: customColors.primaryHex || (isDevil ? '#DC2626' : '#1D63D6'),
    trimHex:    customColors.trimHex    || (isDevil ? '#7F1D1D' : '#124391'),
    accentHex:  customColors.accentHex  || (isDevil ? '#FDE047' : '#2EC97A'),
    skinHex:    customColors.skinHex    || (isDevil ? '#FCD5B5' : '#FFE0C4'),
    hairHex:    customColors.hairHex    || (isDevil ? '#7F1D1D' : '#0F172A'),
    browHex:    customColors.browHex    || (isDevil ? '#58111A' : '#1E3A8A'),
  };

  const root = new THREE.Group();

  const shCanvas = document.createElement('canvas');
  shCanvas.width = 64;
  shCanvas.height = 64;
  const sctx = shCanvas.getContext('2d');
  const sg = sctx.createRadialGradient(32, 32, 2, 32, 32, 30);
  sg.addColorStop(0, 'rgba(0,0,0,0.62)');
  sg.addColorStop(1, 'rgba(0,0,0,0)');
  sctx.fillStyle = sg;
  sctx.fillRect(0, 0, 64, 64);

  const shadow = new THREE.Mesh(
    new THREE.PlaneGeometry(1.22, 0.72),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(shCanvas), transparent: true, depthWrite: false })
  );
  shadow.rotation.x = -Math.PI * 0.42;
  shadow.position.set(0, 0.02, 0);
  root.add(shadow);

  const rig = new THREE.Group();
  root.add(rig);

  const skinMat  = new THREE.MeshStandardMaterial({ color: palette.skinHex, roughness: 0.55 });
  const clothMat = new THREE.MeshStandardMaterial({ color: palette.primaryHex, roughness: 0.45 });
  const darkMat  = new THREE.MeshStandardMaterial({ color: palette.trimHex, roughness: 0.6 });
  const bootMat  = new THREE.MeshStandardMaterial({ color: 0xF8FAFC, roughness: 0.4 });
  const wingMat  = new THREE.MeshStandardMaterial({
    color: isDevil ? 0xFCA5A5 : 0xFFFFFF,
    emissive: isDevil ? 0x991B1B : 0x38BDF8,
    emissiveIntensity: 0.4,
    transparent: true,
    opacity: 0.92,
    roughness: 0.25,
  });

  const legGeo = new THREE.BoxGeometry(0.24, 0.34, 0.24);
  const legL = new THREE.Mesh(legGeo, darkMat); legL.position.set(-0.15, 0.17, 0);
  const legR = new THREE.Mesh(legGeo, darkMat); legR.position.set(0.15, 0.17, 0);
  const shoeGeo = new THREE.BoxGeometry(0.26, 0.10, 0.28);
  const shoeL = new THREE.Mesh(shoeGeo, bootMat); shoeL.position.set(-0.15, 0.05, 0.02);
  const shoeR = new THREE.Mesh(shoeGeo, bootMat); shoeR.position.set(0.15, 0.05, 0.02);
  rig.add(legL, legR, shoeL, shoeR);

  const chestFrontMat = new THREE.MeshStandardMaterial({
    map: makeChestTexture(isDevil ? 'alert' : 'brand', palette),
    roughness: 0.42,
  });
  const torso = new THREE.Mesh(
    new THREE.BoxGeometry(0.62, 0.58, 0.34),
    [clothMat, clothMat, clothMat, clothMat, chestFrontMat, clothMat]
  );
  torso.position.set(0, 0.63, 0);
  rig.add(torso);

  const armGeo = new THREE.BoxGeometry(0.20, 0.46, 0.20);
  armGeo.translate(0, -0.18, 0);
  const armL = new THREE.Group(); armL.position.set(-0.42, 0.87, 0);
  const armR = new THREE.Group(); armR.position.set(0.42, 0.87, 0);
  const handGeo = new THREE.BoxGeometry(0.18, 0.14, 0.18);
  const handL = new THREE.Mesh(handGeo, skinMat); handL.position.y = -0.39;
  const handR = new THREE.Mesh(handGeo, skinMat); handR.position.y = -0.39;
  armL.add(new THREE.Mesh(armGeo, clothMat), handL);
  armR.add(new THREE.Mesh(armGeo, clothMat), handR);
  rig.add(armL, armR);

  const wingLPivot = new THREE.Group(); wingLPivot.position.set(-0.16, 0.78, -0.20);
  const wingRPivot = new THREE.Group(); wingRPivot.position.set(0.16, 0.78, -0.20);
  const buildWingMesh = (dir) => {
    const g = new THREE.Group();
    const b1 = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.16, 0.06), wingMat); b1.position.set(dir * 0.24, 0.10, 0);
    const b2 = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.14, 0.06), wingMat); b2.position.set(dir * 0.18, -0.04, 0);
    const b3 = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.12, 0.06), wingMat); b3.position.set(dir * 0.12, -0.16, 0);
    g.add(b1, b2, b3);
    return g;
  };
  wingLPivot.add(buildWingMesh(-1));
  wingRPivot.add(buildWingMesh(1));
  rig.add(wingLPivot, wingRPivot);

  const headPivot = new THREE.Group();
  headPivot.position.set(0, 0.94, 0);
  rig.add(headPivot);

  const faces = makeFaceSet({
    skin: palette.skinHex,
    brow: palette.browHex,
    eye: palette.primaryHex,
    hair: palette.hairHex,
    cheek: isDevil ? 'rgba(239,68,68,0.28)' : 'rgba(59,130,246,0.22)',
  });
  const faceMat = new THREE.MeshStandardMaterial({ map: faces.idle, roughness: 0.45 });
  const hairMat = new THREE.MeshStandardMaterial({ color: palette.hairHex, roughness: 0.65 });
  const headMesh = new THREE.Mesh(
    new THREE.BoxGeometry(0.76, 0.74, 0.72),
    [skinMat, skinMat, hairMat, skinMat, faceMat, hairMat]
  );
  headMesh.position.set(0, 0.38, 0);
  headPivot.add(headMesh);

  const capMesh = new THREE.Mesh(new THREE.BoxGeometry(0.80, 0.14, 0.76), hairMat);
  capMesh.position.set(0, 0.76, 0);
  headPivot.add(capMesh);

  let haloRing = null;
  if (isDevil) {
    const hornMat = new THREE.MeshStandardMaterial({ color: 0xEF4444, emissive: 0xDC2626, emissiveIntensity: 0.45, roughness: 0.25 });
    const tipMat = new THREE.MeshStandardMaterial({ color: palette.accentHex, emissive: palette.accentHex, emissiveIntensity: 0.35 });
    const hBaseL = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.18, 0.14), hornMat);
    hBaseL.position.set(-0.24, 0.90, 0.08);
    hBaseL.rotation.z = 0.26;
    const hTipL = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.14, 0.10), tipMat);
    hTipL.position.set(-0.30, 1.03, 0.10);
    const hBaseR = hBaseL.clone(); hBaseR.position.set(0.24, 0.90, 0.08); hBaseR.rotation.z = -0.26;
    const hTipR = hTipL.clone(); hTipR.position.set(0.30, 1.03, 0.10);
    headPivot.add(hBaseL, hTipL, hBaseR, hTipR);
  } else {
    haloRing = new THREE.Mesh(
      new THREE.TorusGeometry(0.36, 0.055, 10, 28),
      new THREE.MeshStandardMaterial({ color: 0xFACC15, emissive: 0x2EC97A, emissiveIntensity: 0.55, metalness: 0.5, roughness: 0.18 })
    );
    haloRing.rotation.x = Math.PI * 0.46;
    haloRing.position.set(0, 1.04, 0);
    headPivot.add(haloRing);
  }

  function update({ t, px, py, scale, rotY, talkAmp, blinkPhase, spawnBurst, screenToWorld }) {
    const [wx, wy] = screenToWorld(px, py);
    const floatY = Math.sin(t * 4.2 + (isDevil ? 0 : 1.4)) * 0.032;
    const talkBounce = talkAmp * 0.06 * Math.abs(Math.sin(t * 24));
    root.position.set(wx, wy, 0.4);
    root.visible = scale > 0.02;
    if (!root.visible) return;

    const sx = scale * (1 + spawnBurst * 0.28);
    const sy = scale * (1 - spawnBurst * 0.20);
    rig.scale.set(sx, sy, scale);
    rig.position.set(0, floatY + talkBounce, 0);
    rig.rotation.y = rotY;

    const isBlink = blinkPhase > 0.94;
    faceMat.map = isBlink ? faces.blink : (talkAmp > 0.48 ? faces.talk2 : (talkAmp > 0.16 ? faces.talk1 : faces.idle));

    const talkGest = talkAmp * Math.sin(t * 11.5 + (isDevil ? 0.5 : 2.1));
    armL.rotation.z = 0.22 + talkGest * 0.42;
    armL.rotation.x = -0.15 - talkAmp * 0.35;
    armR.rotation.z = -0.22 - talkGest * 0.36;
    armR.rotation.x = -0.15 + talkAmp * 0.28;

    headPivot.rotation.z = talkAmp * 0.08 * Math.sin(t * 6.5);
    headPivot.rotation.x = -0.05 + talkAmp * 0.06 * Math.cos(t * 9.0);

    const flapSpeed = 16 + talkAmp * 12;
    wingLPivot.rotation.y = -0.35 - Math.sin(t * flapSpeed) * 0.42;
    wingRPivot.rotation.y = 0.35 + Math.sin(t * flapSpeed) * 0.42;

    if (haloRing) {
      haloRing.position.y = 1.04 + Math.sin(t * 3.5) * 0.04;
      haloRing.rotation.z = t * 1.8;
    }
  }

  return { root, update };
}

/**
 * Swirling translucent smoke puff + mini-bomb drop summon VFX.
 * Avoids harsh solid white spheres by painting multi-lobe soft CanvasTexture sprites (`depthWrite: false`).
 */
export function createSmokeSummonSystem(scene, rng) {
  const bursts = [];
  const palette = [0xEF4444, 0xFACC15, 0xFFFFFF, 0x38BDF8, 0x2EC97A, 0xFB923C];
  const cubeGeo = new THREE.BoxGeometry(0.095, 0.095, 0.095);
  const ringGeo = new THREE.RingGeometry(0.24, 0.36, 24);
  const bombBodyGeo = new THREE.SphereGeometry(0.24, 14, 14);
  const fuseGeo = new THREE.CylinderGeometry(0.032, 0.032, 0.16, 8);
  const sparkGeo = new THREE.OctahedronGeometry(0.085, 0);

  const makeSmokeTex = (seedOffset) => {
    const c = document.createElement('canvas');
    c.width = 160;
    c.height = 160;
    const ctx = c.getContext('2d');
    const lobes = [[80, 80, 44, 0.50], [62, 72, 34, 0.42], [98, 76, 32, 0.40], [76, 98, 36, 0.36], [72, 58, 30, 0.34]];
    for (let i = 0; i < lobes.length; i++) {
      const [lx, ly, r, a] = lobes[(i + seedOffset) % lobes.length];
      const ox = lx + Math.sin(seedOffset * 2.1 + i * 1.7) * 7;
      const oy = ly + Math.cos(seedOffset * 1.9 + i * 2.3) * 7;
      const g = ctx.createRadialGradient(ox, oy, 2, ox, oy, r + 14);
      g.addColorStop(0.0, `rgba(241, 245, 249, ${a})`);
      g.addColorStop(0.42, `rgba(203, 213, 225, ${a * 0.65})`);
      g.addColorStop(0.76, `rgba(148, 163, 184, ${a * 0.22})`);
      g.addColorStop(1.0, 'rgba(148, 163, 184, 0.0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(ox, oy, r + 14, 0, Math.PI * 2);
      ctx.fill();
    }
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  };
  const smokeTexA = makeSmokeTex(0);
  const smokeTexB = makeSmokeTex(2);

  function addBurst(triggerT, side, anchorFn, colorBias = 'blue') {
    const group = new THREE.Group();
    scene.add(group);

    const bombGroup = new THREE.Group();
    const bMesh = new THREE.Mesh(bombBodyGeo, new THREE.MeshStandardMaterial({ color: 0x111827, metalness: 0.7, roughness: 0.25 }));
    const capMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.11, 0.07, 10), new THREE.MeshStandardMaterial({ color: 0x64748B, metalness: 0.8 }));
    capMesh.position.y = 0.24;
    const fMesh = new THREE.Mesh(fuseGeo, new THREE.MeshStandardMaterial({ color: 0xD97706 }));
    fMesh.position.set(0.035, 0.34, 0);
    fMesh.rotation.z = -0.35;
    const spMesh = new THREE.Mesh(sparkGeo, new THREE.MeshBasicMaterial({ color: 0xFDE047 }));
    spMesh.position.set(0.09, 0.42, 0);
    bombGroup.add(bMesh, capMesh, fMesh, spMesh);
    group.add(bombGroup);

    const ringMat = new THREE.MeshBasicMaterial({
      color: colorBias === 'red' ? 0xFCA5A5 : 0xBAE6FD,
      transparent: true, opacity: 0, side: THREE.DoubleSide,
    });
    const ringMesh = new THREE.Mesh(ringGeo, ringMat);
    group.add(ringMesh);

    const clouds = [];
    for (let i = 0; i < 20; i++) {
      const tint = i % 4 === 0 ? (colorBias === 'red' ? 0xFDE8E8 : 0xE0F2FE) : (i % 2 === 0 ? 0xF1F5F9 : 0xCBD5E1);
      const rot0 = rng() * Math.PI * 2;
      const mat = new THREE.SpriteMaterial({
        map: i % 2 === 0 ? smokeTexA : smokeTexB,
        color: tint, rotation: rot0, transparent: true, opacity: 0, depthWrite: false,
      });
      const spr = new THREE.Sprite(mat);
      group.add(spr);
      const ang = (i / 20) * Math.PI * 2 + (rng() - 0.5) * 0.4;
      const ringPush = 0.32 + rng() * 0.22;
      const spd = 0.85 + rng() * 1.15;
      clouds.push({
        spr, mat,
        x0: Math.cos(ang) * ringPush,
        y0: Math.sin(ang) * ringPush * 0.5 - 0.08,
        z0: i < 10 ? -0.35 + rng() * 0.25 : 0.35 + rng() * 0.30,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd * 0.48 + 0.65 + rng() * 0.65,
        rot0,
        rotSpd: (rng() - 0.5) * 1.8,
        baseS: 0.85 + rng() * 0.72,
        delay: rng() * 0.09,
        life: 0.68 + rng() * 0.22,
      });
    }

    const pieces = [];
    for (let i = 0; i < 10; i++) {
      const mat = new THREE.MeshStandardMaterial({
        color: palette[(i + (colorBias === 'red' ? 0 : 3)) % palette.length],
        transparent: true, opacity: 0, roughness: 0.35,
      });
      const mesh = new THREE.Mesh(cubeGeo, mat);
      group.add(mesh);
      const ang = (i / 10) * Math.PI * 2 + (rng() - 0.5) * 0.35;
      const spd = 1.65 + rng() * 1.25;
      pieces.push({
        mesh, mat,
        vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd + 0.9, vz: (rng() - 0.5) * 0.9,
        rx: (rng() - 0.5) * 14, ry: (rng() - 0.5) * 14,
        baseScale: 0.6 + rng() * 0.75,
      });
    }
    bursts.push({ triggerT, side, anchorFn, group, bombGroup, spMesh, ringMesh, ringMat, clouds, pieces });
  }

  function update(t, screenToWorld) {
    for (const b of bursts) {
      const dt = t - b.triggerT;
      if (dt < -0.22 || dt > 0.95) {
        b.group.visible = false;
        continue;
      }
      b.group.visible = true;
      const [px, py] = b.anchorFn(Math.max(0, t), b.side);
      const [wx, wy] = screenToWorld(px, py);
      b.group.position.set(wx, wy + 0.34, 0.48);

      if (dt < 0) {
        const p = (dt + 0.22) / 0.22;
        b.bombGroup.visible = true;
        b.bombGroup.position.y = (1 - p) * 1.15;
        b.bombGroup.scale.setScalar(0.55 + p * 0.55);
        b.bombGroup.rotation.z = Math.sin(p * 18) * 0.18;
        b.spMesh.scale.setScalar(0.8 + Math.abs(Math.sin(t * 40)) * 0.9);
        b.ringMesh.visible = false;
        for (const c of b.clouds) c.spr.visible = false;
        for (const pc of b.pieces) pc.mesh.visible = false;
      } else {
        b.bombGroup.visible = false;
        const k = dt / 0.95;
        b.ringMesh.visible = k < 0.36;
        b.ringMesh.scale.setScalar(0.45 + k * 4.2);
        b.ringMat.opacity = Math.max(0, (1 - k / 0.36) * 0.55);

        for (const c of b.clouds) {
          const cdt = dt - c.delay;
          if (cdt < 0 || cdt > c.life) {
            c.spr.visible = false;
            continue;
          }
          c.spr.visible = true;
          const ck = cdt / c.life;
          const damp = 1 - Math.pow(1 - ck, 2.1);
          c.spr.position.set(c.x0 + c.vx * damp * 1.05, c.y0 + c.vy * damp * 1.05, c.z0);
          const sc = c.baseS * (0.58 + Math.sin(Math.min(1, ck * 1.35) * Math.PI * 0.5) * 1.25);
          c.spr.scale.set(sc, sc, 1);
          c.mat.rotation = c.rot0 + c.rotSpd * cdt;
          const fadeIn = Math.min(1, ck / 0.16);
          const fadeOut = ck < 0.25 ? 1 : Math.pow(1 - (ck - 0.25) / 0.75, 1.35);
          c.mat.opacity = 0.62 * fadeIn * Math.max(0, fadeOut);
        }

        for (const pc of b.pieces) {
          pc.mesh.visible = dt < 0.65;
          if (!pc.mesh.visible) continue;
          const pk = dt / 0.65;
          pc.mesh.position.set(pc.vx * dt, pc.vy * dt - 1.6 * dt * dt, pc.vz * dt + 0.2);
          pc.mesh.rotation.set(pc.rx * dt, pc.ry * dt, 0);
          pc.mesh.scale.setScalar(Math.max(0.01, pc.baseScale * (1 - pk * 0.75)));
          pc.mat.opacity = Math.max(0, 0.90 * (1 - pk * pk));
        }
      }
    }
  }

  return { addBurst, update };
}
