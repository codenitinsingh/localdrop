(() => {
  const $ = (id) => document.getElementById(id);

  const state = {
    info: null,
    ws: null,
    pendingTrustId: null,
    token: localStorage.getItem("localdrop_token") || "",
  };

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.remove("show"), 3200);
  }

  function formatBytes(bytes) {
    if (bytes === 0) return "0 B";
    const units = ["B", "KB", "MB", "GB", "TB"];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return `${(bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
  }

  function authHeaders() {
    return state.token ? { "X-LocalDrop-Token": state.token } : {};
  }

  async function apiFetch(url, options = {}) {
    const headers = { ...authHeaders(), ...(options.headers || {}) };
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) {
      openAuthModal();
      throw new Error("Authentication required");
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Request failed");
    }
    return res.json();
  }

  function renderInfo(info) {
    state.info = info;
    $("mobileUrl").textContent = info.mobile_url;
    $("ftpUrl").textContent = info.ftp_running ? `FTP: ${info.ftp_url}` : "FTP: disabled";
    $("ftpPill").textContent = info.ftp_running ? `FTP :${info.port === 8080 ? 2121 : "2121"} Active` : "FTP Off";

    if (info.qr_svg) {
      // Safe SVG generated locally by backend qrcode library
      $("qrFrame").innerHTML = info.qr_svg;
    }

    if (info.is_localhost) {
      $("folderInput").value = info.shared_dir || "";
      $("pinToggle").checked = Boolean(info.pin_enabled);
      $("trustToggle").checked = Boolean(info.trust_mode);
      $("ftpToggle").checked = Boolean(info.ftp_enabled);
      if (info.pin_enabled && info.pin) {
        $("pinBadge").textContent = info.pin;
        $("pinBadge").hidden = false;
      } else {
        $("pinBadge").hidden = true;
      }
    } else {
      $("desktopSettingsCard").style.display = "none";
      $("qrCard").style.display = "none";
      if (info.auth_required && !info.authenticated) {
        openAuthModal();
      }
    }
  }

  function renderFiles(files) {
    const list = $("fileList");
    list.textContent = "";
    if (!files || files.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "No files in shared folder yet.";
      list.appendChild(empty);
      return;
    }

    for (const file of files) {
      const item = document.createElement("div");
      item.className = "file-item";

      const meta = document.createElement("div");
      meta.className = "file-meta";

      const name = document.createElement("div");
      name.className = "file-name";
      name.textContent = file.name;

      const sub = document.createElement("div");
      sub.className = "file-sub";
      const dateStr = new Date(file.modified * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      sub.textContent = `${formatBytes(file.size)} • ${dateStr}`;

      meta.append(name, sub);

      const actions = document.createElement("div");
      actions.className = "file-actions";

      const dl = document.createElement("a");
      dl.className = "btn btn-sm btn-primary";
      const tokenParam = state.token ? `?token=${encodeURIComponent(state.token)}` : "";
      dl.href = `/api/download/${encodeURIComponent(file.name)}${tokenParam}`;
      dl.download = file.name;
      dl.textContent = "Download";

      const del = document.createElement("button");
      del.type = "button";
      del.className = "btn btn-danger";
      del.textContent = "Delete";
      del.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/files/${encodeURIComponent(file.name)}`, { method: "DELETE" });
          showToast(`Deleted ${file.name}`);
        } catch (e) {
          showToast(e.message);
        }
      });

      actions.append(dl, del);
      item.append(meta, actions);
      list.appendChild(item);
    }
  }

  function uploadFileList(fileList) {
    if (!fileList || fileList.length === 0) return;

    Array.from(fileList).forEach((file) => {
      const queue = $("uploadQueue");
      const row = document.createElement("div");
      row.className = "queue-item";

      const top = document.createElement("div");
      top.style.display = "flex";
      top.style.justifyContent = "space-between";
      top.style.fontSize = "0.84rem";

      const label = document.createElement("span");
      label.textContent = file.name;
      label.style.fontWeight = "600";

      const stats = document.createElement("span");
      stats.className = "file-sub";
      stats.textContent = "0%";

      top.append(label, stats);

      const track = document.createElement("div");
      track.className = "progress-track";
      const bar = document.createElement("div");
      bar.className = "progress-bar";
      track.appendChild(bar);

      row.append(top, track);
      queue.prepend(row);

      const form = new FormData();
      form.append("files", file);

      const xhr = new XMLHttpRequest();
      const startedAt = performance.now();
      xhr.open("POST", "/api/upload");
      if (state.token) {
        xhr.setRequestHeader("X-LocalDrop-Token", state.token);
      }

      xhr.upload.onprogress = (e) => {
        if (!e.lengthComputable) return;
        const pct = Math.round((e.loaded / e.total) * 100);
        const elapsed = Math.max((performance.now() - startedAt) / 1000, 0.1);
        const speed = formatBytes(e.loaded / elapsed) + "/s";
        bar.style.width = `${pct}%`;
        stats.textContent = `${pct}% • ${speed}`;
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          bar.style.width = "100%";
          stats.textContent = "Done";
          setTimeout(() => row.remove(), 2200);
        } else if (xhr.status === 401) {
          openAuthModal();
          row.remove();
        } else {
          stats.textContent = "Failed";
        }
      };

      xhr.onerror = () => {
        stats.textContent = "Network error";
      };

      xhr.send(form);
    });
  }

  function connectWebSocket() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const tokenQuery = state.token ? `?token=${encodeURIComponent(state.token)}` : "";
    const ws = new WebSocket(`${proto}//${location.host}/ws${tokenQuery}`);
    state.ws = ws;

    ws.onopen = () => {
      $("wsDot").classList.add("online");
      $("wsStatus").textContent = "Live Sync";
    };

    ws.onclose = () => {
      $("wsDot").classList.remove("online");
      $("wsStatus").textContent = "Reconnecting…";
      setTimeout(connectWebSocket, 2000);
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.type === "init") {
        if (msg.info) renderInfo(msg.info);
        renderFiles(msg.files || []);
        $("clipboardBox").value = msg.clipboard || "";
      } else if (msg.type === "file_added" || msg.type === "file_removed" || msg.type === "folder_changed") {
        refreshFiles();
      } else if (msg.type === "clipboard_updated") {
        $("clipboardBox").value = msg.text || "";
        showToast("Clipboard synced");
      } else if (msg.type === "info_updated" && msg.info) {
        if (!state.info || !state.info.is_localhost) {
          renderInfo(msg.info);
        }
      } else if (msg.type === "trust_request" && state.info?.is_localhost) {
        state.pendingTrustId = msg.request.id;
        $("trustDeviceInfo").textContent = `IP: ${msg.request.ip} — ${msg.request.device}`;
        $("desktopTrustModal").classList.add("open");
      }
    };
  }

  async function refreshFiles() {
    try {
      const data = await apiFetch("/api/files");
      renderFiles(data.files);
    } catch (_) {}
  }

  function openAuthModal() {
    $("authModal").classList.add("open");
    if (state.info) {
      $("pinAuthSection").style.display = state.info.pin_enabled ? "flex" : "none";
      $("trustAuthSection").style.display = state.info.trust_mode ? "flex" : "none";
    }
  }

  async function updateSettings(patch) {
    try {
      const info = await apiFetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch),
      });
      renderInfo(info);
      showToast("Settings updated");
    } catch (e) {
      showToast(e.message);
    }
  }

  function bindEvents() {
    const dropzone = $("dropzone");
    const fileInput = $("fileInput");

    $("pickFilesBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      fileInput.click();
    });
    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        fileInput.click();
      }
    });

    fileInput.addEventListener("change", () => {
      uploadFileList(fileInput.files);
      fileInput.value = "";
    });

    ["dragenter", "dragover"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      })
    );
    ["dragleave", "drop"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      })
    );
    dropzone.addEventListener("drop", (e) => uploadFileList(e.dataTransfer.files));

    $("refreshFilesBtn").addEventListener("click", refreshFiles);

    $("copyUrlBtn").addEventListener("click", async () => {
      if (!state.info) return;
      await navigator.clipboard.writeText(state.info.mobile_url).catch(() => {});
      showToast("Mobile URL copied");
    });

    $("sendClipBtn").addEventListener("click", async () => {
      try {
        await apiFetch("/api/clipboard", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: $("clipboardBox").value }),
        });
        showToast("Clipboard synced");
      } catch (e) {
        showToast(e.message);
      }
    });

    $("copyClipBtn").addEventListener("click", async () => {
      await navigator.clipboard.writeText($("clipboardBox").value).catch(() => {});
      showToast("Copied to device clipboard");
    });

    $("saveFolderBtn").addEventListener("click", () => {
      const val = $("folderInput").value.trim();
      if (val) updateSettings({ shared_dir: val });
    });
    $("pinToggle").addEventListener("change", (e) => updateSettings({ pin_enabled: e.target.checked }));
    $("trustToggle").addEventListener("change", (e) => updateSettings({ trust_mode: e.target.checked }));
    $("ftpToggle").addEventListener("change", (e) => updateSettings({ ftp_enabled: e.target.checked }));

    $("verifyPinBtn").addEventListener("click", async () => {
      try {
        const res = await fetch("/api/auth/verify", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pin: $("pinInput").value.trim() }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Invalid PIN");
        state.token = data.token;
        localStorage.setItem("localdrop_token", data.token);
        $("authModal").classList.remove("open");
        connectWebSocket();
        refreshFiles();
        showToast("Unlocked");
      } catch (e) {
        showToast(e.message);
      }
    });

    $("requestTrustBtn").addEventListener("click", async () => {
      $("trustWaitMsg").hidden = false;
      const res = await fetch("/api/auth/request-trust", { method: "POST" });
      const data = await res.json();
      const poll = setInterval(async () => {
        const st = await fetch(`/api/auth/trust-status/${data.request_id}`).then((r) => r.json());
        if (st.status === "approved") {
          clearInterval(poll);
          state.token = st.token;
          localStorage.setItem("localdrop_token", st.token);
          $("authModal").classList.remove("open");
          connectWebSocket();
          refreshFiles();
          showToast("Device trusted");
        } else if (st.status === "denied") {
          clearInterval(poll);
          $("trustWaitMsg").textContent = "Access denied by Desktop host.";
        }
      }, 1500);
    });

    $("approveTrustBtn").addEventListener("click", async () => {
      if (!state.pendingTrustId) return;
      await apiFetch("/api/auth/trust-decision", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request_id: state.pendingTrustId, approved: true }),
      });
      $("desktopTrustModal").classList.remove("open");
      showToast("Device approved");
    });

    $("denyTrustBtn").addEventListener("click", async () => {
      if (!state.pendingTrustId) return;
      await apiFetch("/api/auth/trust-decision", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request_id: state.pendingTrustId, approved: false }),
      });
      $("desktopTrustModal").classList.remove("open");
    });
  }

  async function init() {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }

    bindEvents();

    if (new URLSearchParams(location.search).get("shared") === "1") {
      showToast("Shared via LocalDrop!");
      history.replaceState({}, "", "/");
    }

    try {
      const info = await fetch("/api/info", { headers: authHeaders() }).then((r) => r.json());
      renderInfo(info);
      if (!info.auth_required || info.authenticated || info.is_localhost) {
        connectWebSocket();
        refreshFiles();
      }
    } catch (e) {
      showToast("Failed to connect to LocalDrop server");
    }
  }

  init();
})();
