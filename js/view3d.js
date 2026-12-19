/* 3D Warehouse & Space-Time Visualizer for AGV Router (Three.js r128) */
(function (global) {
  "use strict";

  const SPEED_COLORS = {
    0.3: 0x3b82f6, // blue
    0.5: 0x10b981, // green
    0.7: 0xf97316, // orange
  };

  function createView3D(opts) {
    const container = opts.container;
    const cols = opts.cols;
    const rows = opts.rows;
    const onCellClick = opts.onCellClick;
    const onTimeUpdate = opts.onTimeUpdate;
    const onErrorFallback = opts.onErrorFallback;

    if (!global.THREE) {
      onErrorFallback("Three.js not loaded");
      return null;
    }
    const THREE = global.THREE;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    } catch (e) {
      onErrorFallback("WebGL unavailable: " + e.message);
      return null;
    }
    if (!renderer || !renderer.getContext()) {
      onErrorFallback("WebGL context creation failed");
      return null;
    }

    const lowPower = (global.innerWidth < 768) || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4);
    renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = !lowPower;
    if (!lowPower) renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.display = "block";
    renderer.domElement.style.touchAction = "none";

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0f172a);

    const camera = new THREE.PerspectiveCamera(45, 16 / 10, 0.1, 200);
    const target = new THREE.Vector3(cols / 2 - 0.5, 0, rows / 2 - 0.5);
    let spherical = { theta: Math.PI * 0.25, phi: Math.PI * 0.30, radius: 19 };
    let autoOrbit = false;
    let followAgentIdx = -1;

    function updateCamera() {
      const sinPhi = Math.sin(spherical.phi);
      const cosPhi = Math.cos(spherical.phi);
      const sinTheta = Math.sin(spherical.theta);
      const cosTheta = Math.cos(spherical.theta);
      camera.position.set(
        target.x + spherical.radius * sinPhi * sinTheta,
        target.y + spherical.radius * cosPhi,
        target.z + spherical.radius * sinPhi * cosTheta
      );
      camera.lookAt(target);
    }
    updateCamera();

    // Lighting
    const hemi = new THREE.HemisphereLight(0xffffff, 0x334155, 0.75);
    scene.add(hemi);
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.85);
    dirLight.position.set(cols * 0.8, 18, rows * 0.9);
    if (!lowPower) {
      dirLight.castShadow = true;
      dirLight.shadow.mapSize.width = 1024;
      dirLight.shadow.mapSize.height = 1024;
      dirLight.shadow.camera.near = 1;
      dirLight.shadow.camera.far = 50;
      const d = 14;
      dirLight.shadow.camera.left = -d;
      dirLight.shadow.camera.right = d;
      dirLight.shadow.camera.top = d;
      dirLight.shadow.camera.bottom = -d;
    }
    scene.add(dirLight);

    // Groups
    const floorGroup = new THREE.Group();
    const obsGroup = new THREE.Group();
    const trailsGroup = new THREE.Group();
    const spaceTimeGroup = new THREE.Group();
    const reservedGroup = new THREE.Group();
    const agvGroup = new THREE.Group();
    scene.add(floorGroup, obsGroup, trailsGroup, spaceTimeGroup, reservedGroup, agvGroup);

    // Build floor tiles + grid
    const floorMatA = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.9 });
    const floorMatB = new THREE.MeshStandardMaterial({ color: 0x243146, roughness: 0.9 });
    const tileGeo = new THREE.BoxGeometry(0.96, 0.1, 0.96);
    const floorMeshes = [];
    for (let x = 0; x < cols; x++) {
      for (let y = 0; y < rows; y++) {
        const mesh = new THREE.Mesh(tileGeo, (x + y) % 2 === 0 ? floorMatA : floorMatB);
        mesh.position.set(x, -0.05, rows - 1 - y);
        mesh.receiveShadow = !lowPower;
        mesh.userData = { gx: x, gy: y };
        floorGroup.add(mesh);
        floorMeshes.push(mesh);
      }
    }

    // State
    let state = {
      agents: [],
      plan: null,
      blocked: new Set(),
      defaultBlocked: new Set(),
      P: null,
      turnAngleFn: null,
      moveCostFn: null,
      spaceTimeMode: false,
      showReserved: false,
    };

    let agvMeshes = [];
    let animTime = 0;
    let maxSteps = 1;
    let playing = !global.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let playbackRate = 1.0;

    function parseXY(k) {
      const [x, y] = k.split(",");
      return [parseInt(x, 10), parseInt(y, 10)];
    }

    function makeLabelSprite(text, colorHex) {
      const c = document.createElement("canvas");
      c.width = 64;
      c.height = 64;
      const ctx = c.getContext("2d");
      ctx.fillStyle = colorHex;
      ctx.beginPath();
      ctx.arc(32, 32, 26, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 4;
      ctx.stroke();
      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 28px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, 32, 33);
      const tex = new THREE.CanvasTexture(c);
      const mat = new THREE.SpriteMaterial({ map: tex, depthTest: false });
      const sp = new THREE.Sprite(mat);
      sp.scale.set(0.55, 0.55, 1);
      sp.position.y = 0.85;
      return sp;
    }

    function makeHazardTexture() {
      const c = document.createElement("canvas");
      c.width = 64;
      c.height = 64;
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#dc2626";
      ctx.fillRect(0, 0, 64, 64);
      ctx.fillStyle = "#ffffff";
      for (let i = -64; i < 128; i += 24) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i + 12, 0);
        ctx.lineTo(i - 20, 64);
        ctx.lineTo(i - 32, 64);
        ctx.closePath();
        ctx.fill();
      }
      return new THREE.CanvasTexture(c);
    }
    const hazardTex = makeHazardTexture();

    function clearGroup(grp) {
      while (grp.children.length > 0) {
        grp.remove(grp.children[0]);
      }
    }

    function rebuildObstacles() {
      clearGroup(obsGroup);
      const shelfMat = new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.7 });
      const hazardMat = new THREE.MeshStandardMaterial({ map: hazardTex, roughness: 0.5 });
      const boxGeo = new THREE.BoxGeometry(0.86, 0.85, 0.86);
      for (const k of state.blocked) {
        const [gx, gy] = parseXY(k);
        const isDefault = state.defaultBlocked.has(k);
        const m = new THREE.Mesh(boxGeo, isDefault ? shelfMat : hazardMat);
        m.position.set(gx, 0.425, rows - 1 - gy);
        m.castShadow = !lowPower;
        m.receiveShadow = !lowPower;
        m.userData = { gx, gy };
        obsGroup.add(m);
      }
    }

    function rebuildSceneData(newState) {
      Object.assign(state, newState);
      rebuildObstacles();
      clearGroup(trailsGroup);
      clearGroup(spaceTimeGroup);
      clearGroup(agvGroup);
      agvMeshes = [];
      maxSteps = 1;

      const bodyGeo = new THREE.BoxGeometry(0.56, 0.24, 0.44);
      const wheelGeo = new THREE.CylinderGeometry(0.11, 0.11, 0.08, 12);
      wheelGeo.rotateX(Math.PI / 2);
      const wheelMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.8 });
      const noseGeo = new THREE.ConeGeometry(0.1, 0.22, 8);
      noseGeo.rotateZ(-Math.PI / 2);
      const noseMat = new THREE.MeshStandardMaterial({ color: 0xffffff });

      const goalGeo = new THREE.RingGeometry(0.28, 0.38, 24);
      goalGeo.rotateX(-Math.PI / 2);
      const startGeo = new THREE.CircleGeometry(0.18, 16);
      startGeo.rotateX(-Math.PI / 2);
      const turnDotGeo = new THREE.SphereGeometry(0.08, 8, 8);
      const turnDotMat = new THREE.MeshBasicMaterial({ color: 0xfacc15 });

      state.agents.forEach((ag, idx) => {
        const col = new THREE.Color(ag.color);
        const [sx, sy] = parseXY(ag.start);
        const [gx, gy] = parseXY(ag.goal);

        // Start & Goal markers
        const sMesh = new THREE.Mesh(startGeo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.4 }));
        sMesh.position.set(sx, 0.015, rows - 1 - sy);
        trailsGroup.add(sMesh);

        const gMesh = new THREE.Mesh(goalGeo, new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide }));
        gMesh.position.set(gx, 0.02, rows - 1 - gy);
        trailsGroup.add(gMesh);

        // AGV 3D group
        const root = new THREE.Group();
        const body = new THREE.Mesh(bodyGeo, new THREE.MeshStandardMaterial({ color: col, roughness: 0.4, metalness: 0.2 }));
        body.position.y = 0.2;
        body.castShadow = !lowPower;
        root.add(body);

        const wL = new THREE.Mesh(wheelGeo, wheelMat);
        wL.position.set(0, 0.11, 0.24);
        const wR = new THREE.Mesh(wheelGeo, wheelMat);
        wR.position.set(0, 0.11, -0.24);
        root.add(wL, wR);

        const nose = new THREE.Mesh(noseGeo, noseMat);
        nose.position.set(0.32, 0.22, 0);
        root.add(nose);

        const beacon = new THREE.Mesh(
          new THREE.SphereGeometry(0.08, 10, 10),
          new THREE.MeshBasicMaterial({ color: 0xffffff })
        );
        beacon.position.y = 0.36;
        root.add(beacon);

        root.add(makeLabelSprite(String(idx + 1), ag.color));
        root.position.set(sx, 0, rows - 1 - sy);
        root.rotation.y = ag.h0 * (Math.PI / 2);
        agvGroup.add(root);
        agvMeshes.push({ root, beacon });

        // Path trails & space-time polyline
        if (state.plan && state.plan.has(idx)) {
          const path = state.plan.get(idx);
          maxSteps = Math.max(maxSteps, path[path.length - 1][2]);

          const stPoints = [];
          for (let i = 0; i < path.length; i++) {
            const [vx, vy] = parseXY(path[i][0]);
            const tStep = path[i][2];
            stPoints.push(new THREE.Vector3(vx, 0.15 + tStep * 0.14, rows - 1 - vy));

            if (i < path.length - 1) {
              const [wx, wy] = parseXY(path[i + 1][0]);
              const h0 = path[i][1];
              const h1 = path[i + 1][1];
              const sp = path[i + 1][3];
              if (path[i][0] !== path[i + 1][0]) {
                const segColor = SPEED_COLORS[sp] || 0x10b981;
                const segGeo = new THREE.BufferGeometry().setFromPoints([
                  new THREE.Vector3(vx, 0.04, rows - 1 - vy),
                  new THREE.Vector3(wx, 0.04, rows - 1 - wy),
                ]);
                trailsGroup.add(new THREE.Line(segGeo, new THREE.LineBasicMaterial({ color: segColor })));
                if (state.turnAngleFn && state.turnAngleFn(h0, h1) > 0) {
                  const dot = new THREE.Mesh(turnDotGeo, turnDotMat);
                  dot.position.set(vx, 0.08, rows - 1 - vy);
                  trailsGroup.add(dot);
                }
              }
            }
          }
          const stGeo = new THREE.BufferGeometry().setFromPoints(stPoints);
          spaceTimeGroup.add(new THREE.Line(stGeo, new THREE.LineBasicMaterial({ color: col })));
        }
      });

      spaceTimeGroup.visible = state.spaceTimeMode;
      animTime = 0;
      updateAGVPoses();
    }

    function easeInOut(t) {
      return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    }

    function shortestAngleLerp(a0, a1, u) {
      let diff = ((a1 - a0 + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
      return a0 + diff * u;
    }

    function updateReservedVisual(tInt) {
      clearGroup(reservedGroup);
      if (!state.showReserved || !state.plan) return;
      const mat = new THREE.MeshBasicMaterial({ color: 0xf59e0b, transparent: true, opacity: 0.35 });
      const geo = new THREE.PlaneGeometry(0.88, 0.88);
      geo.rotateX(-Math.PI / 2);
      const seen = new Set();
      for (const path of state.plan.values()) {
        let cell = path[path.length - 1][0];
        for (let i = 0; i < path.length - 1; i++) {
          if (tInt >= path[i][2] && tInt < path[i + 1][2]) {
            cell = path[i][0];
            break;
          }
        }
        if (seen.has(cell)) continue;
        seen.add(cell);
        const [gx, gy] = parseXY(cell);
        const m = new THREE.Mesh(geo, mat);
        m.position.set(gx, 0.025, rows - 1 - gy);
        reservedGroup.add(m);
      }
    }

    let lastReservedStep = -1;

    function updateAGVPoses() {
      const tCur = animTime;
      const tInt = Math.floor(tCur);
      if (tInt !== lastReservedStep) {
        lastReservedStep = tInt;
        updateReservedVisual(tInt);
      }

      state.agents.forEach((ag, idx) => {
        const obj = agvMeshes[idx];
        if (!obj) return;
        const { root, beacon } = obj;
        if (!state.plan || !state.plan.has(idx)) {
          const [sx, sy] = parseXY(ag.start);
          root.position.set(sx, 0, rows - 1 - sy);
          root.rotation.y = ag.h0 * (Math.PI / 2);
          return;
        }
        const path = state.plan.get(idx);
        const endStep = path[path.length - 1][2];
        if (tCur >= endStep) {
          const [gx, gy] = parseXY(path[path.length - 1][0]);
          root.position.set(gx, 0, rows - 1 - gy);
          root.rotation.y = path[path.length - 1][1] * (Math.PI / 2);
          beacon.scale.setScalar(0.85);
          return;
        }

        let seg = 0;
        for (let i = 0; i < path.length - 1; i++) {
          if (tCur >= path[i][2] && tCur <= path[i + 1][2]) {
            seg = i;
            break;
          }
        }
        const [v0, h0, t0] = path[seg];
        const [v1, h1, t1, sp] = path[seg + 1];
        const [x0, y0] = parseXY(v0);
        const [x1, y1] = parseXY(v1);
        const span = Math.max(1e-6, t1 - t0);
        const u = Math.max(0, Math.min(1, (tCur - t0) / span));

        if (v0 === v1) {
          // Wait: gentle idle pulse
          root.position.set(x0, 0, rows - 1 - y0);
          root.rotation.y = h0 * (Math.PI / 2);
          beacon.scale.setScalar(1.0 + 0.35 * Math.sin(tCur * 6));
        } else {
          beacon.scale.setScalar(1.0);
          const th = state.turnAngleFn ? state.turnAngleFn(h0, h1) : 0;
          let rotShare = 0;
          if (th > 0 && state.moveCostFn && state.P) {
            const [T] = state.moveCostFn(h0, h1, sp);
            rotShare = Math.min(0.85, (th / state.P.omega + state.P.t_stop) / T);
          }
          const a0 = h0 * (Math.PI / 2);
          const a1 = h1 * (Math.PI / 2);
          if (u < rotShare && rotShare > 0) {
            const ur = easeInOut(u / rotShare);
            root.position.set(x0, 0, rows - 1 - y0);
            root.rotation.y = shortestAngleLerp(a0, a1, ur);
          } else {
            const ud = easeInOut((u - rotShare) / Math.max(1e-6, 1 - rotShare));
            const px = x0 + (x1 - x0) * ud;
            const py = y0 + (y1 - y0) * ud;
            root.position.set(px, 0, rows - 1 - py);
            root.rotation.y = a1;
          }
        }
      });

      if (followAgentIdx >= 0 && agvMeshes[followAgentIdx]) {
        const p = agvMeshes[followAgentIdx].root.position;
        target.set(p.x, 0.2, p.z);
        updateCamera();
      }
    }

    // Orbit, pan, zoom, and raycaster click
    const raycaster = new THREE.Raycaster();
    const pointerDownPos = { x: 0, y: 0 };
    let dragMode = null; // "orbit" | "pan"
    let lastPtr = { x: 0, y: 0 };
    const activeTouches = new Map();
    let lastPinchDist = null;

    const dom = renderer.domElement;
    dom.addEventListener("contextmenu", (e) => e.preventDefault());

    dom.addEventListener("pointerdown", (e) => {
      dom.setPointerCapture(e.pointerId);
      activeTouches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      pointerDownPos.x = e.clientX;
      pointerDownPos.y = e.clientY;
      lastPtr.x = e.clientX;
      lastPtr.y = e.clientY;
      if (activeTouches.size === 2) {
        dragMode = "pinch";
        const pts = Array.from(activeTouches.values());
        lastPinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      } else {
        dragMode = e.button === 2 ? "pan" : "orbit";
      }
    });

    dom.addEventListener("pointermove", (e) => {
      if (!activeTouches.has(e.pointerId)) return;
      activeTouches.set(e.pointerId, { x: e.clientX, y: e.clientY });

      if (activeTouches.size === 2 && dragMode === "pinch") {
        const pts = Array.from(activeTouches.values());
        const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        if (lastPinchDist !== null) {
          spherical.radius = Math.max(6, Math.min(40, spherical.radius - (dist - lastPinchDist) * 0.04));
        }
        lastPinchDist = dist;
        updateCamera();
        return;
      }

      const dx = e.clientX - lastPtr.x;
      const dy = e.clientY - lastPtr.y;
      lastPtr.x = e.clientX;
      lastPtr.y = e.clientY;

      if (dragMode === "orbit") {
        autoOrbit = false;
        spherical.theta -= dx * 0.008;
        spherical.phi = Math.max(0.15, Math.min(Math.PI * 0.48, spherical.phi - dy * 0.008));
        updateCamera();
      } else if (dragMode === "pan") {
        followAgentIdx = -1;
        const panSpeed = spherical.radius * 0.0015;
        target.x -= dx * panSpeed;
        target.z -= dy * panSpeed;
        updateCamera();
      }
    });

    dom.addEventListener("pointerup", (e) => {
      activeTouches.delete(e.pointerId);
      if (activeTouches.size < 2) lastPinchDist = null;
      const moved = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
      if (moved < 5 && e.button === 0 && activeTouches.size === 0) {
        const rect = dom.getBoundingClientRect();
        const ndc = new THREE.Vector2(
          ((e.clientX - rect.left) / rect.width) * 2 - 1,
          -((e.clientY - rect.top) / rect.height) * 2 + 1
        );
        raycaster.setFromCamera(ndc, camera);
        const hits = raycaster.intersectObjects(obsGroup.children.concat(floorMeshes), false);
        if (hits.length > 0 && hits[0].object.userData.gx !== undefined) {
          onCellClick(hits[0].object.userData.gx, hits[0].object.userData.gy);
        }
      }
      if (activeTouches.size === 0) dragMode = null;
    });

    dom.addEventListener("wheel", (e) => {
      e.preventDefault();
      spherical.radius = Math.max(6, Math.min(40, spherical.radius + e.deltaY * 0.015));
      updateCamera();
    }, { passive: false });

    function resize() {
      const w = container.clientWidth || 640;
      const h = Math.max(320, Math.min(540, Math.round(w * 0.625)));
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    resize();
    global.addEventListener("resize", resize);

    let lastNow = performance.now();
    let rafId = 0;
    function tick(now) {
      const dt = Math.min(0.1, (now - lastNow) / 1000);
      lastNow = now;
      if (autoOrbit) {
        spherical.theta += dt * 0.35;
        updateCamera();
      }
      if (playing && maxSteps > 0) {
        animTime += dt * 1.5 * playbackRate;
        if (animTime > maxSteps + 1.5) animTime = 0;
        updateAGVPoses();
        if (onTimeUpdate) onTimeUpdate(animTime, maxSteps);
      }
      renderer.render(scene, camera);
      rafId = requestAnimationFrame(tick);
    }
    rafId = requestAnimationFrame(tick);

    return {
      updateScene: rebuildSceneData,
      setPlaying: (v) => { playing = v; },
      isPlaying: () => playing,
      setPlaybackRate: (r) => { playbackRate = r; },
      setTime: (t) => { animTime = t; updateAGVPoses(); if (onTimeUpdate) onTimeUpdate(animTime, maxSteps); },
      getMaxSteps: () => maxSteps,
      setSpaceTime: (on) => { state.spaceTimeMode = on; spaceTimeGroup.visible = on; },
      setShowReserved: (on) => { state.showReserved = on; lastReservedStep = -1; updateReservedVisual(Math.floor(animTime)); },
      setCameraPreset: (preset, agIdx) => {
        autoOrbit = false;
        followAgentIdx = -1;
        if (preset === "top") {
          target.set(cols / 2 - 0.5, 0, rows / 2 - 0.5);
          spherical = { theta: 0, phi: 0.16, radius: 19 };
        } else if (preset === "iso") {
          target.set(cols / 2 - 0.5, 0, rows / 2 - 0.5);
          spherical = { theta: Math.PI * 0.25, phi: Math.PI * 0.30, radius: 19 };
        } else if (preset === "follow") {
          followAgentIdx = agIdx || 0;
          spherical.radius = 10;
        } else if (preset === "auto") {
          target.set(cols / 2 - 0.5, 0, rows / 2 - 0.5);
          autoOrbit = true;
        }
        updateCamera();
      },
      resize,
    };
  }

  global.AGVView3D = { createView3D };
})(window);
