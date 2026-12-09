const app = document.getElementById("app");
const pageTitle = document.getElementById("pageTitle");
const state = { stream: null, capturedBlob: null, uploadFile: null };

function toast(message) {
  const region = document.getElementById("toastRegion");
  const item = document.createElement("div");
  item.className = "toast";
  item.textContent = message;
  region.appendChild(item);
  setTimeout(() => item.remove(), 3500);
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  let apiKey = sessionStorage.getItem("currency_api_key");
  if (!apiKey) {
    apiKey = window.prompt("Enter the local API key configured by the server:");
    if (apiKey) sessionStorage.setItem("currency_api_key", apiKey);
  }
  if (apiKey) headers.set("X-API-Key", apiKey);
  const response = await fetch(path, { ...options, headers });
  let payload = null;
  try {
    payload = await response.json();
  } catch (_) {}
  if (!response.ok) {
    throw new Error(payload?.detail || `Request failed (${response.status})`);
  }
  return payload;
}

async function downloadAuthenticatedFile(path, filename) {
  const apiKey = sessionStorage.getItem("currency_api_key");
  if (!apiKey) {
    toast("Enter the local API key before downloading.");
    return;
  }
  const response = await fetch(path, { headers: { "X-API-Key": apiKey } });
  if (!response.ok) {
    throw new Error(`Download failed (${response.status})`);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function loadAuthenticatedPreview(path, elementId) {
  const apiKey = sessionStorage.getItem("currency_api_key");
  if (!apiKey) return;
  const response = await fetch(path, { headers: { "X-API-Key": apiKey } });
  if (!response.ok) return;
  const blob = await response.blob();
  const element = document.getElementById(elementId);
  if (element) element.src = URL.createObjectURL(blob);
}

function escapeHtml(value) {
  const node = document.createElement("div");
  node.textContent = value == null ? "" : String(value);
  return node.innerHTML;
}

function assessmentClass(value) {
  if (value === "LIKELY_MATCH") return "status-likely";
  if (value === "POTENTIAL_MISMATCH") return "status-mismatch";
  return "status-inconclusive";
}

function formatAssessment(value) {
  return (value || "INCONCLUSIVE").replaceAll("_", " ");
}

function setActive(page) {
  document.querySelectorAll(".nav-list a").forEach((link) => {
    link.classList.toggle("active", link.dataset.page === page);
  });
  document.querySelector(".sidebar").classList.remove("open");
}

function historyRows(items) {
  if (!items.length) return `<div class="empty-state">No scan records found</div>`;
  return `<div class="table-wrap"><table class="data-table">
    <thead><tr><th>Scan ID</th><th>Media</th><th>Assessment</th><th>Date</th><th>Status</th><th></th></tr></thead>
    <tbody>${items.map((item) => `
      <tr>
        <td>${escapeHtml(item.scan_id.slice(0, 8))}</td>
        <td>${escapeHtml(item.media_type)}</td>
        <td><span class="status-pill ${assessmentClass(item.overall_result)}">${formatAssessment(item.overall_result)}</span></td>
        <td>${new Date(item.created_at).toLocaleString()}</td>
        <td>${escapeHtml(item.processing_status)}</td>
        <td><div class="table-actions">
          <button class="secondary-button" onclick="location.hash='#analysis/${item.scan_id}'">View</button>
          <button class="secondary-button" onclick="downloadAuthenticatedFile('/api/v1/scans/${item.scan_id}/report','currency-${item.scan_id.slice(0,8)}.pdf')">Report</button>
        </div></td>
      </tr>`).join("")}</tbody></table></div>`;
}

async function renderDashboard() {
  pageTitle.textContent = "Dashboard";
  setActive("dashboard");
  app.innerHTML = `<div class="stats-grid" id="stats"><article class="card stat-card">Loading statistics…</article></div>
    <div class="grid-2" id="dashboardActivity"></div>`;
  try {
    const [stats, history] = await Promise.all([
      api("/api/v1/dashboard/stats"),
      api("/api/v1/scans?page=1&page_size=5"),
    ]);
    document.getElementById("stats").innerHTML = `
      <article class="card stat-card"><span>Total scans</span><strong>${stats.total_scans}</strong><small>All uploaded media</small></article>
      <article class="card stat-card"><span>Likely match</span><strong>${stats.likely_match_count}</strong><small>Experimental evidence</small></article>
      <article class="card stat-card"><span>Potential mismatch</span><strong>${stats.potential_mismatch_count}</strong><small>Not authenticity proof</small></article>
      <article class="card stat-card"><span>Inconclusive</span><strong>${stats.inconclusive_count}</strong><small>Insufficient evidence</small></article>`;
    document.getElementById("dashboardActivity").innerHTML = `
      <article class="card"><div class="card-header"><strong>Quick actions</strong></div><div class="card-body grid-3">
        <button class="primary-button" onclick="location.hash='#upload'">Upload media</button>
        <button class="secondary-button" onclick="location.hash='#camera'">Open camera</button>
        <button class="secondary-button" onclick="location.hash='#history'">View history</button>
      </div></article>
      <article class="card"><div class="card-header"><strong>Recent activity</strong></div><div class="card-body">${historyRows(history.items)}</div></article>`;
  } catch (error) {
    app.innerHTML = `<div class="alert alert-error">${escapeHtml(error.message)}</div>`;
  }
}

async function renderUpload() {
  pageTitle.textContent = "Upload & analyse";
  setActive("upload");
  app.innerHTML = `
    <div class="grid-2">
      <article class="card"><div class="card-header"><strong>Select media</strong></div><div class="card-body">
        <div class="upload-zone" id="uploadZone">
          <div><div class="upload-icon">↑</div><h3>Drop a file here</h3>
            <p>JPG, JPEG, PNG, WEBP, BMP, PDF, MP4, MOV or AVI</p>
            <input type="file" id="fileInput" accept=".jpg,.jpeg,.png,.webp,.bmp,.pdf,.mp4,.mov,.avi" hidden>
            <button class="secondary-button" id="browseButton">Browse files</button>
          </div>
        </div>
        <div id="fileInfo"></div>
        <div id="uploadProgress" hidden><div class="progress"><span></span></div><p>Processing media…</p></div>
        <button class="primary-button" id="processButton" disabled style="margin-top:14px;width:100%">Upload & analyse</button>
        <div id="uploadError"></div>
      </div></article>
      <article class="card"><div class="card-header"><strong>Preview</strong></div><div class="card-body" id="preview"><div class="empty-state">No file selected</div></div></article>
    </div>`;

  const input = document.getElementById("fileInput");
  const zone = document.getElementById("uploadZone");
  document.getElementById("browseButton").onclick = () => input.click();
  zone.ondragover = (event) => {
    event.preventDefault();
    zone.classList.add("dragover");
  };
  zone.ondragleave = () => zone.classList.remove("dragover");
  zone.ondrop = (event) => {
    event.preventDefault();
    zone.classList.remove("dragover");
    selectFile(event.dataTransfer.files[0]);
  };
  input.onchange = () => selectFile(input.files[0]);
  document.getElementById("processButton").onclick = processUpload;

  function selectFile(file) {
    if (!file) return;
    state.uploadFile = file;
    document.getElementById("fileInfo").innerHTML =
      `<p><strong>${escapeHtml(file.name)}</strong><br>${(file.size / 1024 / 1024).toFixed(2)} MB</p>`;
    document.getElementById("processButton").disabled = false;
    document.getElementById("uploadError").innerHTML = "";
    const preview = document.getElementById("preview");
    if (file.type.startsWith("image/")) {
      preview.innerHTML = `<img class="file-preview" src="${URL.createObjectURL(file)}" alt="Upload preview">`;
    } else if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) {
      preview.innerHTML = `<embed class="file-preview" src="${URL.createObjectURL(file)}" type="application/pdf" width="100%" height="260">`;
    } else if (file.type.startsWith("video/") || /\.(mp4|mov|avi)$/i.test(file.name)) {
      preview.innerHTML = `<video class="file-preview" src="${URL.createObjectURL(file)}" controls></video>`;
    } else {
      preview.innerHTML = `<div class="empty-state">Preview unavailable</div>`;
    }
  }

  async function processUpload() {
    const file = state.uploadFile;
    if (!file) return;
    const progress = document.getElementById("uploadProgress");
    const errorRegion = document.getElementById("uploadError");
    progress.hidden = false;
    errorRegion.innerHTML = "";
    document.getElementById("processButton").disabled = true;
    try {
      const form = new FormData();
      form.append("file", file);
      let response;
      const name = file.name.toLowerCase();
      if (name.endsWith(".pdf")) {
        response = await api("/api/v1/upload/pdf", { method: "POST", body: form });
      } else if (/\.(mp4|mov|avi)$/.test(name)) {
        response = await api("/api/v1/upload/video", { method: "POST", body: form });
      } else {
        const uploaded = await api("/api/v1/upload/image", { method: "POST", body: form });
        response = await api(`/api/v1/analyze/${uploaded.scan_id}`, { method: "POST" });
      }
      progress.hidden = true;
      const scanId = response.scan_id;
      toast("Media processed");
      location.hash = `#analysis/${scanId}`;
    } catch (error) {
      progress.hidden = true;
      document.getElementById("processButton").disabled = false;
      errorRegion.innerHTML = `<div class="alert alert-error">${escapeHtml(error.message)}</div>`;
    }
  }
}

async function renderAnalysis(scanId) {
  pageTitle.textContent = "Analysis result";
  setActive("");
  app.innerHTML = `<div class="alert alert-info">Loading scan…</div>`;
  try {
    const scan = await api(`/api/v1/scans/${scanId}`);
    const analysis = scan.analysis;
    const features = analysis?.features || [];
    app.innerHTML = `
      <div class="grid-2">
        <article class="card"><div class="card-header"><strong>Original media</strong></div><div class="card-body">
          ${scan.media_type.startsWith("image/")
            ? `<img class="file-preview" id="originalPreview" src="" alt="Original">`
            : `<a class="secondary-button" href="/api/v1/scans/${encodeURIComponent(scanId)}/preview" target="_blank">Open original media</a>`}
        </div></article>
        <article class="card"><div class="card-header"><strong>Overall assessment</strong></div><div class="card-body">
          <span class="status-pill ${assessmentClass(scan.overall_result)}">${formatAssessment(scan.overall_result)}</span>
          <p><strong>Denomination:</strong> ₹${escapeHtml(scan.detected_denomination)}</p>
          <p><strong>Processing:</strong> ${escapeHtml(scan.processing_status)}</p>
          <p><strong>Duration:</strong> ${scan.processing_duration == null ? "Unavailable" : `${scan.processing_duration.toFixed(3)} seconds`}</p>
          <p><strong>Timestamp:</strong> ${new Date(scan.created_at).toLocaleString()}</p>
          <div style="display:flex;gap:8px;margin-top:14px">
            <button class="primary-button" onclick="downloadAuthenticatedFile('/api/v1/scans/${encodeURIComponent(scanId)}/report','currency-${scanId.slice(0,8)}.pdf')">Download report</button>
            <button class="secondary-button" onclick="downloadAuthenticatedFile('/api/v1/scans/${encodeURIComponent(scanId)}/annotations','currency-${scanId.slice(0,8)}-annotation.jpg')">Annotations</button>
          </div>
        </div></article>
      </div>
      <article class="card" style="margin-top20px"><div class="card-header"><strong>Feature-level findings</strong></div><div class="card-body">
        ${features.length ? `<div class="feature-grid">${features.map((feature) => `
          <section class="feature-card card">
            <h3>${escapeHtml(feature.feature_name)}</h3>
            <span class="status-pill ${assessmentClass(feature.feature_status)}">${formatAssessment(feature.feature_status)}</span>
            <div class="metric-row">
              <span>Average SSIM: <strong>${feature.average_ssim == null ? "-" : feature.average_ssim.toFixed(3)}</strong></span>
              <span>Maximum SSIM: <strong>${feature.maximum_ssim == null ? "-" : feature.maximum_ssim.toFixed(3)}</strong></span>
            </div>
            <p>${escapeHtml(feature.explanation || "No explanation available.")}</p>
            ${feature.error_message ? `<p><strong>Failure reason:</strong> ${escapeHtml(feature.error_message)}</p>` : ""}
          </section>`).join("")}</div>` : `<div class="empty-state">No feature records yet</div>`}
      </div></article>
      ${analysis?.result_metadata?.page_results ? `<article class="card" style="margin-top20px"><div class="card-header"><strong>PDF pages</strong></div><div class="card-body">${analysis.result_metadata.page_results.map(page =>
        `<p><strong>Page ${page.page_number}:</strong> ${formatAssessment(page.assessment)} — ${page.passed_features} passed checks</p>`).join("")}</div></article>` : ""}
      ${analysis?.result_metadata?.frame_results ? `<article class="card" style="margin-top20px"><div class="card-header"><strong>Selected video frames</strong></div><div class="card-body">${analysis.result_metadata.frame_results.map(frame =>
        `<p><strong>${frame.timestamp_seconds.toFixed(2)} seconds:</strong> ${formatAssessment(frame.assessment)} — ${frame.passed_features} passed checks</p>`).join("")}</div></article>` : ""}
      <div class="alert alert-info" style="margin-top20px">This is an experimental visual-screening tool, not an official banknote authentication service or calibrated probability.</div>`;
    if (scan.media_type.startsWith("image/")) {
      loadAuthenticatedPreview(`/api/v1/scans/${encodeURIComponent(scanId)}/preview`, "originalPreview");
    }
  } catch (error) {
    app.innerHTML = `<div class="alert alert-error">${escapeHtml(error.message)}</div>`;
  }
}

async function renderHistory() {
  pageTitle.textContent = "Scan history";
  setActive("history");
  app.innerHTML = `
    <article class="card"><div class="card-header"><strong>Search & filter</strong></div><div class="card-body">
      <div class="filters">
        <input id="historySearch" placeholder="Search filename or scan ID">
        <select id="historyResult"><option value="">All assessments</option><option>LIKELY_MATCH</option><option>POTENTIAL_MISMATCH</option><option>INCONCLUSIVE</option></select>
        <button class="primary-button" id="historyApply">Apply</button>
      </div>
    </div></article>
    <article class="card" style="margin-top16px"><div class="card-header"><strong>Records</strong></div><div class="card-body" id="historyResults"><div class="empty-state">Loading…</div></div></article>`;
  await loadHistory();
  document.getElementById("historyApply").onclick = loadHistory;
  async function loadHistory() {
    try {
      const search = document.getElementById("historySearch").value;
      const result = document.getElementById("historyResult").value;
      const params = new URLSearchParams({ page: "1", page_size: "20" });
      if (search) params.set("search", search);
      if (result) params.set("result", result);
      const history = await api(`/api/v1/scans?${params}`);
      document.getElementById("historyResults").innerHTML = historyRows(history.items);
    } catch (error) {
      document.getElementById("historyResults").innerHTML = `<div class="alert alert-error">${escapeHtml(error.message)}</div>`;
    }
  }
}

async function renderCamera() {
  pageTitle.textContent = "Live scan";
  setActive("camera");
  app.innerHTML = `
    <div class="grid-2">
      <article class="card"><div class="card-header"><strong>Camera capture</strong></div><div class="card-body">
        <div class="camera-frame"><video id="cameraVideo" autoplay playsinline muted></video><canvas id="cameraCanvas" hidden></canvas></div>
        <div class="camera-controls">
          <select id="cameraSelect" style="min-width:180px"></select>
          <button class="primary-button" id="startCamera">Start camera</button>
          <button class="secondary-button" id="captureCamera" disabled>Capture</button>
          <button class="danger-button" id="stopCamera" disabled>Stop</button>
        </div>
        <div id="cameraStatus" class="alert alert-info">Camera is stopped.</div>
      </div></article>
      <article class="card"><div class="card-header"><strong>Captured frame</strong></div><div class="card-body" id="capturePreview">
        <div class="empty-state">No frame captured</div>
      </div></article>
    </div>`;

  const video = document.getElementById("cameraVideo");
  const start = document.getElementById("startCamera");
  const capture = document.getElementById("captureCamera");
  const stop = document.getElementById("stopCamera");
  const select = document.getElementById("cameraSelect");
  const status = document.getElementById("cameraStatus");

  async function cameras() {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    const devices = await navigator.mediaDevices.enumerateDevices();
    select.innerHTML = devices.filter((device) => device.kind === "videoinput")
      .map((device, index) => `<option value="${escapeHtml(device.deviceId)}">${escapeHtml(device.label || `Camera ${index + 1}`)}</option>`).join("");
  }

  start.onclick = async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      status.className = "alert alert-error";
      status.textContent = "This browser does not support camera capture.";
      return;
    }
    try {
      if (state.stream) state.stream.getTracks().forEach((track) => track.stop());
      state.stream = await navigator.mediaDevices.getUserMedia({
        video: select.value ? { deviceId: { exact: select.value } } : { facingMode: "environment" },
        audio: false,
      });
      video.srcObject = state.stream;
      capture.disabled = false;
      stop.disabled = false;
      status.className = "alert alert-info";
      status.textContent = "Camera active.";
      await cameras();
    } catch (error) {
      status.className = "alert alert-error";
      status.textContent = `Camera unavailable: ${error.message}`;
    }
  };
  stop.onclick = stopCamera;
  capture.onclick = async () => {
    const canvas = document.getElementById("cameraCanvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    canvas.toBlob(async (blob) => {
      if (!blob) return;
      state.capturedBlob = blob;
      const url = URL.createObjectURL(blob);
      document.getElementById("capturePreview").innerHTML =
        `<img class="file-preview" src="${url}" alt="Captured frame">
         <div style="margin-top14px"><button class="primary-button" id="retakeCamera">Retake</button>
         <button class="primary-button" id="analyseCamera" style="margin-left8px">Analyse frame</button></div>`;
      document.getElementById("retakeCamera").onclick = () => {
        document.getElementById("capturePreview").innerHTML = `<div class="empty-state">No frame captured</div>`;
        state.capturedBlob = null;
      };
      document.getElementById("analyseCamera").onclick = analyseCaptured;
    }, "image/jpeg", 0.92);
  };

  async function analyseCaptured() {
    if (!state.capturedBlob) return;
    const form = new FormData();
    form.append("file", state.capturedBlob, "camera_capture.jpg");
    const status = document.getElementById("cameraStatus");
    status.className = "alert alert-info";
    status.textContent = "Uploading and analysing frame…";
    try {
      const scan = await api("/api/v1/camera/analyze", { method: "POST", body: form });
      location.hash = `#analysis/${scan.scan_id}`;
    } catch (error) {
      status.className = "alert alert-error";
      status.textContent = error.message;
    }
  }

  function stopCamera() {
    if (state.stream) {
      state.stream.getTracks().forEach((track) => track.stop());
      state.stream = null;
    }
    video.srcObject = null;
    capture.disabled = true;
    stop.disabled = true;
    status.className = "alert alert-info";
    status.textContent = "Camera stopped.";
  }
  cameras();
  window.addEventListener("hashchange", stopCamera, { once: true });
}

function renderAbout() {
  pageTitle.textContent = "About";
  setActive("about");
  app.innerHTML = `
    <div class="grid-2">
      <article class="card"><div class="card-header"><strong>Project objective</strong></div><div class="card-body">
        <p>Indian Currency Intelligence is an experimental visual-screening application for Rs. 500 banknote images.</p>
        <p>It combines existing ORB matching, SSIM comparisons, bleed-line checks and number-panel contour analysis.</p>
      </div></article>
      <article class="card"><div class="card-header"><strong>Technology stack</strong></div><div class="card-body">
        <p>FastAPI, SQLAlchemy, SQLite, OpenCV, NumPy, scikit-image, PyMuPDF, ReportLab and vanilla JavaScript.</p>
      </div></article>
    </div>
    <article class="card" style="margin-top20px"><div class="card-header"><strong>Responsible-use disclaimer</strong></div><div class="card-body">
      <p>This tool is not an official banknote authentication service. SSIM values and feature checks are not calibrated authenticity probabilities. Results should not be used as the sole basis for accepting or rejecting currency.</p>
    </div></article>`;
}

function route() {
  const hash = location.hash.replace(/^#/, "") || "dashboard";
  const [page, scanId] = hash.split("/");
  if (page === "dashboard") renderDashboard();
  else if (page === "upload") renderUpload();
  else if (page === "camera") renderCamera();
  else if (page === "history") renderHistory();
  else if (page === "about") renderAbout();
  else if (page === "analysis" && scanId) renderAnalysis(scanId);
  else location.hash = "#dashboard";
}

document.getElementById("menuButton").onclick = () => {
  document.querySelector(".sidebar").classList.toggle("open");
};
document.getElementById("topUploadButton").onclick = () => {
  location.hash = "#upload";
};
window.addEventListener("hashchange", route);
route();
