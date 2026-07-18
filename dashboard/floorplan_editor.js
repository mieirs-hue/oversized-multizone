// dashboard/floorplan_editor.js
import * as THREE from 'three';
import { DragControls } from 'three/examples/jsm/controls/DragControls.js';

let floorplanMesh = null;
let handleGroup = new THREE.Group();
let dragControls = null;
window.currentFloorplan = null;

export function loadFloorplan(fpJson) {
  // store canonical floorplan
  window.currentFloorplan = fpJson;
  // remove existing floorplan objects
  const existing = window.scene.getObjectByName('floorplan_root');
  if (existing) window.scene.remove(existing);

  const root = new THREE.Group();
  root.name = 'floorplan_root';

  // draw floors and zones
  (fpJson.floors || []).forEach(floor => {
    const floorGroup = new THREE.Group();
    floorGroup.name = `floor_${floor.id}`;
    const floorZ = floor.z || 0;
    // floor outline
    const floorColor = floor.color || '#2e7d32';
    (floor.zones || []).forEach(zone => {
      const shape = new THREE.Shape(zone.polygon.map(p => new THREE.Vector2(p[0], p[1])));
      const geom = new THREE.ShapeGeometry(shape);
      const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(zone.color || floorColor), opacity: 0.35, transparent: true });
      const mesh = new THREE.Mesh(geom, mat);
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.y = floorZ;
      mesh.name = `zone_${zone.id}`;
      floorGroup.add(mesh);
      // handles for vertices
      zone.polygon.forEach((pt, idx) => {
        const handle = new THREE.Mesh(new THREE.SphereGeometry(0.12, 8, 8), new THREE.MeshStandardMaterial({ color: 0xffb300 }));
        handle.position.set(pt[0], floorZ + 0.05, pt[1]);
        handle.userData = { zoneId: zone.id, floorId: floor.id, idx };
        handle.name = `handle_${zone.id}_${idx}`;
        handleGroup.add(handle);
      });
    });
    root.add(floorGroup);
  });

  // outside zones
  (fpJson.outside || []).forEach(zone => {
    const shape = new THREE.Shape(zone.polygon.map(p => new THREE.Vector2(p[0], p[1])));
    const geom = new THREE.ShapeGeometry(shape);
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(zone.color || '#8bc34a'), opacity: 0.35, transparent: true });
    const mesh = new THREE.Mesh(geom, mat);
    mesh.rotation.x = -Math.PI / 2;
    mesh.position.y = 0;
    mesh.name = `zone_${zone.id}`;
    root.add(mesh);
    zone.polygon.forEach((pt, idx) => {
      const handle = new THREE.Mesh(new THREE.SphereGeometry(0.12, 8, 8), new THREE.MeshStandardMaterial({ color: 0xffb300 }));
      handle.position.set(pt[0], 0.05, pt[1]);
      handle.userData = { zoneId: zone.id, floorId: 'outside', idx };
      handle.name = `handle_${zone.id}_${idx}`;
      handleGroup.add(handle);
    });
  });

  root.add(handleGroup);
  window.scene.add(root);
}

// Enable drag controls for handles
export function enableVertexDragControls(camera = window.mainCamera, domElement = window.renderer.domElement) {
  if (!handleGroup || handleGroup.children.length === 0) return;
  if (dragControls) return;
  const objects = handleGroup.children;
  dragControls = new DragControls(objects, camera, domElement);
  dragControls.addEventListener('dragstart', function (e) {
    window.controls && (window.controls.enabled = false);
  });
  dragControls.addEventListener('dragend', function (e) {
    window.controls && (window.controls.enabled = true);
    // update floorplan model
    const h = e.object;
    const ud = h.userData;
    const x = h.position.x;
    const y = h.position.z;
    // find zone in currentFloorplan and update vertex
    const fp = window.currentFloorplan;
    if (!fp) return;
    let zoneObj = null;
    if (ud.floorId === 'outside') {
      zoneObj = (fp.outside || []).find(z => z.id === ud.zoneId);
    } else {
      const floor = (fp.floors || []).find(f => f.id === ud.floorId);
      if (floor) zoneObj = (floor.zones || []).find(z => z.id === ud.zoneId);
    }
    if (zoneObj) {
      zoneObj.polygon[ud.idx] = [x, y];
      // rebuild visuals
      // remove and reload floorplan visuals
      loadFloorplan(fp);
      // keep edited floorplan in global
      window.currentFloorplan = fp;
    }
  });
}

// Disable drag controls
export function disableVertexDragControls() {
  if (!dragControls) return;
  dragControls.dispose();
  dragControls = null;
}

// Return edited floorplan for saving
export function getEditedFloorplan() {
  return window.currentFloorplan;
}

// Expose functions for sidepanel
window.loadFloorplan = loadFloorplan;
window.enableVertexDragControls = enableVertexDragControls;
window.disableVertexDragControls = disableVertexDragControls;
window.getEditedFloorplan = getEditedFloorplan;
