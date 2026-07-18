// Client-side conversation state -- no backend persistence (MVP).
const state = {
  messages: [], // {role, content}
};

const el = {
  messages: document.getElementById("messages"),
  input: document.getElementById("input"),
  sendBtn: document.getElementById("send-btn"),
  modelSelect: document.getElementById("model-select"),
  webSearchToggle: document.getElementById("web-search-toggle"),
  clearBtn: document.getElementById("clear-btn"),
};

async function loadModels() {
  try {
    const res = await fetch("/api/models");
    const data = await res.json();
    el.modelSelect.innerHTML = "";
    for (const m of data.models || []) {
      const opt = document.createElement("option");
      opt.value = m.name;
      opt.textContent = m.name;
      el.modelSelect.appendChild(opt);
    }
  } catch (err) {
    console.error("failed to load models", err);
  }
}

function renderMessage(role, content) {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.textContent = content;
  el.messages.appendChild(div);
  el.messages.scrollTop = el.messages.scrollHeight;
  return div;
}

function renderSources(container, sources) {
  if (!sources || sources.length === 0) return;
  const box = document.createElement("div");
  box.className = "sources";
  box.innerHTML =
    "Sources:<br>" +
    sources
      .map((s) => `<a href="${s.url}" target="_blank" rel="noopener">${s.title || s.url}</a>`)
      .join("<br>");
  container.appendChild(box);
}

async function sendMessage() {
  const text = el.input.value.trim();
  if (!text) return;

  el.input.value = "";
  el.sendBtn.disabled = true;

  state.messages.push({ role: "user", content: text });
  renderMessage("user", text);

  const assistantDiv = renderMessage("assistant", "");
  let assistantContent = "";

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: el.modelSelect.value,
        messages: state.messages,
        web_search: el.webSearchToggle.checked,
      }),
    });

    if (!res.ok || !res.body) {
      throw new Error(`request failed: ${res.status}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let sources = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      // Response is newline-delimited JSON; split on complete lines.
      let idx;
      while ((idx = buffer.indexOf("\n")) !== -1) {
        const line = buffer.slice(0, idx).trim();
        buffer = buffer.slice(idx + 1);
        if (!line) continue;

        const chunk = JSON.parse(line);
        if (chunk.content) {
          assistantContent += chunk.content;
          assistantDiv.textContent = assistantContent;
          el.messages.scrollTop = el.messages.scrollHeight;
        }
        if (chunk.done) {
          sources = chunk.sources || [];
        }
      }
    }

    state.messages.push({ role: "assistant", content: assistantContent });
    renderSources(assistantDiv, sources);
  } catch (err) {
    console.error(err);
    assistantDiv.textContent = `[error: ${err.message}]`;
  } finally {
    el.sendBtn.disabled = false;
    el.input.focus();
  }
}

el.sendBtn.addEventListener("click", sendMessage);
el.input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});
el.clearBtn.addEventListener("click", () => {
  state.messages = [];
  el.messages.innerHTML = "";
});

loadModels();
