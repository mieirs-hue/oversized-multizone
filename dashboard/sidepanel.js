async function initSidePanel() {
  let panel = document.getElementById("easy-sidepanel");
  if (!panel) {
    const mount = document.getElementById("sidepanel-mount");
    if (mount) {
      try {
        const response = await fetch("./sidepanel.html");
        if (response.ok) {
          mount.innerHTML = await response.text();
          panel = document.getElementById("easy-sidepanel");
        }
      } catch (error) {
        console.warn("Failed loading sidepanel HTML", error);
      }
    }
  }
  if (!panel) {
    return;
  }

  const postJson = async (path, payload = undefined) => {
    const options = {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    };
    if (payload !== undefined) {
      options.body = JSON.stringify(payload);
    }

    const response = await fetch(path, options);
    if (!response.ok) {
      throw new Error(`Request failed: ${path}`);
    }
    return response.json().catch(() => ({ ok: true }));
  };

  const easyRunButton = document.getElementById("btn-easy-run");
  document.getElementById("btn-start-cal").onclick = () => postJson("/api/calibration/start");
  document.getElementById("btn-stop-cal").onclick = () => postJson("/api/calibration/stop");

  document.getElementById("btn-run-solver").onclick = async () => {
    const json = await postJson("/api/calibration/solve");
    console.log("Solver result", json);
    if (window.loadCalibrationArtifacts) {
      await window.loadCalibrationArtifacts();
    }
    if (window.addCalibrationMarkersToScene && window.scene) {
      window.addCalibrationMarkersToScene(window.scene);
    }
  };

  document.getElementById("btn-apply-transform").onclick = () => {
    return postJson("/api/calibration/apply");
  };

  easyRunButton.onclick = async () => {
    easyRunButton.disabled = true;
    const label = easyRunButton.textContent;
    easyRunButton.textContent = "Running...";
    try {
      await postJson("/api/calibration/easy_run");
      if (window.loadCalibrationArtifacts) {
        await window.loadCalibrationArtifacts();
      }
      if (window.addCalibrationMarkersToScene && window.scene) {
        window.addCalibrationMarkersToScene(window.scene);
      }
    } finally {
      easyRunButton.textContent = label;
      easyRunButton.disabled = false;
    }
  };

  document.getElementById("toggle-overlay").addEventListener("change", (event) => {
    if (window.setCalibrationOverlayVisible) {
      window.setCalibrationOverlayVisible(event.target.checked);
    }
  });

  document.getElementById("toggle-residuals").addEventListener("change", (event) => {
    if (window.setResidualsVisible) {
      window.setResidualsVisible(event.target.checked);
    }
  });

  let editing = false;
  document.getElementById("btn-floor-edit").onclick = () => {
    editing = !editing;
    document.getElementById("btn-floor-edit").textContent = editing ? "Exit Edit" : "Edit Floorplan";
    if (window.setFloorplanEditMode) {
      window.setFloorplanEditMode(editing);
    }
  };

  document.getElementById("btn-floor-save").onclick = async () => {
    const payload = window.getEditedFloorplan ? window.getEditedFloorplan() : null;
    if (!payload) {
      alert("No floorplan edits found");
      return;
    }

    await postJson("/api/floorplan/save", payload);
    alert("Floorplan saved");
  };

  document.getElementById("sp-toggle").onclick = () => {
    panel.classList.toggle("collapsed");
    panel.style.right = panel.classList.contains("collapsed") ? "-320px" : "12px";
  };

  const pollStatus = async () => {
    try {
      const response = await fetch("/api/status");
      if (!response.ok) {
        return;
      }
      const data = await response.json();
      updateStatusDots(data);
    } catch (error) {
      console.warn("Status poll failed", error);
    }
  };

  try {
    const eventWs = new WebSocket(
      (location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/events"
    );

    eventWs.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        updateStatusDots(data);
      } catch (error) {
        console.warn("Status event decode failed", error);
      }
    };

    eventWs.onerror = () => {
      pollStatus();
    };

    eventWs.onclose = () => {
      pollStatus();
    };
  } catch (error) {
    console.warn("Sidepanel websocket failed", error);
    pollStatus();
  }

  setInterval(pollStatus, 3000);

  function updateStatusDots(data) {
    setDot("dot-bridge", data.bridge_online);
    setDot("dot-camera", data.camera_ok);
    setDot("dot-esp-a", data.esp_a_online);
    setDot("dot-esp-b", data.esp_b_online);
  }

  function setDot(id, state) {
    const element = document.getElementById(id);
    element.classList.remove("ok", "warn", "off");
    if (state === true) {
      element.classList.add("ok");
    } else if (state === "warn") {
      element.classList.add("warn");
    } else {
      element.classList.add("off");
    }
  }
}

window.initSidePanel = initSidePanel;