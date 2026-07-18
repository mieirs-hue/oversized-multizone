// dashboard/app.js
// Main dashboard bootstrap: scene, cameras, multi-view, floorplan, zones, avatars, and UI hooks.

import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { createViews } from './views.js';
import './sidepanel.js'; // ensures sidepanel is loaded
import './startstop.js'; // ensures start/stop wiring is available
import { loadFloorplan, enableVertexDragControls, disableVertexDragControls } from './floorplan_editor.js';

window.scene = null;
window.mainCamera = null;
window.renderer = null;
window.controls = null;
window.viewsManager = null;

// Basic scene init
export function initDashboard(containerId = 'canvas-container') {
  const container = document.getElementById(containerId) || document.body;
  const width = container.clientWidth || window.innerWidth;
  const height = container.clientHeight || window.innerHeight;

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(width, height);
  renderer.setPixelRatio(window.devicePixelRatio || 1);
  renderer.domElement.id = 'main-canvas';
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0f10);

  // Main camera (used for controls and recentering)
  const mainCamera = new THREE.PerspectiveCamera(60, width / height, 0.1, 2000);
  mainCamera.position.set(10, 40, 40);
  mainCamera.lookAt(10, 0, 5);

  // Lights
  const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0.8);
  hemi.position.set(0, 200, 0);
  scene.add(hemi);
  const dir = new THREE.DirectionalLight(0xffffff, 0.6);
  dir.position.set(-50, 100, -50);
  scene.add(dir);

  // Orbit controls for interactive view
  const controls = new OrbitControls(mainCamera, renderer.domElement);
  controls.target.set(10, 0, 5);
  controls.update();

  // Expose globals
  window.scene = scene;
  window.mainCamera = mainCamera;
  window.renderer = renderer;
  window.controls = controls;

  // Create multi-view manager
  const { views, renderAll } = createViews(renderer, scene, mainCamera);
  window.views = views;
  window.renderAllViews = renderAll;

  // Load floorplan and create zone meshes and avatars
  (async () => {
    await reloadFloorplan();
    initZoneMeshesAndAvatars();
  })();

  // WebSocket events for telemetry and zone events
  initEventStream();

  // Resize handling
  window.addEventListener('resize', () => {
    const w = container.clientWidth || window.innerWidth;
    const h = container.clientHeight || window.innerHeight;
    renderer.setSize(w, h);
    mainCamera.aspect = w / h;
    mainCamera.updateProjectionMatrix();
  });

  // Render loop
  function animate() {
    requestAnimationFrame(animate);
    controls.update();
    renderAll();
  }

  function renderAll() {
    // default: render top view full canvas if no split; otherwise render all views
    renderAllViews();
  }

  animate();

  // Initialize sidepanel and start/stop wiring if available
  if (window.initSidePanel) window.initSidePanel();
  if (window.initStartStop) window.initStartStop();
}

// Helper: recenter map to building centroid and optional zoom
window.recenterMap = function (opts = { x: 10, y: 5, z: 0, zoom: 1.0 }) {
  const cam = window.mainCamera;
  if (!cam) return;
  // Smooth tween would be nicer; immediate set for reliability
  cam.position.set(opts.x, opts.y + 30 * opts.zoom, opts.z + 30 * opts.zoom);
  cam.lookAt(opts.x, opts.z, opts.y);
  window.controls && window.controls.update();
};

// Reload floorplan from server and call floorplan loader
window.reloadFloorplan = async function () {
  try {
    const resp = await fetch('/api/floorplan');
    if (!resp.ok) return;
    const fp = await resp.json();
    loadFloorplan(fp);
    // rebuild zone meshes and avatars
    initZoneMeshesAndAvatars();
  } catch (e) {
    console.warn('reloadFloorplan failed', e);
  }
};

// Create zone meshes and avatar groups from loaded floorplan
function initZoneMeshesAndAvatars() {
  // remove existing zone and avatar groups
  const existingZones = window.scene.getObjectByName('zones_root');
  if (existingZones) window.scene.remove(existingZones);
  const root = new THREE.Group();
  root.name = 'zones_root';

  // floorplan is stored by floorplan_editor as window.currentFloorplan
  const fp = window.currentFloorplan;
  if (!fp) {
    window.scene.add(root);
    return;
  }

  // helper to create polygon mesh
  function createZoneMesh(polygon, color, floorZ = 0, id) {
    const shape = new THREE.Shape(polygon.map(p => new THREE.Vector2(p[0], p[1])));
    const geom = new THREE.ShapeGeometry(shape);
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(color), opacity: 0.35, transparent: true });
    const mesh = new THREE.Mesh(geom, mat);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.set(0, floorZ, 0);
    mesh.name = `zone_${id}`;
    return mesh;
  }

  // create avatars placeholder per zone
  function createAvatarGroup(zoneId, color) {
    const g = new THREE.Group();
    g.name = `avatars_${zoneId}`;
    // simple low-poly avatar: cylinder + sphere
    const body = new THREE.CylinderGeometry(0.4, 0.4, 1.6, 8);
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(color), emissive: 0x000000, opacity: 0.95, transparent: true });
    const bodyMesh = new THREE.Mesh(body, mat);
    bodyMesh.position.y = 0.8;
    const head = new THREE.SphereGeometry(0.35, 8, 8);
    const headMesh = new THREE.Mesh(head, mat);
    headMesh.position.y = 1.8;
    g.add(bodyMesh);
    g.add(headMesh);
    g.visible = false;
    return g;
  }

  // floors
  (fp.floors || []).forEach(floor => {
    const floorZ = floor.z || 0;
    (floor.zones || []).forEach(zone => {
      const mesh = createZoneMesh(zone.polygon, zone.color || '#ffb300', floorZ, zone.id);
      root.add(mesh);
      // centroid for avatar placement
      const centroid = polygonCentroid(zone.polygon);
      const avatar = createAvatarGroup(zone.id, zone.color || '#ffb300');
      avatar.position.set(centroid[0], floorZ + 0.1, centroid[1]);
      root.add(avatar);
    });
  });

  // outside zones
  (fp.outside || []).forEach(zone => {
    const mesh = createZoneMesh(zone.polygon, zone.color || '#8bc34a', 0, zone.id);
    root.add(mesh);
    const centroid = polygonCentroid(zone.polygon);
    const avatar = createAvatarGroup(zone.id, zone.color || '#8bc34a');
    avatar.position.set(centroid[0], 0.1, centroid[1]);
    root.add(avatar);
  });

  window.scene.add(root);
}

// Utility: polygon centroid (simple average)
function polygonCentroid(poly) {
  let x = 0, y = 0;
  poly.forEach(p => { x += p[0]; y += p[1]; });
  return [x / poly.length, y / poly.length];
}

// Called by websocket zone events
window.setZoneOccupied = function (zoneId, occupied) {
  const avatarGroup = window.scene.getObjectByName(`avatars_${zoneId}`);
  if (!avatarGroup) return;
  avatarGroup.visible = !!occupied;
  avatarGroup.traverse(m => {
    if (m.material) {
      if (occupied) {
        m.material.emissive && m.material.emissive.setHex(0x44ff44);
        m.material.opacity = 1.0;
      } else {
        m.material.emissive && m.material.emissive.setHex(0x000000);
        m.material.opacity = 0.25;
      }
    }
  });
};

// Toggle overlay and residuals (hooks used by sidepanel)
window.setCalibrationOverlayVisible = function (v) {
  const root = window.scene.getObjectByName('zones_root');
  if (!root) return;
  root.traverse(o => { if (o.name && o.name.startsWith('zone_')) o.visible = !!v; });
};
window.setResidualsVisible = function (v) {
  // residuals are drawn as lines named 'cal_residual_line'
  const existing = window.scene.getObjectByName('cal_residual_line');
  if (existing) existing.visible = !!v;
};

window.setFloorplanEditMode = function (enabled) {
  if (enabled) {
    enableVertexDragControls();
  } else {
    disableVertexDragControls();
  }
};

window.getEditedFloorplan = function () {
  return window.currentFloorplan;
};

window.updateScoreboard = function (scores = {}) {
  const rows = document.querySelectorAll('#scoreboard-list .status-row');
  if (!rows.length) return;
  let idx = 0;
  for (const [zoneId, value] of Object.entries(scores)) {
    if (idx >= rows.length) break;
    rows[idx].textContent = `${zoneId}: ${value}`;
    idx += 1;
  }
};

// WebSocket event stream initialization
function initEventStream() {
  const proto = (location.protocol === 'https:') ? 'wss://' : 'ws://';
  const wsUrl = proto + location.host + '/events';
  let ws;
  try {
    ws = new WebSocket(wsUrl);
    ws.onopen = () => console.log('events websocket open', wsUrl);
    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        handleEvent(data);
      } catch (e) { /* ignore */ }
    };
    ws.onclose = () => setTimeout(initEventStream, 2000);
  } catch (e) {
    console.warn('Event stream init failed', e);
  }
}

function handleEvent(data) {
  if (!data) return;
  if (data.event === 'zone.occupancy') {
    window.setZoneOccupied && window.setZoneOccupied(data.zone, data.occupied);
  } else if (data.event === 'score.update') {
    // update scoreboard UI if present
    if (window.updateScoreboard) window.updateScoreboard(data.scores);
  } else if (data.event === 'camera.health') {
    // optional: update camera status dot
    const dot = document.getElementById('dot-camera');
    if (dot) dot.classList.toggle('ok', data.frame_ok === true);
  } else if (data.event === 'bridge.status') {
    const dot = document.getElementById('dot-bridge');
    if (dot) dot.classList.toggle('ok', data.online === true);
  }
}

// Initialize automatically when script loaded in browser
document.addEventListener('DOMContentLoaded', () => {
  initDashboard('canvas-container');
});
