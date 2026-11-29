document.addEventListener("DOMContentLoaded", () => {
  const messages = document.getElementById("chat-messages");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const sendButton = document.getElementById("send-chat");
  const charCount = document.getElementById("char-count");
  const learningMode = document.getElementById("learning-mode");
  const resetButton = document.getElementById("reset-chat");
  let waiting = false;
  let loadedHistory = [];

  const friendlyMethods = {
    dataframe_query: "Query dataset",
    tfidf_similarity: "TF-IDF + cosine similarity",
  };

  function scrollToLatest() {
    messages.scrollTop = messages.scrollHeight;
  }

  function addBubble(sender, text, metadata = {}) {
    const isUser = sender === "user";
    const wrapper = document.createElement("div");
    wrapper.className = `flex min-w-0 ${isUser ? "justify-end" : "justify-start"}`;

    const bubble = document.createElement("div");
    bubble.className = isUser
      ? "max-w-[88%] min-w-0 rounded-2xl rounded-br-md bg-navy px-4 py-3 text-sm leading-6 text-white sm:max-w-[75%]"
      : "max-w-[88%] min-w-0 rounded-2xl rounded-bl-md bg-white px-4 py-3 text-sm leading-6 text-slate-700 shadow-sm sm:max-w-[75%]";

    const messageText = document.createElement("p");
    messageText.className = "break-words whitespace-pre-wrap";
    messageText.textContent = text;
    bubble.appendChild(messageText);

    if (!isUser && metadata.method_used && learningMode.checked) {
      const method = friendlyMethods[metadata.method_used] || metadata.method_used;
      const detail = document.createElement("p");
      detail.className = "mt-2 break-words text-[11px] leading-4 text-slate-500";
      detail.textContent = `Metode: ${method} · Skor: ${metadata.score}`;
      bubble.appendChild(detail);
    }

    wrapper.appendChild(bubble);
    messages.appendChild(wrapper);
    scrollToLatest();
  }

  function addTypingIndicator() {
    const indicator = document.createElement("div");
    indicator.id = "typing-indicator";
    indicator.className = "flex justify-start";
    indicator.innerHTML = '<div class="rounded-2xl rounded-bl-md bg-white px-4 py-3 text-sm text-slate-500 shadow-sm">Flight-Bot sedang mengetik…</div>';
    messages.appendChild(indicator);
    scrollToLatest();
  }

  function removeTypingIndicator() {
    document.getElementById("typing-indicator")?.remove();
  }

  function showWelcome() {
    addBubble("bot", "Halo, aku Flight-Bot. Aku bisa bantu: 1) cek waktu terbaik beli tiket antar enam kota di India, misalnya 'Delhi ke Mumbai', 2) bandingkan harga maskapai, 3) jawab pertanyaan umum seperti bagasi, check-in, dan refund. Data: penerbangan domestik India, harga dalam INR.");
  }

  function renderHistory() {
    messages.replaceChildren();
    if (!loadedHistory.length) {
      showWelcome();
      return;
    }
    loadedHistory.forEach((item) => addBubble(item.sender, item.message, item));
  }

  function showError(message) {
    addBubble("bot", message || "Maaf, terjadi kendala. Silakan coba lagi.");
  }

  function updateCounter() {
    charCount.textContent = `${input.value.length}/300`;
  }

  function setWaiting(value) {
    waiting = value;
    sendButton.disabled = value;
    sendButton.textContent = value ? "Menunggu..." : "Kirim";
    if (value) addTypingIndicator();
    else removeTypingIndicator();
  }

  async function sendMessage(message) {
    const text = (message ?? input.value).trim();
    if (!text || waiting) return;

    input.value = "";
    updateCounter();
    loadedHistory.push({ sender: "user", message: text });
    addBubble("user", text);
    setWaiting(true);
    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Pesan tidak dapat dikirim.");
      loadedHistory.push({ sender: "bot", message: data.reply, method_used: data.method_used, score: data.score });
      addBubble("bot", data.reply, data);
    } catch (error) {
      showError("Maaf, Flight-Bot sedang mengalami kendala. Silakan coba lagi.");
    } finally {
      setWaiting(false);
      input.focus();
    }
  }

  async function loadHistory() {
    try {
      const response = await fetch("/api/chat/history");
      const history = await response.json();
      if (!response.ok) throw new Error(history.error || "Riwayat tidak dapat dimuat.");
      loadedHistory = history;
      renderHistory();
    } catch (error) {
      showError("Maaf, riwayat chat tidak dapat dimuat. Silakan coba lagi.");
    }
  }

  async function resetHistory() {
    if (!window.confirm("Hapus seluruh riwayat chat?")) return;
    try {
      const response = await fetch("/api/chat/history", { method: "DELETE" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Riwayat tidak dapat dihapus.");
      loadedHistory = [];
      messages.replaceChildren();
    } catch (error) {
      showError("Maaf, riwayat chat tidak dapat dihapus. Silakan coba lagi.");
    }
  }

  learningMode.addEventListener("change", renderHistory);
  input.addEventListener("input", updateCounter);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage();
  });
  document.querySelectorAll(".quick-prompt").forEach((chip) => {
    chip.addEventListener("click", () => sendMessage(chip.textContent));
  });
  resetButton.addEventListener("click", resetHistory);

  updateCounter();
  loadHistory();
});
