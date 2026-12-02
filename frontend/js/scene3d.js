/**
 * HireSphere — Architectural Three.js WebGL Engine
 * Clean topographic particle wave & depth horizon. Never obscures UI text or form cards.
 */
(function (global) {
  function initHireSphereScene() {
    const prefersReduced =
      global.matchMedia && global.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced || !global.THREE) return;

    const canvas = document.getElementById("hs-webgl-canvas");
    if (!canvas) return;

    const mode = document.body.dataset.sceneMode || "app";
    const THREE = global.THREE;

    const hostEl =
      mode === "auth" ? canvas.parentElement || document.body : global;

    const getSize = () => {
      if (mode === "auth" && canvas.parentElement) {
        const rect = canvas.parentElement.getBoundingClientRect();
        return {
          width: Math.max(1, Math.floor(rect.width)),
          height: Math.max(1, Math.floor(rect.height)),
        };
      }
      return {
        width: Math.max(1, global.innerWidth),
        height: Math.max(1, global.innerHeight),
      };
    };

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({
        canvas,
        alpha: true,
        antialias: mode === "landing",
        powerPreference: "high-performance",
      });
    } catch {
      return;
    }

    const initialSize = getSize();
    renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, mode === "app" ? 1.25 : 1.75));
    renderer.setSize(initialSize.width, initialSize.height, false);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x09090b, mode === "app" ? 0.045 : 0.052);

    const camera = new THREE.PerspectiveCamera(
      48,
      initialSize.width / initialSize.height,
      0.1,
      100
    );

    if (mode === "landing") {
      camera.position.set(0, 3.6, 12.5);
      camera.lookAt(0, -0.4, 0);
    } else if (mode === "auth") {
      camera.position.set(0, 2.8, 10.5);
      camera.lookAt(0, -0.5, 0);
    } else {
      camera.position.set(0, 4.2, 14);
      camera.lookAt(0, 0, 0);
    }

    // Architectural Topographic Wave Lattice
    const cols = mode === "landing" ? 64 : mode === "auth" ? 44 : 36;
    const rows = mode === "landing" ? 40 : mode === "auth" ? 30 : 24;
    const sep = mode === "app" ? 0.85 : 0.58;
    const total = cols * rows;

    const positions = new Float32Array(total * 3);
    const colors = new Float32Array(total * 3);
    const baseXZ = new Float32Array(total * 2);

    const cCobalt = new THREE.Color(0x3b82f6);
    const cSlate = new THREE.Color(0x52525b);

    let idx = 0;
    for (let ix = 0; ix < cols; ix++) {
      for (let iz = 0; iz < rows; iz++) {
        const x = (ix - cols / 2) * sep;
        const z = (iz - rows / 2) * sep;
        positions[idx * 3] = x;
        positions[idx * 3 + 1] = 0;
        positions[idx * 3 + 2] = z;
        baseXZ[idx * 2] = x;
        baseXZ[idx * 2 + 1] = z;

        const blend = 0.25 + 0.75 * (1 - iz / rows);
        const col = cSlate.clone().lerp(cCobalt, blend * 0.55);
        colors[idx * 3] = col.r;
        colors[idx * 3 + 1] = col.g;
        colors[idx * 3 + 2] = col.b;
        idx++;
      }
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));

    const material = new THREE.PointsMaterial({
      size: mode === "app" ? 0.045 : 0.055,
      vertexColors: true,
      transparent: true,
      opacity: mode === "app" ? 0.34 : mode === "auth" ? 0.65 : 0.72,
      depthWrite: false,
    });

    const wavePoints = new THREE.Points(geometry, material);
    wavePoints.position.y = mode === "landing" ? -1.4 : -1.0;
    scene.add(wavePoints);

    // Subtle structural wireframe horizon ring on landing
    let horizonRing = null;
    if (mode === "landing") {
      const ringGeo = new THREE.RingGeometry(5.6, 5.63, 96);
      const ringMat = new THREE.MeshBasicMaterial({
        color: 0x3b82f6,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.16,
      });
      horizonRing = new THREE.Mesh(ringGeo, ringMat);
      horizonRing.rotation.x = Math.PI / 2;
      horizonRing.position.set(0, -1.6, -3);
      scene.add(horizonRing);
    }

    const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
    global.addEventListener(
      "pointermove",
      (e) => {
        pointer.tx = (e.clientX / Math.max(1, global.innerWidth) - 0.5) * 2;
        pointer.ty = (e.clientY / Math.max(1, global.innerHeight) - 0.5) * 2;
      },
      { passive: true }
    );

    const onResize = () => {
      const s = getSize();
      camera.aspect = s.width / s.height;
      camera.updateProjectionMatrix();
      renderer.setSize(s.width, s.height, false);
    };
    global.addEventListener("resize", onResize, { passive: true });
    if (typeof ResizeObserver === "function" && mode === "auth" && hostEl instanceof Element) {
      new ResizeObserver(onResize).observe(hostEl);
    }

    const clock = new THREE.Clock();
    let rafId = null;

    function animate() {
      rafId = global.requestAnimationFrame(animate);
      if (document.hidden) return;

      const t = clock.getElapsedTime();
      const scrollP = Number(global.__hsScrollProgress || 0);

      pointer.x += (pointer.tx - pointer.x) * 0.04;
      pointer.y += (pointer.ty - pointer.y) * 0.04;

      const posAttr = geometry.attributes.position;
      const arr = posAttr.array;
      const amp = mode === "app" ? 0.35 : 0.65;

      for (let i = 0; i < total; i++) {
        const bx = baseXZ[i * 2];
        const bz = baseXZ[i * 2 + 1];
        const wave =
          Math.sin(bx * 0.34 + t * 0.72) * Math.cos(bz * 0.32 + t * 0.52) * amp +
          Math.sin((bx + bz) * 0.18 - t * 0.4) * (amp * 0.4);
        arr[i * 3 + 1] = wave;
      }
      posAttr.needsUpdate = true;

      if (mode === "landing") {
        camera.position.x = pointer.x * 0.85;
        camera.position.y = 3.6 - scrollP * 1.1 - pointer.y * 0.35;
        camera.position.z = 12.5 - scrollP * 2.2;
        camera.lookAt(0, -0.5, 0);
        if (horizonRing) {
          horizonRing.rotation.z = t * 0.08 + scrollP * 1.2;
        }
      } else if (mode === "auth") {
        camera.position.x = pointer.x * 0.4;
        camera.lookAt(0, -0.5, 0);
      } else {
        camera.position.x = pointer.x * 0.3;
        camera.lookAt(0, 0, 0);
      }

      renderer.render(scene, camera);
    }

    animate();

    global.addEventListener("beforeunload", () => {
      if (rafId) global.cancelAnimationFrame(rafId);
      renderer.dispose();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initHireSphereScene);
  } else {
    initHireSphereScene();
  }
})(window);
