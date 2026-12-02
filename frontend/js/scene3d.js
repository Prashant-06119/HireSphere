/**
 * HireSphere — Interactive 3D WebGL Engine (Three.js)
 * 1) Background topographic particle field (#hs-webgl-canvas) for landing/app
 * 2) Auth brand panel 3D orbital core (#hs-webgl-canvas in auth mode)
 * 3) Dedicated Interactive 3D Exploded-Layer Matching Engine (#hs-architecture-canvas)
 */
(function (global) {
  function initBackgroundOrAuthScene(THREE) {
    const canvas = document.getElementById("hs-webgl-canvas");
    if (!canvas) return;

    const mode = document.body.dataset.sceneMode || "app";
    const hostEl = mode === "auth" ? canvas.parentElement || document.body : global;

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
        antialias: mode !== "app",
        powerPreference: "high-performance",
      });
    } catch {
      return;
    }

    const initialSize = getSize();
    renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, mode === "app" ? 1.25 : 1.75));
    renderer.setSize(initialSize.width, initialSize.height, false);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x09090b, mode === "auth" ? 0.042 : 0.05);

    const camera = new THREE.PerspectiveCamera(
      46,
      initialSize.width / initialSize.height,
      0.1,
      100
    );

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

    if (mode === "auth") {
      // Auth Mode: Clean 3D Orbital Talent Core confined inside .auth-brand-panel
      camera.position.set(0, 0, 10.5);

      const ambient = new THREE.AmbientLight(0x94a3b8, 0.8);
      scene.add(ambient);
      const keyLight = new THREE.PointLight(0x3b82f6, 2.4, 30);
      keyLight.position.set(5, 4, 7);
      scene.add(keyLight);

      const coreGroup = new THREE.Group();
      coreGroup.position.set(1.35, -0.55, -0.5);
      scene.add(coreGroup);

      const outerWire = new THREE.Mesh(
        new THREE.IcosahedronGeometry(2.35, 1),
        new THREE.MeshBasicMaterial({
          color: 0x3b82f6,
          wireframe: true,
          transparent: true,
          opacity: 0.24,
        })
      );
      coreGroup.add(outerWire);

      const innerSolid = new THREE.Mesh(
        new THREE.OctahedronGeometry(1.2, 0),
        new THREE.MeshStandardMaterial({
          color: 0x111827,
          emissive: 0x1d4ed8,
          emissiveIntensity: 0.55,
          roughness: 0.3,
          metalness: 0.85,
          flatShading: true,
          transparent: true,
          opacity: 0.88,
        })
      );
      coreGroup.add(innerSolid);

      const ring1 = new THREE.Mesh(
        new THREE.TorusGeometry(3.05, 0.016, 16, 100),
        new THREE.MeshBasicMaterial({ color: 0x60a5fa, transparent: true, opacity: 0.38 })
      );
      ring1.rotation.set(1.1, 0.4, 0);
      coreGroup.add(ring1);

      const ring2 = new THREE.Mesh(
        new THREE.TorusGeometry(3.65, 0.012, 16, 100),
        new THREE.MeshBasicMaterial({ color: 0x818cf8, transparent: true, opacity: 0.24 })
      );
      ring2.rotation.set(-0.8, 0.9, 0);
      coreGroup.add(ring2);

      // Orbiting skill satellites
      const satCount = 48;
      const satPos = new Float32Array(satCount * 3);
      const golden = (1 + Math.sqrt(5)) / 2;
      for (let i = 0; i < satCount; i++) {
        const theta = (2 * Math.PI * i) / golden;
        const phi = Math.acos(1 - (2 * (i + 0.5)) / satCount);
        const r = 2.65 + (i % 3) * 0.22;
        satPos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
        satPos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
        satPos[i * 3 + 2] = r * Math.cos(phi);
      }
      const satGeo = new THREE.BufferGeometry();
      satGeo.setAttribute("position", new THREE.BufferAttribute(satPos, 3));
      const satPts = new THREE.Points(
        satGeo,
        new THREE.PointsMaterial({
          size: 0.08,
          color: 0x93c5fd,
          transparent: true,
          opacity: 0.85,
        })
      );
      coreGroup.add(satPts);

      const animateAuth = () => {
        rafId = global.requestAnimationFrame(animateAuth);
        if (document.hidden) return;
        const t = clock.getElapsedTime();
        pointer.x += (pointer.tx - pointer.x) * 0.04;
        pointer.y += (pointer.ty - pointer.y) * 0.04;

        coreGroup.rotation.y = t * 0.18 + pointer.x * 0.22;
        coreGroup.rotation.x = Math.sin(t * 0.3) * 0.1 + pointer.y * 0.14;
        innerSolid.rotation.y = -t * 0.32;
        ring1.rotation.z = t * 0.22;
        ring2.rotation.z = -t * 0.16;

        renderer.render(scene, camera);
      };
      animateAuth();
    } else {
      // Landing / App Mode: Serene Architectural Topographic Wave Horizon
      camera.position.set(0, mode === "landing" ? 3.8 : 4.2, mode === "landing" ? 13 : 14);
      camera.lookAt(0, -0.4, 0);

      const cols = mode === "landing" ? 64 : 36;
      const rows = mode === "landing" ? 40 : 24;
      const sep = mode === "app" ? 0.88 : 0.6;
      const total = cols * rows;

      const positions = new Float32Array(total * 3);
      const colors = new Float32Array(total * 3);
      const baseXZ = new Float32Array(total * 2);

      const cCobalt = new THREE.Color(0x3b82f6);
      const cZinc = new THREE.Color(0x52525b);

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

          const blend = 0.2 + 0.8 * (1 - iz / rows);
          const col = cZinc.clone().lerp(cCobalt, blend * 0.6);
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
        opacity: mode === "app" ? 0.32 : 0.62,
        depthWrite: false,
      });

      const wavePoints = new THREE.Points(geometry, material);
      wavePoints.position.y = mode === "landing" ? -1.6 : -1.2;
      scene.add(wavePoints);

      const animateWave = () => {
        rafId = global.requestAnimationFrame(animateWave);
        if (document.hidden) return;

        const t = clock.getElapsedTime();
        const scrollP = Number(global.__hsScrollProgress || 0);

        pointer.x += (pointer.tx - pointer.x) * 0.04;
        pointer.y += (pointer.ty - pointer.y) * 0.04;

        const posAttr = geometry.attributes.position;
        const arr = posAttr.array;
        const amp = mode === "app" ? 0.3 : 0.58;

        for (let i = 0; i < total; i++) {
          const bx = baseXZ[i * 2];
          const bz = baseXZ[i * 2 + 1];
          arr[i * 3 + 1] =
            Math.sin(bx * 0.34 + t * 0.7) * Math.cos(bz * 0.32 + t * 0.5) * amp +
            Math.sin((bx + bz) * 0.18 - t * 0.38) * (amp * 0.35);
        }
        posAttr.needsUpdate = true;

        if (mode === "landing") {
          camera.position.x = pointer.x * 0.75;
          camera.position.y = 3.8 - scrollP * 1.15 - pointer.y * 0.3;
          camera.position.z = 13 - scrollP * 2.0;
          camera.lookAt(0, -0.5, 0);
        } else {
          camera.position.x = pointer.x * 0.3;
          camera.lookAt(0, 0, 0);
        }

        renderer.render(scene, camera);
      };
      animateWave();
    }

    global.addEventListener("beforeunload", () => {
      if (rafId) global.cancelAnimationFrame(rafId);
      renderer.dispose();
    });
  }

  /**
   * Interactive 3D Exploded-Layer Architecture Sculpture (#hs-architecture-canvas)
   * Renders 4 stacked isometric glass/wireframe compute plates with animated data pulses.
   */
  function initArchitectureStage(THREE) {
    const canvas = document.getElementById("hs-architecture-canvas");
    if (!canvas || !canvas.parentElement) return;

    const container = canvas.parentElement;
    const getSize = () => {
      const rect = container.getBoundingClientRect();
      return {
        width: Math.max(1, Math.floor(rect.width)),
        height: Math.max(1, Math.floor(rect.height)),
      };
    };

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({
        canvas,
        alpha: true,
        antialias: true,
        powerPreference: "high-performance",
      });
    } catch {
      return;
    }

    const s0 = getSize();
    renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, 2));
    renderer.setSize(s0.width, s0.height, false);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, s0.width / s0.height, 0.1, 100);
    camera.position.set(4.8, 3.6, 6.2);
    camera.lookAt(0, 0, 0);

    scene.add(new THREE.AmbientLight(0xe4e4e7, 0.75));
    const dirLight = new THREE.DirectionalLight(0x60a5fa, 1.4);
    dirLight.position.set(4, 8, 5);
    scene.add(dirLight);

    const stackGroup = new THREE.Group();
    scene.add(stackGroup);

    const layerDefs = [
      { y: 1.5, color: 0x93c5fd, fill: 0x1e3a8a },
      { y: 0.5, color: 0x60a5fa, fill: 0x1e293b },
      { y: -0.5, color: 0x3b82f6, fill: 0x172554 },
      { y: -1.5, color: 0x10b981, fill: 0x064e3b },
    ];

    const layers = [];
    layerDefs.forEach((def, index) => {
      const layerGroup = new THREE.Group();
      layerGroup.position.y = def.y;

      const plateGeo = new THREE.BoxGeometry(2.9, 0.14, 2.9);
      const plateMat = new THREE.MeshStandardMaterial({
        color: def.fill,
        roughness: 0.28,
        metalness: 0.65,
        transparent: true,
        opacity: 0.78,
      });
      const plate = new THREE.Mesh(plateGeo, plateMat);
      layerGroup.add(plate);

      const edges = new THREE.LineSegments(
        new THREE.EdgesGeometry(plateGeo),
        new THREE.LineBasicMaterial({
          color: def.color,
          transparent: true,
          opacity: 0.75,
        })
      );
      layerGroup.add(edges);

      // Subtle inner grid lines on top face of each layer
      const grid = new THREE.GridHelper(2.6, 6, def.color, 0x27272a);
      grid.position.y = 0.08;
      grid.material.transparent = true;
      grid.material.opacity = 0.35;
      layerGroup.add(grid);

      stackGroup.add(layerGroup);
      layers.push({
        group: layerGroup,
        plateMat,
        edgeMat: edges.material,
        baseY: def.y,
        index,
      });
    });

    // Vertical connecting data conduits + animated pulses
    const conduitOffsets = [
      [-1.0, -1.0],
      [1.0, -1.0],
      [-1.0, 1.0],
      [1.0, 1.0],
    ];
    const pulses = [];
    const pulseGeo = new THREE.SphereGeometry(0.055, 12, 12);

    conduitOffsets.forEach(([ox, oz], ci) => {
      const lineGeo = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(ox, -1.7, oz),
        new THREE.Vector3(ox, 1.7, oz),
      ]);
      const line = new THREE.Line(
        lineGeo,
        new THREE.LineBasicMaterial({ color: 0x3b82f6, transparent: true, opacity: 0.25 })
      );
      stackGroup.add(line);

      const pulse = new THREE.Mesh(
        pulseGeo,
        new THREE.MeshBasicMaterial({ color: ci % 2 === 0 ? 0x93c5fd : 0x34d399 })
      );
      pulse.position.set(ox, 1.5, oz);
      pulse.userData = { phase: ci * 0.25 };
      stackGroup.add(pulse);
      pulses.push(pulse);
    });

    // Layer hover/click interaction from HTML legend items
    let activeLayer = -1;
    const legendItems = document.querySelectorAll("[data-arch-layer]");
    legendItems.forEach((item) => {
      const idx = Number(item.getAttribute("data-arch-layer"));
      item.addEventListener("mouseenter", () => {
        activeLayer = idx;
        legendItems.forEach((el) => el.classList.toggle("active", Number(el.getAttribute("data-arch-layer")) === idx));
      });
      item.addEventListener("mouseleave", () => {
        activeLayer = -1;
        legendItems.forEach((el) => el.classList.remove("active"));
      });
      item.addEventListener("click", () => {
        activeLayer = activeLayer === idx ? -1 : idx;
        legendItems.forEach((el) => el.classList.toggle("active", Number(el.getAttribute("data-arch-layer")) === activeLayer));
      });
    });

    // Stage pointer tilt
    const stagePointer = { x: 0, y: 0, tx: 0, ty: 0 };
    container.addEventListener("pointermove", (e) => {
      const rect = container.getBoundingClientRect();
      stagePointer.tx = ((e.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 2;
      stagePointer.ty = ((e.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * 2;
    });
    container.addEventListener("pointerleave", () => {
      stagePointer.tx = 0;
      stagePointer.ty = 0;
    });

    const onResize = () => {
      const s = getSize();
      camera.aspect = s.width / s.height;
      camera.updateProjectionMatrix();
      renderer.setSize(s.width, s.height, false);
    };
    if (typeof ResizeObserver === "function") {
      new ResizeObserver(onResize).observe(container);
    } else {
      global.addEventListener("resize", onResize, { passive: true });
    }

    const clock = new THREE.Clock();
    let rafId = null;

    const animateStage = () => {
      rafId = global.requestAnimationFrame(animateStage);
      if (document.hidden) return;

      const t = clock.getElapsedTime();
      const scrollP = Number(global.__hsScrollProgress || 0);

      stagePointer.x += (stagePointer.tx - stagePointer.x) * 0.07;
      stagePointer.y += (stagePointer.ty - stagePointer.y) * 0.07;

      stackGroup.rotation.y = t * 0.24 + stagePointer.x * 0.45 + scrollP * 1.4;
      stackGroup.rotation.x = stagePointer.y * 0.22;

      const spread = 1 + Math.sin(t * 0.9) * 0.06 + scrollP * 0.14;
      layers.forEach((layer) => {
        const isSelected = activeLayer === layer.index;
        const targetY = layer.baseY * spread + (isSelected ? 0.16 : 0);
        layer.group.position.y += (targetY - layer.group.position.y) * 0.1;

        const targetScale = isSelected ? 1.07 : activeLayer === -1 ? 1.0 : 0.95;
        layer.group.scale.x += (targetScale - layer.group.scale.x) * 0.1;
        layer.group.scale.z += (targetScale - layer.group.scale.z) * 0.1;

        layer.plateMat.opacity = isSelected ? 0.95 : activeLayer === -1 ? 0.78 : 0.45;
        layer.edgeMat.opacity = isSelected ? 1.0 : activeLayer === -1 ? 0.72 : 0.35;
      });

      pulses.forEach((pulse) => {
        const cycle = ((t * 0.45 + pulse.userData.phase) % 1);
        pulse.position.y = 1.55 - cycle * 3.1;
      });

      renderer.render(scene, camera);
    };

    animateStage();

    global.addEventListener("beforeunload", () => {
      if (rafId) global.cancelAnimationFrame(rafId);
      renderer.dispose();
    });
  }

  function bootScenes() {
    const prefersReduced =
      global.matchMedia && global.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced || !global.THREE) return;

    initBackgroundOrAuthScene(global.THREE);
    initArchitectureStage(global.THREE);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootScenes);
  } else {
    bootScenes();
  }
})(window);
