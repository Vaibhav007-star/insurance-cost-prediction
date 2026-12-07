import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

export function initInsurance3D({ canvas, fallback, points }) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  } catch (err) {
    fallback.classList.remove('hidden');
    return { updateQuoteBeacon: () => {} };
  }

  const wrap = canvas.parentElement;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(48, wrap.clientWidth / wrap.clientHeight, 0.1, 100);
  camera.position.set(2.1, 1.55, 2.2);

  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.autoRotate = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  controls.autoRotateSpeed = 0.4;

  const grid = new THREE.GridHelper(2.0, 10, 0x6366f1, 0x1e2233);
  grid.position.y = -0.7;
  scene.add(grid);

  const positions = new Float32Array(points.length * 3);
  const colors = new Float32Array(points.length * 3);
  const cSmoker = new THREE.Color(0xf43f5e);
  const cNon = new THREE.Color(0x10b981);

  points.forEach((p, i) => {
    const x = ((p.age - 18) / 46 - 0.5) * 1.7;
    const z = ((p.bmi - 15) / 38 - 0.5) * 1.7;
    const y = -0.7 + Math.min(1.4, (p.charges / 64000) * 1.4);
    positions[i * 3] = x;
    positions[i * 3 + 1] = y;
    positions[i * 3 + 2] = z;

    const c = p.smoker === 'yes' ? cSmoker : cNon;
    colors[i * 3] = c.r;
    colors[i * 3 + 1] = c.g;
    colors[i * 3 + 2] = c.b;
  });

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const mat = new THREE.PointsMaterial({ size: 0.04, vertexColors: true, transparent: true, opacity: 0.85 });
  scene.add(new THREE.Points(geo, mat));

  const beacon = new THREE.Mesh(
    new THREE.SphereGeometry(0.08, 18, 18),
    new THREE.MeshBasicMaterial({ color: 0xfacc15 })
  );
  scene.add(beacon);

  function updateQuoteBeacon(age, bmi, charges) {
    const x = ((age - 18) / 46 - 0.5) * 1.7;
    const z = ((bmi - 15) / 38 - 0.5) * 1.7;
    const y = -0.7 + Math.min(1.4, (charges / 64000) * 1.4);
    beacon.position.set(x, y, z);
  }

  window.addEventListener('resize', () => {
    if (!wrap.clientWidth || !wrap.clientHeight) return;
    camera.aspect = wrap.clientWidth / wrap.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  });

  function animate() {
    requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
  }
  animate();

  return { updateQuoteBeacon };
}
