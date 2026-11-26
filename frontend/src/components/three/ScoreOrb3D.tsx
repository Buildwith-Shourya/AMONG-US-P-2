import { useEffect, useRef } from "react";
import * as THREE from "three";

interface ScoreOrb3DProps {
  score: number;
  grade?: string;
  label?: string;
}

export function ScoreOrb3D({ score, grade = "", label = "ATS SCORE" }: ScoreOrb3DProps) {
  const mountRef = useRef<HTMLDivElement>(null);

  const accentHex = score >= 80 ? 0x10b981 : score >= 60 ? 0xf59e0b : 0xf43f5e;
  const accentCss = score >= 80 ? "#6ee7b7" : score >= 60 ? "#fcd34d" : "#fda4af";

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    let renderer: THREE.WebGLRenderer | null = null;
    let rafId = 0;

    try {
      const size = 180;
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 50);
      camera.position.z = 4.2;

      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(size, size);
      el.appendChild(renderer.domElement);

      const coreGeo = new THREE.IcosahedronGeometry(0.95, 1);
      const coreMat = new THREE.MeshBasicMaterial({
        color: accentHex,
        wireframe: true,
        transparent: true,
        opacity: 0.38,
      });
      const core = new THREE.Mesh(coreGeo, coreMat);
      scene.add(core);

      const ringGeo1 = new THREE.TorusGeometry(1.25, 0.025, 12, 72);
      const ringMat1 = new THREE.MeshBasicMaterial({
        color: accentHex,
        transparent: true,
        opacity: 0.78,
      });
      const ring1 = new THREE.Mesh(ringGeo1, ringMat1);
      scene.add(ring1);

      const ringGeo2 = new THREE.TorusGeometry(1.42, 0.015, 12, 72);
      const ringMat2 = new THREE.MeshBasicMaterial({
        color: 0x22d3ee,
        transparent: true,
        opacity: 0.48,
      });
      const ring2 = new THREE.Mesh(ringGeo2, ringMat2);
      ring2.rotation.x = Math.PI / 3;
      scene.add(ring2);

      const clock = new THREE.Clock();
      const animate = () => {
        rafId = requestAnimationFrame(animate);
        const t = clock.getElapsedTime();
        core.rotation.y = t * 0.45;
        core.rotation.x = t * 0.25;
        ring1.rotation.z = t * 0.65;
        ring1.rotation.x = Math.sin(t * 0.5) * 0.4;
        ring2.rotation.y = -t * 0.55;
        renderer?.render(scene, camera);
      };
      animate();

      return () => {
        cancelAnimationFrame(rafId);
        coreGeo.dispose();
        coreMat.dispose();
        ringGeo1.dispose();
        ringMat1.dispose();
        ringGeo2.dispose();
        ringMat2.dispose();
        if (renderer) {
          renderer.dispose();
          if (renderer.domElement.parentNode === el) {
            el.removeChild(renderer.domElement);
          }
        }
      };
    } catch {
      return undefined;
    }
  }, [accentHex]);

  return (
    <div className="score-orb-wrap">
      <div ref={mountRef} style={{ width: 180, height: 180 }} />
      <div className="score-orb-center">
        <span style={{ fontSize: "0.68rem", color: "var(--text-secondary)", fontWeight: 700, letterSpacing: "0.08em" }}>
          {label}
        </span>
        <span style={{ fontSize: "2.35rem", fontWeight: 800, fontFamily: "var(--font-display)", color: accentCss, lineHeight: 1.05 }}>
          {score}
        </span>
        {grade && (
          <span className="pill" style={{ marginTop: 2, padding: "2px 8px", background: "rgba(6,8,20,0.78)", border: `1px solid ${accentCss}`, color: accentCss }}>
            Grade {grade}
          </span>
        )}
      </div>
    </div>
  );
}
