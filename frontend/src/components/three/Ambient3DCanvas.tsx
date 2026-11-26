import { useEffect, useRef } from "react";
import * as THREE from "three";

export function Ambient3DCanvas() {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer | null = null;
    let rafId = 0;

    try {
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(
        55,
        window.innerWidth / Math.max(1, window.innerHeight),
        0.1,
        100
      );
      camera.position.z = 16;

      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "low-power" });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
      renderer.setSize(window.innerWidth, window.innerHeight);
      container.appendChild(renderer.domElement);

      // Particle field
      const count = 420;
      const positions = new Float32Array(count * 3);
      const colors = new Float32Array(count * 3);
      const c1 = new THREE.Color("#6366f1");
      const c2 = new THREE.Color("#22d3ee");

      for (let i = 0; i < count; i++) {
        positions[i * 3] = (Math.random() - 0.5) * 38;
        positions[i * 3 + 1] = (Math.random() - 0.5) * 24;
        positions[i * 3 + 2] = (Math.random() - 0.5) * 18;
        const mix = c1.clone().lerp(c2, Math.random());
        colors[i * 3] = mix.r;
        colors[i * 3 + 1] = mix.g;
        colors[i * 3 + 2] = mix.b;
      }

      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
      geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));

      const mat = new THREE.PointsMaterial({
        size: 0.085,
        vertexColors: true,
        transparent: true,
        opacity: 0.65,
      });
      const points = new THREE.Points(geo, mat);
      scene.add(points);

      // Subtle background wireframe icosahedron
      const wireGeo = new THREE.IcosahedronGeometry(5.5, 1);
      const wireMat = new THREE.MeshBasicMaterial({
        color: "#4f46e5",
        wireframe: true,
        transparent: true,
        opacity: 0.08,
      });
      const wireMesh = new THREE.Mesh(wireGeo, wireMat);
      wireMesh.position.set(7.5, -2.2, -5);
      scene.add(wireMesh);

      let mouseX = 0;
      let mouseY = 0;
      const onPointerMove = (e: PointerEvent) => {
        mouseX = (e.clientX / window.innerWidth - 0.5) * 1.4;
        mouseY = (e.clientY / window.innerHeight - 0.5) * 1.0;
      };
      window.addEventListener("pointermove", onPointerMove);

      const onResize = () => {
        if (!renderer) return;
        camera.aspect = window.innerWidth / Math.max(1, window.innerHeight);
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      };
      window.addEventListener("resize", onResize);

      const clock = new THREE.Clock();
      const animate = () => {
        rafId = requestAnimationFrame(animate);
        const t = clock.getElapsedTime();
        points.rotation.y = t * 0.025 + mouseX * 0.08;
        points.rotation.x = mouseY * 0.06;
        wireMesh.rotation.y = t * 0.08;
        wireMesh.rotation.x = t * 0.04;
        renderer?.render(scene, camera);
      };
      animate();

      return () => {
        cancelAnimationFrame(rafId);
        window.removeEventListener("pointermove", onPointerMove);
        window.removeEventListener("resize", onResize);
        geo.dispose();
        mat.dispose();
        wireGeo.dispose();
        wireMat.dispose();
        if (renderer) {
          renderer.dispose();
          if (renderer.domElement.parentNode === container) {
            container.removeChild(renderer.domElement);
          }
        }
      };
    } catch {
      return undefined;
    }
  }, []);

  return <div ref={containerRef} className="ambient-3d-bg" aria-hidden="true" />;
}
