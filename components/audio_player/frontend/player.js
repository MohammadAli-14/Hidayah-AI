const root = document.getElementById("root");

let playlist = [];
let currentIndex = 0;
let currentSubIndex = 0;
let isPlaying = false;
let loopAyah = false;
let playbackRate = 1.0;
let activeTheme = "midnight";
let audioEl = null;
let nextAudioEl = null;
let initialized = false;
let isSeeking = false;

function sendMessage(type, data = {}) {
  window.parent.postMessage(
    {
      isStreamlitMessage: true,
      type,
      ...data,
    },
    "*",
  );
}

function setComponentValue(value) {
  sendMessage("streamlit:setComponentValue", { value });
}

function setFrameHeight(height) {
  sendMessage("streamlit:setFrameHeight", { height });
}

function setComponentReady() {
  sendMessage("streamlit:componentReady", { apiVersion: 1 });
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmt(seconds) {
  if (!seconds || Number.isNaN(seconds)) return "0:00";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s < 10 ? "0" : ""}${s}`;
}

function getTracks(item) {
  if (!item) return [];
  if (Array.isArray(item.tracks) && item.tracks.length > 0) {
    return item.tracks;
  }
  return (item.urls || []).map((u) => ({
    url: u,
    kind: "tilawah",
    label: item.mode || "Arabic Recitation",
  }));
}

function applyPlaybackRate(el) {
  if (!el) return;
  el.defaultPlaybackRate = playbackRate;
  el.playbackRate = playbackRate;
}

function bindTimeDisplay() {
  const seekRange = document.getElementById("seekRange");
  const curTime = document.getElementById("curTime");
  const durTime = document.getElementById("durTime");
  if (!audioEl || !seekRange || !curTime || !durTime) return;

  durTime.textContent = fmt(audioEl.duration);
  curTime.textContent = fmt(audioEl.currentTime);
  if (audioEl.duration && !isSeeking) {
    seekRange.value = String(Math.round((audioEl.currentTime / audioEl.duration) * 1000));
  }
}

function renderUI() {
  document.documentElement.setAttribute("data-theme", activeTheme);

  const item = playlist[currentIndex] || {};
  const tracks = getTracks(item);
  const activeTrack = tracks[currentSubIndex] || tracks[0] || {};
  const isTranslation = activeTrack.kind === "translation";
  const total = playlist.length || 1;
  const pct = ((currentIndex + 1) / total) * 100;

  const badgeText = isTranslation ? "Translation (Tarjamah)" : "Tilawah (Quran)";
  const trackLabel = activeTrack.label || item.mode || "Arabic (Mishary Rashid)";

  root.innerHTML = `
    <div class="player-card" role="region" aria-label="Quran and Translation Audio Player">
      <div class="progress-rail" aria-hidden="true">
        <div class="progress-fill" style="width:${pct}%"></div>
      </div>

      <div class="top-row">
        <div class="meta-group">
          <span class="surah-label">${escapeHtml(item.surah || "")} : ${escapeHtml(item.ayahNum || "")}</span>
          <span class="ayah-count">Ayah ${currentIndex + 1} of ${total}</span>
          <span class="kind-badge ${isTranslation ? "is-translation" : ""}">${escapeHtml(badgeText)}</span>
        </div>
        <div class="track-sub">${escapeHtml(trackLabel)}</div>
      </div>

      <div class="seek-row">
        <span id="curTime" class="time-label">0:00</span>
        <input
          id="seekRange"
          class="seek-range"
          type="range"
          min="0"
          max="1000"
          value="0"
          aria-label="Seek within current audio track"
        />
        <span id="durTime" class="time-label end">0:00</span>
      </div>

      <div class="controls-row">
        <div class="transport-group">
          <button id="prevBtn" class="ctrl-btn" type="button" aria-label="Previous ayah">Prev</button>
          <button id="playBtn" class="ctrl-btn primary" type="button" aria-label="${isPlaying ? "Pause audio" : "Play audio"}">${isPlaying ? "Pause" : "Play"}</button>
          <button id="nextBtn" class="ctrl-btn" type="button" aria-label="Next ayah">Next</button>
        </div>
        <div class="utility-group">
          <button id="loopBtn" class="ctrl-btn" type="button" aria-pressed="${loopAyah}" aria-label="Repeat current ayah for Hifz">
            ${loopAyah ? "Loop Ayah: On" : "Loop Ayah"}
          </button>
          <select id="speedSelect" class="speed-select" aria-label="Playback speed">
            <option value="0.75" ${playbackRate === 0.75 ? "selected" : ""}>0.75x</option>
            <option value="1" ${playbackRate === 1.0 ? "selected" : ""}>1.0x</option>
            <option value="1.25" ${playbackRate === 1.25 ? "selected" : ""}>1.25x</option>
          </select>
        </div>
      </div>
    </div>
  `;

  document.getElementById("prevBtn").onclick = () => setIndex(currentIndex - 1, true);
  document.getElementById("nextBtn").onclick = () => setIndex(currentIndex + 1, true);
  document.getElementById("playBtn").onclick = () => togglePlay();

  document.getElementById("loopBtn").onclick = () => {
    loopAyah = !loopAyah;
    renderUI();
  };

  document.getElementById("speedSelect").onchange = (e) => {
    playbackRate = parseFloat(e.target.value) || 1.0;
    applyPlaybackRate(audioEl);
    applyPlaybackRate(nextAudioEl);
  };

  const seekRange = document.getElementById("seekRange");
  seekRange.oninput = () => {
    isSeeking = true;
    if (audioEl && audioEl.duration) {
      const targetTime = (Number(seekRange.value) / 1000) * audioEl.duration;
      document.getElementById("curTime").textContent = fmt(targetTime);
    }
  };
  seekRange.onchange = () => {
    if (audioEl && audioEl.duration) {
      audioEl.currentTime = (Number(seekRange.value) / 1000) * audioEl.duration;
    }
    isSeeking = false;
  };

  if (audioEl) {
    audioEl.ontimeupdate = bindTimeDisplay;
    audioEl.onloadedmetadata = bindTimeDisplay;
    bindTimeDisplay();
  }

  setFrameHeight(root.scrollHeight + 6);
}

function safePlay(el) {
  if (!el) return;
  const playPromise = el.play();
  if (playPromise && typeof playPromise.then === "function") {
    playPromise
      .then(() => {
        if (!isPlaying) {
          isPlaying = true;
          notifyParent();
          renderUI();
        }
      })
      .catch(() => {
        isPlaying = false;
        notifyParent();
        renderUI();
      });
  } else {
    isPlaying = true;
  }
}

function handleAudioEnded() {
  const currentItem = playlist[currentIndex] || {};
  const currentTracks = getTracks(currentItem);

  if (currentSubIndex < currentTracks.length - 1) {
    currentSubIndex++;
    const nextSubUrl = (currentTracks[currentSubIndex] || {}).url || "";

    const preloadedSrc = nextAudioEl ? (nextAudioEl.currentSrc || nextAudioEl.src || "") : "";
    if (nextAudioEl && nextSubUrl && preloadedSrc.includes(nextSubUrl)) {
      const prevAudio = audioEl;
      audioEl = nextAudioEl;
      nextAudioEl = prevAudio;
      audioEl.onended = handleAudioEnded;
      applyPlaybackRate(audioEl);
      safePlay(audioEl);
      preloadNextUrl(currentIndex, currentSubIndex + 1);
      renderUI();
      return;
    }

    audioEl.src = nextSubUrl;
    audioEl.load();
    applyPlaybackRate(audioEl);
    if (isPlaying) {
      safePlay(audioEl);
    }
    preloadNextUrl(currentIndex, currentSubIndex + 1);
    renderUI();
    return;
  }

  if (loopAyah) {
    setIndex(currentIndex, true);
    return;
  }

  currentSubIndex = 0;
  if (currentIndex < playlist.length - 1) {
    const nextIndex = currentIndex + 1;
    const nextItem = playlist[nextIndex] || {};
    const nextTracks = getTracks(nextItem);
    const nextUrl = nextTracks.length > 0 ? (nextTracks[0].url || "") : "";

    const preloadedSrc = nextAudioEl ? (nextAudioEl.currentSrc || nextAudioEl.src || "") : "";
    if (nextAudioEl && nextUrl && preloadedSrc.includes(nextUrl)) {
      const prevAudio = audioEl;
      audioEl = nextAudioEl;
      nextAudioEl = prevAudio;
      audioEl.onended = handleAudioEnded;
      applyPlaybackRate(audioEl);
      currentIndex = nextIndex;
      safePlay(audioEl);
      preloadNextUrl(currentIndex, 1);
      notifyParent();
      renderUI();
      return;
    }

    setIndex(nextIndex, true);
  } else {
    isPlaying = false;
    notifyParent();
    renderUI();
  }
}

function ensureAudio() {
  if (!audioEl) {
    audioEl = new Audio();
    audioEl.preload = "auto";
    audioEl.onended = handleAudioEnded;
    applyPlaybackRate(audioEl);
  }
  if (!nextAudioEl) {
    nextAudioEl = new Audio();
    nextAudioEl.preload = "auto";
    applyPlaybackRate(nextAudioEl);
  }
}

function preloadNextUrl(idx, subIdx) {
  if (!nextAudioEl) return;
  let item = playlist[idx] || {};
  let tracks = getTracks(item);

  let targetUrl = "";
  if (subIdx < tracks.length) {
    targetUrl = (tracks[subIdx] || {}).url || "";
  } else {
    const nextIdx = loopAyah ? idx : idx + 1;
    if (nextIdx >= playlist.length) {
      nextAudioEl.removeAttribute("src");
      return;
    }
    item = playlist[nextIdx] || {};
    tracks = getTracks(item);
    targetUrl = tracks.length > 0 ? (tracks[0].url || "") : "";
  }

  if (!targetUrl) {
    nextAudioEl.removeAttribute("src");
    return;
  }

  const currentNextSrc = nextAudioEl.currentSrc || nextAudioEl.src || "";
  if (!currentNextSrc.includes(targetUrl)) {
    nextAudioEl.src = targetUrl;
    nextAudioEl.load();
    applyPlaybackRate(nextAudioEl);
  }
}

function setIndex(idx, autoplay) {
  if (idx < 0 || idx >= playlist.length) return;
  currentIndex = idx;
  currentSubIndex = 0;
  ensureAudio();
  const item = playlist[currentIndex] || {};
  const tracks = getTracks(item);
  const targetUrl = tracks.length > 0 ? (tracks[0].url || "") : "";
  if (targetUrl) {
    audioEl.src = targetUrl;
    audioEl.load();
    applyPlaybackRate(audioEl);
    if (autoplay) {
      isPlaying = true;
      safePlay(audioEl);
    }
  }
  preloadNextUrl(currentIndex, currentSubIndex + 1);
  notifyParent();
  renderUI();
}

function togglePlay() {
  ensureAudio();
  if (audioEl.paused) {
    applyPlaybackRate(audioEl);
    isPlaying = true;
    safePlay(audioEl);
  } else {
    audioEl.pause();
    isPlaying = false;
  }
  notifyParent();
  renderUI();
}

function notifyParent() {
  setComponentValue({
    ayahIndex: currentIndex,
    isPlaying: isPlaying,
  });
}

function onRender(data) {
  if (!data) return;
  playlist = data.playlist || [];
  activeTheme = data.theme === "parchment" ? "parchment" : "midnight";
  const startIndex = data.start_index || 0;
  const playFlag = !!data.is_playing;

  ensureAudio();

  const previousSrc = audioEl.currentSrc || audioEl.src || "";
  const targetItem = playlist[startIndex] || {};
  const targetTracks = getTracks(targetItem);
  const matchedSubIdx = targetTracks.findIndex(
    (t) => t && t.url && previousSrc.includes(t.url),
  );
  const targetUrl = targetTracks.length > 0 ? (targetTracks[0].url || "") : "";

  if (currentIndex === startIndex && matchedSubIdx >= 0) {
    currentSubIndex = matchedSubIdx;
  } else {
    currentIndex = startIndex;
    currentSubIndex = 0;
    if (targetUrl && !previousSrc.includes(targetUrl)) {
      audioEl.src = targetUrl;
      audioEl.load();
      applyPlaybackRate(audioEl);
    }
  }

  preloadNextUrl(currentIndex, currentSubIndex + 1);

  if (playFlag && audioEl.paused) {
    applyPlaybackRate(audioEl);
    isPlaying = true;
    safePlay(audioEl);
  }
  if (!playFlag && !audioEl.paused) {
    audioEl.pause();
    isPlaying = false;
  }

  renderUI();
}

window.addEventListener("message", (event) => {
  const message = event.data;
  if (!message || message.type !== "streamlit:render") return;
  onRender(message.args || {});
});

if (!initialized) {
  initialized = true;
  setComponentReady();
  setFrameHeight(145);
}
