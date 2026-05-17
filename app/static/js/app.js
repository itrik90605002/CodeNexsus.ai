const state = {
  sessionId: localStorage.getItem("nova_session_id") || "",
  files: [],
  outputMode: "auto",
  mediaRecorder: null,
  chunks: [],
};

const els = {
  messages: document.getElementById("messages"),
  composer: document.getElementById("composer"),
  messageInput: document.getElementById("messageInput"),
  fileInput: document.getElementById("fileInput"),
  attachBtn: document.getElementById("attachBtn"),
  recordBtn: document.getElementById("recordBtn"),
  sendBtn: document.getElementById("sendBtn"),
  attachmentRow: document.getElementById("attachmentRow"),
  sessionList: document.getElementById("sessionList"),
  chatTitle: document.getElementById("chatTitle"),
  systemStatus: document.getElementById("systemStatus"),
  languageSelect: document.getElementById("languageSelect"),
  agentStrip: document.getElementById("agentStrip"),
  newChatBtn: document.getElementById("newChatBtn"),
};

function boot() {
  if (window.lucide) {
    window.lucide.createIcons();
  }
  bindEvents();
  loadHealth();
  loadSessions();
  if (state.sessionId) {
    loadHistory(state.sessionId);
  } else {
    renderEmpty();
  }
}

function bindEvents() {
  els.attachBtn.addEventListener("click", () => els.fileInput.click());
  els.fileInput.addEventListener("change", () => {
    state.files = [...state.files, ...Array.from(els.fileInput.files || [])];
    els.fileInput.value = "";
    renderAttachments();
  });
  els.composer.addEventListener("submit", sendMessage);
  els.messageInput.addEventListener("input", resizeTextarea);
  els.recordBtn.addEventListener("click", toggleRecording);
  els.newChatBtn.addEventListener("click", startNewChat);
  document.querySelectorAll(".segment-btn").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".segment-btn").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      state.outputMode = button.dataset.output;
    });
  });
}

async function loadHealth() {
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    const provider = data.ai_provider ? data.ai_provider.toUpperCase() : "OpenAI";
    els.systemStatus.textContent = `${data.database.toUpperCase()} ${data.ai_configured ? provider : "Local"}`;
  } catch {
    els.systemStatus.textContent = "Offline";
  }
}

async function loadSessions() {
  const response = await fetch("/api/sessions");
  const data = await response.json();
  els.sessionList.innerHTML = "";
  data.sessions.forEach((session) => {
    const button = document.createElement("button");
    button.className = `session-item ${session.id === state.sessionId ? "active" : ""}`;
    button.type = "button";
    button.innerHTML = `<i data-lucide="message-square"></i><span>${escapeHtml(session.title)}</span>`;
    button.addEventListener("click", () => loadHistory(session.id));
    els.sessionList.appendChild(button);
  });
  if (window.lucide) {
    window.lucide.createIcons();
  }
}

async function loadHistory(sessionId) {
  const response = await fetch(`/api/history/${sessionId}`);
  if (!response.ok) {
    renderEmpty();
    return;
  }
  const data = await response.json();
  state.sessionId = sessionId;
  localStorage.setItem("nova_session_id", sessionId);
  els.chatTitle.textContent = data.session.title || "NOVA.ai";
  els.messages.innerHTML = "";
  data.messages.forEach(renderMessage);
  scrollToBottom();
  loadSessions();
}

function startNewChat() {
  state.sessionId = "";
  localStorage.removeItem("nova_session_id");
  els.chatTitle.textContent = "NOVA.ai";
  state.files = [];
  renderAttachments();
  renderEmpty();
  loadSessions();
}

async function sendMessage(event) {
  event.preventDefault();
  const text = els.messageInput.value.trim();
  if (!text && state.files.length === 0) {
    return;
  }

  const optimistic = {
    role: "user",
    content: text || `Uploaded ${state.files.length} file(s)`,
    input_type: state.files.length ? "mixed" : "text",
    created_at: new Date().toISOString(),
    metadata: { uploads: state.files.map((file) => file.name) },
  };
  clearEmpty();
  renderMessage(optimistic);

  const formData = new FormData();
  formData.append("message", text);
  formData.append("session_id", state.sessionId);
  formData.append("language", els.languageSelect.value);
  formData.append("output_mode", state.outputMode);
  state.files.forEach((file) => formData.append("files", file));

  els.sendBtn.disabled = true;
  els.messageInput.value = "";
  resizeTextarea();
  state.files = [];
  renderAttachments();
  renderThinking();

  try {
    const response = await fetch("/api/chat", { method: "POST", body: formData });
    const data = await response.json();
    removeThinking();
    if (!response.ok) {
      throw new Error(data.error || "Request failed");
    }
    state.sessionId = data.session.id;
    localStorage.setItem("nova_session_id", state.sessionId);
    els.chatTitle.textContent = data.session.title;
    renderMessage(data.assistant_message);
    renderAgentTrace(data.result.agent_trace || []);
    loadSessions();
  } catch (error) {
    removeThinking();
    renderMessage({
      role: "assistant",
      content: `NOVA.ai could not process that request: ${error.message}`,
      created_at: new Date().toISOString(),
    });
  } finally {
    els.sendBtn.disabled = false;
    scrollToBottom();
  }
}

function renderMessage(message) {
  clearEmpty();
  const wrapper = document.createElement("article");
  wrapper.className = `message ${message.role}`;

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = message.role === "user" ? "You" : "AI";

  const stack = document.createElement("div");
  stack.className = "message-stack";

  const meta = document.createElement("div");
  meta.className = "message-meta";
  const uploads = message.metadata?.uploads?.length ? ` - ${message.metadata.uploads.join(", ")}` : "";
  meta.textContent = `${message.role === "user" ? "You" : "NOVA.ai"}${uploads}`;

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.textContent = message.content || "";

  stack.append(meta, bubble);

  const media = document.createElement("div");
  media.className = "message-media";
  if (message.audio_url) {
    const audio = document.createElement("audio");
    audio.controls = true;
    audio.src = message.audio_url;
    media.appendChild(audio);
  }
  if (message.video_url) {
    const video = document.createElement("video");
    video.controls = true;
    video.src = message.video_url;
    media.appendChild(video);
  }
  if (message.media_url) {
    if (/\.(png|jpg|jpeg|webp|gif)$/i.test(message.media_url)) {
      const image = document.createElement("img");
      image.alt = "Edited media";
      image.src = message.media_url;
      media.appendChild(image);
    } else {
      const video = document.createElement("video");
      video.controls = true;
      video.src = message.media_url;
      media.appendChild(video);
    }
  }
  if (media.childElementCount) {
    stack.appendChild(media);
  }

  wrapper.append(avatar, stack);
  els.messages.appendChild(wrapper);
  scrollToBottom();
}

function renderThinking() {
  const thinking = document.createElement("article");
  thinking.className = "message assistant";
  thinking.id = "thinking";
  thinking.innerHTML = `
    <div class="message-avatar">AI</div>
    <div class="message-stack">
      <div class="message-meta">NOVA.ai</div>
      <div class="message-bubble">Thinking...</div>
    </div>
  `;
  els.messages.appendChild(thinking);
  scrollToBottom();
}

function removeThinking() {
  document.getElementById("thinking")?.remove();
}

function renderAttachments() {
  els.attachmentRow.innerHTML = "";
  state.files.forEach((file, index) => {
    const pill = document.createElement("button");
    pill.className = "attachment-pill";
    pill.type = "button";
    pill.title = "Remove";
    pill.innerHTML = `<i data-lucide="file"></i><span>${escapeHtml(file.name)}</span>`;
    pill.addEventListener("click", () => {
      state.files.splice(index, 1);
      renderAttachments();
    });
    els.attachmentRow.appendChild(pill);
  });
  if (window.lucide) {
    window.lucide.createIcons();
  }
}

function renderAgentTrace(trace) {
  const active = new Set(trace.map((item) => item.agent));
  els.agentStrip.querySelectorAll("span").forEach((span) => {
    const label = span.textContent.toLowerCase();
    const isActive = [...active].some((agent) => agent.toLowerCase().includes(label));
    span.classList.toggle("active", isActive);
  });
}

async function toggleRecording() {
  if (state.mediaRecorder?.state === "recording") {
    state.mediaRecorder.stop();
    els.recordBtn.classList.remove("recording");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.chunks = [];
    state.mediaRecorder = new MediaRecorder(stream);
    state.mediaRecorder.addEventListener("dataavailable", (event) => {
      if (event.data.size) {
        state.chunks.push(event.data);
      }
    });
    state.mediaRecorder.addEventListener("stop", () => {
      const blob = new Blob(state.chunks, { type: "audio/webm" });
      const file = new File([blob], `voice-${Date.now()}.webm`, { type: "audio/webm" });
      state.files.push(file);
      stream.getTracks().forEach((track) => track.stop());
      renderAttachments();
    });
    state.mediaRecorder.start();
    els.recordBtn.classList.add("recording");
  } catch (error) {
    renderMessage({
      role: "assistant",
      content: `Microphone access failed: ${error.message}`,
      created_at: new Date().toISOString(),
    });
  }
}

function resizeTextarea() {
  els.messageInput.style.height = "auto";
  els.messageInput.style.height = `${Math.min(els.messageInput.scrollHeight, 160)}px`;
}

function renderEmpty() {
  els.messages.innerHTML = `
    <div class="empty-state">
      <div class="empty-state-panel">
        <div class="empty-state-mark"><i data-lucide="sparkles"></i></div>
        <strong>NOVA.ai</strong>
        <span>Ready when you are.</span>
      </div>
    </div>
  `;
  if (window.lucide) {
    window.lucide.createIcons();
  }
}

function clearEmpty() {
  els.messages.querySelector(".empty-state")?.remove();
}

function scrollToBottom() {
  els.messages.scrollTop = els.messages.scrollHeight;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

boot();
