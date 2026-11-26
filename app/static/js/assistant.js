/* Thỏ tư vấn: trò chuyện với mô hình AI, trả lời từng chữ như ChatGPT.
 *
 * Không cần khóa API:
 *   - Nếu máy chủ có cấu hình mô hình (Claude hoặc Ollama), Thỏ dùng máy chủ.
 *   - Nếu chưa có khóa trên máy chủ (hoặc đang mở bản tĩnh), Thỏ tự chạy
 *     mô hình ngay trong trình duyệt bằng WebLLM. Lần đầu cần tải khoảng 1 GB,
 *     các lần sau dùng lại từ bộ nhớ đệm của trình duyệt.
 */
(() => {
  const toggle = document.getElementById("assist-toggle");
  const panel = document.getElementById("assist-panel");
  const closeBtn = document.getElementById("assist-close");
  const newBtn = document.getElementById("assist-new");
  const log = document.getElementById("assist-log");
  const form = document.getElementById("assist-form");
  const input = document.getElementById("assist-input");
  if (!toggle || !panel) return;

  const LOCAL_MODEL = window.ASSIST_LOCAL_MODEL || "Qwen2.5-1.5B-Instruct-q4f16_1-MLC";
  const BASE_SYSTEM = window.ASSIST_SYSTEM || "Bạn là Thỏ, trợ lý học tập trên trang tiểu luận Python nâng cao. Trả lời ngắn gọn bằng tiếng Việt.";
  let mode = window.ASSIST_MODE || "server";      // "server" hoặc "local"
  const NAMES = {
    "cau-1": "Câu 1: chuyển động Brown của hạt bụi",
    "cau-2": "Câu 2: bảng điều khiển cổ phiếu",
    "cau-3": "Câu 3: hồi quy cholesterol và các widget",
    "cau-4": "Câu 4: GDP và lạm phát Việt Nam",
  };

  const state = {
    history: [],       // hội thoại gửi cho mô hình
    busy: false,
    again: false,      // có tin mới trong lúc đang trả lời: trả lời ngay sau lượt này
    greeted: false,
    current: null,     // câu đang xem
    seen: new Set(),   // các câu đã được Thỏ hỏi thăm
  };

  let localEngine = null;
  let localLoading = null;

  // Claude: khóa do người dùng dán, chỉ giữ trong bộ nhớ trang (không lưu, không gửi đi đâu khác)
  const CLAUDE_MODEL = window.ASSIST_CLAUDE_MODEL || "claude-haiku-5-5";
  const keybar = document.getElementById("assist-keybar");
  const keyInput = document.getElementById("assist-keyinput");
  const keyStatus = document.getElementById("assist-keystatus");
  const keyClear = document.getElementById("assist-keyclear");
  let apiKey = "";

  function refreshKeyUI() {
    if (!keybar || !keyStatus || !keyClear) return;
    keybar.hidden = !window.ASSIST_ALLOW_KEY;
    keyStatus.textContent = apiKey
      ? "Đang dùng Claude với khóa bạn đã dán."
      : "Chưa dán khóa: Thỏ dùng mô hình chạy trên máy.";
    keyClear.hidden = !apiKey;
    keyInput.value = "";
  }

  /* ---------- Hiển thị ---------- */

  function scrollDown() {
    log.scrollTop = log.scrollHeight;
  }

  function bubble(text, cls) {
    const node = document.createElement("div");
    node.className = `msg ${cls}`;
    node.textContent = text;            // textContent: không chèn HTML từ người dùng
    log.appendChild(node);
    scrollDown();
    return node;
  }

  // Định dạng nhẹ: đậm, mã, gạch đầu dòng, xuống dòng. Văn bản được escape trước.
  function formatReply(text) {
    return text
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/^\s*[-*] /gm, "• ")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br>");
  }

  /* ---------- Mô hình trên máy (WebLLM) ---------- */

  // Thư viện WebLLM: thử jsDelivr trước (cùng CDN với biểu đồ), rồi esm.run
  const WEBLLM_URLS = [
    "https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.79/+esm",
    "https://esm.run/@mlc-ai/web-llm",
  ];

  async function importWebLLM() {
    if (window.__webllm) return window.__webllm;
    for (const url of WEBLLM_URLS) {
      try {
        return await import(url);
      } catch (err) {
        // thử địa chỉ tiếp theo
      }
    }
    throw new Error("không tải được thư viện trò chuyện trên máy từ mạng. Kiểm tra kết nối, tường lửa hoặc VPN. Nếu vẫn lỗi, dùng Claude hoặc Ollama theo README mục 6.");
  }

  // Lỗi tải mô hình thường do mạng chặn huggingface.co (nơi chứa file mô hình)
  function friendlyLoadError(err) {
    const msg = String((err && err.message) || err || "");
    if (/fetch|network|load failed|failed to/i.test(msg)) {
      return "không tải được file mô hình từ huggingface.co. Mạng có thể đang chặn trang này. " +
        "Hãy thử mở https://huggingface.co trên trình duyệt. Nếu không vào được, dùng Claude hoặc Ollama theo README mục 6.";
    }
    return msg;
  }

  async function loadLocal(onProgress) {
    if (localEngine) return localEngine;
    if (!navigator.gpu) {
      throw new Error("trình duyệt này chưa bật WebGPU, nên Thỏ không chạy được trên máy. Hãy dùng Chrome hoặc Edge bản mới.");
    }
    if (!localLoading) {
      localLoading = (async () => {
        const mod = await importWebLLM();
        return mod.CreateMLCEngine(LOCAL_MODEL, {
          initProgressCallback: (r) => onProgress && onProgress(r.text || "Đang tải mô hình…"),
        });
      })();
    }
    try {
      localEngine = await localLoading;
    } catch (err) {
      localLoading = null;
      throw new Error(friendlyLoadError(err));
    }
    return localEngine;
  }

  function sectionNote() {
    return state.current && NAMES[state.current] ? `\n\nNgười dùng đang xem: ${NAMES[state.current]}.` : "";
  }

  async function streamLocal(onText, onProgress) {
    const engine = await loadLocal(onProgress);
    const messages = [{ role: "system", content: BASE_SYSTEM + sectionNote() }, ...state.history];
    const stream = await engine.chat.completions.create({
      messages, stream: true, temperature: 0.7, max_tokens: 700,
    });
    let full = "";
    for await (const chunk of stream) {
      const piece = (chunk.choices && chunk.choices[0] && chunk.choices[0].delta && chunk.choices[0].delta.content) || "";
      if (piece) {
        full += piece;
        onText(full);
      }
    }
    return full.trim();
  }

  /* ---------- Máy chủ ---------- */

  async function readPlainStream(res, onText) {
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let full = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      full += dec.decode(value, { stream: true });
      onText(full);
    }
    return full.trim();
  }

  // Đọc luồng SSE của Anthropic
  async function readSseStream(res, onText) {
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    let full = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let nl;
      while ((nl = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, nl).trim();
        buf = buf.slice(nl + 1);
        if (!line.startsWith("data:")) continue;
        const data = line.slice(5).trim();
        if (!data || data === "[DONE]") continue;
        const ev = JSON.parse(data);
        if (ev.type === "error") throw new Error((ev.error && ev.error.message) || "lỗi từ Claude");
        if (ev.type === "content_block_delta" && ev.delta && ev.delta.type === "text_delta") {
          full += ev.delta.text;
          onText(full);
        }
      }
    }
    return full.trim();
  }

  async function streamClaude(onText) {
    const res = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
        "anthropic-dangerous-direct-browser-access": "true",
      },
      body: JSON.stringify({
        model: CLAUDE_MODEL,
        max_tokens: 900,
        stream: true,
        system: BASE_SYSTEM + sectionNote(),
        messages: state.history,
      }),
    });
    if (!res.ok) {
      const d = await res.json().catch(() => ({}));
      if (res.status === 401) {
        apiKey = "";
        refreshKeyUI();
        throw new Error("khóa Claude không đúng. Hãy dán lại khóa API.");
      }
      throw new Error((d.error && d.error.message) || `Lỗi ${res.status} từ Claude`);
    }
    return readSseStream(res, onText);
  }

  // Chọn nguồn trả lời: khóa Claude (nếu có), rồi máy chủ, rồi mô hình trên máy
  async function streamReply(onText, onProgress) {
    if (apiKey) return streamClaude(onText);
    if (mode === "server") {
      const res = await fetch("/api/assistant", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ messages: state.history, section: state.current }),
      });
      if (res.status === 503) {
        mode = "local";
      } else {
        if (!res.ok) {
          const d = await res.json().catch(() => ({}));
          throw new Error(d.detail || `Lỗi ${res.status}`);
        }
        return readPlainStream(res, onText);
      }
    }
    return streamLocal(onText, onProgress);
  }

  async function respond() {
    if (state.busy) {
      state.again = true;
      return;
    }
    state.busy = true;
    const node = bubble("…", "bot typing");
    try {
      let shown = false;
      const reply = await streamReply(
        (text) => {
          if (!shown) {
            shown = true;
            node.className = "msg bot";
          }
          node.textContent = text;
          scrollDown();
        },
        (progress) => {
          if (!shown) node.textContent = `${progress} (chỉ cần tải lần đầu)`;
        },
      );
      state.history.push({ role: "assistant", content: reply || "…" });
      node.className = "msg bot";
      node.innerHTML = formatReply(reply || "Mình chưa có câu trả lời, bạn thử hỏi lại nhé.");
    } catch (err) {
      node.className = "msg bot error";
      node.textContent = `Thỏ chưa trả lời được: ${err.message}`;
    } finally {
      state.busy = false;
      scrollDown();
      if (state.again) {
        state.again = false;
        respond();
      }
    }
  }

  // Thêm một lượt của người dùng (hoặc sự kiện giao diện) rồi trả lời
  function turn(content, shownText) {
    state.history.push({ role: "user", content });
    if (shownText) bubble(shownText, "user");
    return respond();
  }

  function event(text) {
    return turn(`[Hệ thống] ${text}`, null);
  }

  /* ---------- Chủ động trò chuyện ---------- */

  function setOpen(open) {
    panel.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    if (open) {
      if (!state.greeted) {
        state.greeted = true;
        event("Người dùng vừa mở Thỏ lần đầu. Hãy chào và hỏi họ đang cần gì.");
      }
      input.focus();
    }
  }

  function newChat() {
    state.history = [];
    state.seen = new Set();
    log.innerHTML = "";
    state.greeted = true;
    event("Người dùng vừa bắt đầu một cuộc trò chuyện mới. Hãy chào lại và hỏi họ đang cần gì.");
    input.focus();
  }

  // Khi người dùng cuộn sang một câu mới, Thỏ hỏi một lần cho mỗi câu
  function onSectionChange(id) {
    state.current = id;
    if (panel.hidden || state.seen.has(id) || !state.greeted) return;
    state.seen.add(id);
    event(`Người dùng vừa chuyển sang ${NAMES[id]}. Hãy hỏi họ có cần bạn giải thích gì ở phần này không.`);
  }

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => entries.forEach((e) => { if (e.isIntersecting) onSectionChange(e.target.id); }),
      { rootMargin: "-45% 0px -50% 0px" }
    );
    document.querySelectorAll(".chapter").forEach((sec) => observer.observe(sec));
  }

  /* ---------- Sự kiện ---------- */

  function sendFromInput() {
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    turn(text, text);
  }

  if (keybar && keyInput && keyClear) {
    keybar.addEventListener("submit", (e) => {
      e.preventDefault();
      const value = keyInput.value.trim();
      if (!value) return;
      apiKey = value;
      refreshKeyUI();
    });
    keyClear.addEventListener("click", () => {
      apiKey = "";
      refreshKeyUI();
    });
    refreshKeyUI();
  }

  toggle.addEventListener("click", () => setOpen(panel.hidden));
  closeBtn.addEventListener("click", () => setOpen(false));
  newBtn.addEventListener("click", newChat);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !panel.hidden) setOpen(false);
  });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendFromInput();
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendFromInput();
    }
  });
})();
