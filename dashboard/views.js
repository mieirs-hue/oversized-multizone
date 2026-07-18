// dashboard/views.js
import * as THREE from 'three';

export function createViews(renderer, scene, mainCamera) {
  const views = {};

  // Top Down (left large)
  const topCam = new THREE.OrthographicCamera(-20, 20, 10, -10, 0.1, 1000);
  topCam.position.set(10, 80, 10);
  topCam.lookAt(10, 0, 5);
  topCam.up.set(0, 0, -1);
  views.top = { camera: topCam, rect: { x: 0, y: 0, w: 0.7, h: 1.0 } };

  // Side Over Both Floors (right top)
  const sideCam = new THREE.PerspectiveCamera(60, 1.0, 0.1, 2000);
  sideCam.position.set(-40, 10, 10);
  sideCam.lookAt(10, 5, 5);
  views.side = { camera: sideCam, rect: { x: 0.7, y: 0.5, w: 0.3, h: 0.5 } };

  // Per Floor Side (right bottom)
  const floorSideCam = new THREE.PerspectiveCamera(60, 1.0, 0.1, 2000);
  floorSideCam.position.set(-25, 5, 10);
  floorSideCam.lookAt(10, 5, 5);
  views.floorSide = { camera: floorSideCam, rect: { x: 0.7, y: 0.0, w: 0.3, h: 0.5 } };

  // Far Zoom Out (overlay full canvas when toggled)
  const farCam = new THREE.PerspectiveCamera(45, 16 / 9, 0.1, 2000);
  farCam.position.set(10, 120, 60);
  farCam.lookAt(10, 5, 0);
  views.far = { camera: farCam, rect: { x: 0, y: 0, w: 1.0, h: 1.0 } };

  function renderAll() {
    renderer.setScissorTest(true);
    const canvas = renderer.domElement;
    const width = canvas.width;
    const height = canvas.height;

    Object.values(views).forEach(v => {
      const { x, y, w, h } = v.rect;
      const vx = Math.floor(x * width);
      const vy = Math.floor(y * height);
      const vw = Math.floor(w * width);
      const vh = Math.floor(h * height);
      renderer.setViewport(vx, vy, vw, vh);
      renderer.setScissor(vx, vy, vw, vh);
      renderer.render(scene, v.camera);
    });

    renderer.setScissorTest(false);
  }

  return { views, renderAll };
}
