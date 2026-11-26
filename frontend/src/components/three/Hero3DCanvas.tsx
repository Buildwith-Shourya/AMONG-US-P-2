import { useEffect, useRef, useState } from "react";
import * as THREE from "three";

function createResumeTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 680;
  const ctx = canvas.getContext("2d")!;

  // Card background
  const grad = ctx.createLinearGradient(0, 0, 512, 680);
  grad.addColorStop(0, "#0f172a");
  grad.addColorStop(1, "#111b38");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 680);

  // Outer glowing border
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 5;
  ctx.strokeRect(10, 10, 492, 660);

  // Header block
  ctx.fillStyle = "#f8fafc";
  ctx.font = "bold 30px sans-serif";
  ctx.fillText("ARJUN MEHTA", 36, 68);

  ctx.fillStyle = "#22d3ee";
  ctx.font = "600 17px sans-serif";
  ctx.fillText("Backend Engineer • Python & FastAPI", 36, 98);

  // ATS 94% badge
  ctx.fillStyle = "rgba(16, 185, 129, 0.22)";
  ctx.fillRect(352, 38, 124, 42);
  ctx.strokeStyle = "#10b981";
  ctx.lineWidth = 2;
  ctx.strokeRect(352, 38, 124, 42);
  ctx.fillStyle = "#6ee7b7";
  ctx.font = "bold 20px monospace";
  ctx.fillText("ATS 94%", 368, 66);

  // Divider
  ctx.fillStyle = "rgba(99, 102, 241, 0.55)";
  ctx.fillRect(36, 122, 440, 2);

  // Section 1: Summary
  ctx.fillStyle = "#818cf8";
  ctx.font = "bold 15px sans-serif";
  ctx.fillText("PROFESSIONAL SUMMARY", 36, 158);
  const drawBar = (x: number, y: number, w: number, h = 11, color = "rgba(226, 232, 240, 0.34)") => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  };
  drawBar(36, 174, 425);
  drawBar(36, 194, 390);
  drawBar(36, 214, 310);

  // Section 2: Skill chips
  ctx.fillStyle = "#818cf8";
  ctx.font = "bold 15px sans-serif";
  ctx.fillText("VERIFIED KEYWORDS", 36, 260);
  const skills = ["Python", "FastAPI", "MongoDB", "Docker", "AWS", "Redis"];
  let sx = 36;
  let sy = 276;
  skills.forEach((sk) => {
    const w = sk.length * 11 + 26;
    ctx.fillStyle = "rgba(34, 211, 238, 0.16)";
    ctx.fillRect(sx, sy, w, 28);
    ctx.strokeStyle = "rgba(34, 211, 238, 0.55)";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(sx, sy, w, 28);
    ctx.fillStyle = "#a5f3fc";
    ctx.font = "600 14px monospace";
    ctx.fillText(sk, sx + 12, sy + 19);
    sx += w + 10;
    if (sx > 410) {
      sx = 36;
      sy += 38;
    }
  });

  // Section 3: Impact bullets
  ctx.fillStyle = "#818cf8";
  ctx.font = "bold 15px sans-serif";
  ctx.fillText("EXPERIENCE & METRICS", 36, 388);
  [412, 444, 476, 514, 546, 578].forEach((y, idx) => {
    ctx.fillStyle = "#10b981";
    ctx.beginPath();
    ctx.arc(42, y + 5, 4, 0, Math.PI * 2);
    ctx.fill();
    drawBar(58, y, idx % 2 === 0 ? 405 : 355, 11, idx % 3 === 0 ? "rgba(110, 231, 183, 0.45)" : "rgba(226, 232, 240, 0.32)");
  });

  // Footer
  ctx.fillStyle = "#64748b";
  ctx.font = "13px monospace";
  ctx.fillText("SINGLE-COLUMN • PARSER SAFE • 100% ATS READY", 36, 636);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function Hero3DCanvas() {
  const mountRef = useRef<HTMLDivElement>(null);
  const [webglFailed, setWebglFailed] = useState(false);

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    let renderer: THREE.WebGLRenderer | null = null;
    let rafId = 0;

    try {
      const width = el.clientWidth || 520;
      const height = el.clientHeight || 450;

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
      camera.position.set(0, 0.1, 6.2);

      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(width, height);
      el.appendChild(renderer.domElement);

      // Lights
      const ambient = new THREE.AmbientLight(0xffffff, 1.1);
      scene.add(ambient);
      const keyLight = new THREE.PointLight(0x22d3ee, 28, 25);
      keyLight.position.set(3.5, 3.2, 4.5);
      scene.add(keyLight);
      const rimLight = new THREE.PointLight(0x6366f1, 24, 25);
      rimLight.position.set(-3.8, -2.5, 3.5);
      scene.add(rimLight);

      // Main 3D Resume Group
      const group = new THREE.Group();
      scene.add(group);

      const resumeTex = createResumeTexture();
      const cardGeo = new THREE.BoxGeometry(2.35, 3.12, 0.08);
      const edgeMat = new THREE.MeshStandardMaterial({
        color: 0x1e293b,
        metalness: 0.7,
        roughness: 0.25,
      });
      const faceMat = new THREE.MeshStandardMaterial({
        map: resumeTex,
        roughness: 0.28,
        metalness: 0.15,
      });
      const cardMesh = new THREE.Mesh(cardGeo, [
        edgeMat,
        edgeMat,
        edgeMat,
        edgeMat,
        faceMat,
        edgeMat,
      ]);
      group.add(cardMesh);

      // Sweeping ATS Laser Scanner Bar
      const laserGeo = new THREE.BoxGeometry(2.62, 0.045, 0.16);
      const laserMat = new THREE.MeshBasicMaterial({
        color: 0x22d3ee,
        transparent: true,
        opacity: 0.92,
      });
      const laserBar = new THREE.Mesh(laserGeo, laserMat);
      laserBar.position.z = 0.06;
      group.add(laserBar);

      // Holographic glow plane behind laser
      const glowGeo = new THREE.PlaneGeometry(2.46, 0.36);
      const glowMat = new THREE.MeshBasicMaterial({
        color: 0x22d3ee,
        transparent: true,
        opacity: 0.16,
        side: THREE.DoubleSide,
      });
      const laserGlow = new THREE.Mesh(glowGeo, glowMat);
      laserGlow.position.z = 0.07;
      group.add(laserGlow);

      // Orbiting wireframe rings
      const ring1Geo = new THREE.TorusGeometry(2.25, 0.015, 16, 100);
      const ring1Mat = new THREE.MeshBasicMaterial({
        color: 0x6366f1,
        transparent: true,
        opacity: 0.45,
      });
      const ring1 = new THREE.Mesh(ring1Geo, ring1Mat);
      ring1.rotation.x = Math.PI / 2.6;
      ring1.rotation.y = 0.35;
      scene.add(ring1);

      const ring2Geo = new THREE.TorusGeometry(2.58, 0.012, 16, 100);
      const ring2Mat = new THREE.MeshBasicMaterial({
        color: 0x22d3ee,
        transparent: true,
        opacity: 0.32,
      });
      const ring2 = new THREE.Mesh(ring2Geo, ring2Mat);
      ring2.rotation.x = -Math.PI / 3.1;
      ring2.rotation.z = 0.5;
      scene.add(ring2);

      // Floating skill crystal nodes
      const nodeGeo = new THREE.OctahedronGeometry(0.14, 0);
      const nodeMat1 = new THREE.MeshStandardMaterial({
        color: 0x22d3ee,
        emissive: 0x0ea5e9,
        emissiveIntensity: 0.65,
        metalness: 0.5,
        roughness: 0.2,
      });
      const nodeMat2 = new THREE.MeshStandardMaterial({
        color: 0x10b981,
        emissive: 0x059669,
        emissiveIntensity: 0.65,
        metalness: 0.5,
        roughness: 0.2,
      });
      const nodes: { mesh: THREE.Mesh; radius: number; speed: number; offset: number; yAmp: number }[] = [];
      for (let i = 0; i < 6; i++) {
        const mesh = new THREE.Mesh(nodeGeo, i % 2 === 0 ? nodeMat1 : nodeMat2);
        scene.add(mesh);
        nodes.push({
          mesh,
          radius: 1.95 + (i % 3) * 0.32,
          speed: 0.45 + i * 0.08,
          offset: (i * Math.PI) / 3,
          yAmp: 0.65 + (i % 2) * 0.45,
        });
      }

      // Pointer interactive tilt
      let targetRotX = 0;
      let targetRotY = -0.18;
      const onPointerMove = (e: PointerEvent) => {
        const rect = el.getBoundingClientRect();
        const nx = (e.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
        const ny = (e.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
        targetRotY = nx * 0.72;
        targetRotX = -ny * 0.48;
      };
      const onPointerLeave = () => {
        targetRotX = 0;
        targetRotY = -0.18;
      };
      el.addEventListener("pointermove", onPointerMove);
      el.addEventListener("pointerleave", onPointerLeave);

      const onResize = () => {
        if (!renderer || !el) return;
        const w = el.clientWidth || 520;
        const h = el.clientHeight || 450;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
      };
      const ro = new ResizeObserver(onResize);
      ro.observe(el);

      const clock = new THREE.Clock();
      const animate = () => {
        rafId = requestAnimationFrame(animate);
        const t = clock.getElapsedTime();

        group.rotation.y += (targetRotY + Math.sin(t * 0.7) * 0.1 - group.rotation.y) * 0.07;
        group.rotation.x += (targetRotX + Math.cos(t * 0.6) * 0.05 - group.rotation.x) * 0.07;
        group.position.y = Math.sin(t * 1.35) * 0.12;

        // Sweep laser vertically across resume
        const scanY = Math.sin(t * 1.45) * 1.42;
        laserBar.position.y = scanY;
        laserGlow.position.y = scanY;

        ring1.rotation.z = t * 0.22;
        ring2.rotation.y = -t * 0.18;

        nodes.forEach((n) => {
          const angle = t * n.speed + n.offset;
          n.mesh.position.set(
            Math.cos(angle) * n.radius,
            Math.sin(angle * 1.3) * n.yAmp,
            Math.sin(angle) * 0.9
          );
          n.mesh.rotation.x = t * 1.1;
          n.mesh.rotation.y = t * 0.9;
        });

        renderer?.render(scene, camera);
      };
      animate();

      return () => {
        cancelAnimationFrame(rafId);
        ro.disconnect();
        el.removeEventListener("pointermove", onPointerMove);
        el.removeEventListener("pointerleave", onPointerLeave);
        cardGeo.dispose();
        edgeMat.dispose();
        faceMat.dispose();
        resumeTex.dispose();
        laserGeo.dispose();
        laserMat.dispose();
        glowGeo.dispose();
        glowMat.dispose();
        ring1Geo.dispose();
        ring1Mat.dispose();
        ring2Geo.dispose();
        ring2Mat.dispose();
        nodeGeo.dispose();
        nodeMat1.dispose();
        nodeMat2.dispose();
        if (renderer) {
          renderer.dispose();
          if (renderer.domElement.parentNode === el) {
            el.removeChild(renderer.domElement);
          }
        }
      };
    } catch {
      setWebglFailed(true);
      return undefined;
    }
  }, []);

  if (webglFailed) {
    return (
      <div className="hero-canvas-wrap" style={{ display: "grid", placeItems: "center", padding: 32 }}>
        <div className="glass-card" style={{ padding: 28, textAlign: "center" }}>
          <div className="pill pill-cyan" style={{ marginBottom: 10 }}>ATS SCORE: 94%</div>
          <h3>Holographic ATS Scanner</h3>
          <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
            Single-column ATS parsing + keyword matching ready.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="hero-canvas-wrap">
      <div ref={mountRef} style={{ width: "100%", height: "100%", cursor: "grab" }} />
      <div className="hero-overlay-chip">
        <span>Interactive 3D ATS Hologram — Move cursor to tilt</span>
        <span className="pill pill-green" style={{ padding: "2px 8px" }}>Three.js WebGL</span>
      </div>
    </div>
  );
}
