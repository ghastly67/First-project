(() => {
  const $ = (id) => document.getElementById(id);
  const backendInput = $("backendUrl");
  const listenButton = $("listenButton");
  const listenLabel = $("listenLabel");
  const transcriptNode = $("transcript");
  const responseNode = $("response");
  const statusText = $("statusText");
  const statusDot = $("statusDot");
  const speakAgain = $("speakAgain");
  const sendFeedback = $("sendFeedback");
  let lastTaskId = "";
  let lastReply = "Ready.";
  let recognition = null;
  let listening = false;

  const savedUrl = localStorage.getItem("orion_backend_url") || "";
  backendInput.value = savedUrl;

  function speak(text) {
    lastReply = text || "I have no response.";
    responseNode.textContent = lastReply;
    speakAgain.disabled = false;
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(lastReply);
      utterance.rate = 1.02;
      utterance.pitch = 1;
      window.speechSynthesis.speak(utterance);
    }
  }

  function backendUrl() {
    return backendInput.value.trim().replace(/\/$/, "");
  }

  async function request(path, payload) {
    const base = backendUrl();
    if (!base) throw new Error("Set the backend URL first.");
    const response = await fetch(base + path, {
      method: payload ? "POST" : "GET",
      headers: payload ? { "Content-Type": "application/json" } : {},
      body: payload ? JSON.stringify(payload) : undefined
    });
    if (!response.ok) throw new Error("Backend returned " + response.status);
    return response.json();
  }

  async function sendCommand(text) {
    transcriptNode.textContent = text;
    speak("Working on that.");
    try {
      const data = await request("/api/voice", { transcript: text });
      speak(data.response || "The task completed without a text response.");
      if (data.research && data.research.length) {
        const lines = data.research.slice(0, 4).map((item, i) =>
          (i + 1) + ". " + (item.title || item.briefTitle || "Untitled") +
          (item.url ? " " + item.url : "")
        );
        responseNode.textContent += "\n\n" + lines.join("\n");
      }
      if (data.task_id) {
        lastTaskId = data.task_id;
        responseNode.dataset.taskId = data.task_id;
        sendFeedback.disabled = false;
      }
    } catch (error) {
      speak("I couldn't reach the ORION backend. " + error.message);
    }
  }

  function finishListening() {
    listening = false;
    listenButton.classList.remove("listening");
    listenLabel.textContent = "Tap to speak";
  }

  function beginListening() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      speak("Speech recognition is not available in this browser. Use the quick command buttons or another supported speech service.");
      return;
    }
    recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.onstart = () => {
      listening = true;
      listenButton.classList.add("listening");
      listenLabel.textContent = "Listening… tap to stop";
    };
    recognition.onresult = (event) => {
      let finalText = "";
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        if (event.results[i].isFinal) finalText += transcript;
        else interim += transcript;
      }
      transcriptNode.textContent = finalText || interim || "Listening…";
      if (finalText.trim()) {
        finishListening();
        sendCommand(finalText.trim());
      }
    };
    recognition.onerror = (event) => {
      finishListening();
      if (event.error !== "aborted") speak("Speech input error: " + event.error);
    };
    recognition.onend = finishListening;
    try { recognition.start(); } catch (error) { finishListening(); speak(error.message); }
  }

  listenButton.addEventListener("click", () => {
    if (listening && recognition) recognition.stop();
    else beginListening();
  });

  speakAgain.addEventListener("click", () => speak(lastReply));

  $("saveUrl").addEventListener("click", () => {
    localStorage.setItem("orion_backend_url", backendUrl());
    speak("Backend address saved on this device.");
  });

  $("checkStatus").addEventListener("click", async () => {
    try {
      const data = await request("/health");
      statusText.textContent = "Backend online · " + (data.version || "ORION");
      statusDot.className = "dot ok";
      speak("ORION backend is online.");
    } catch (error) {
      statusText.textContent = "Backend not reachable";
      statusDot.className = "dot bad";
      speak(error.message);
    }
  });

  document.querySelectorAll("[data-command]").forEach((button) => {
    button.addEventListener("click", () => sendCommand(button.dataset.command));
  });

  sendFeedback.addEventListener("click", async () => {
    if (!lastTaskId) return;
    try {
      await request("/api/feedback", {
        task_id: lastTaskId,
        rating: Number($("rating").value),
        correction: $("correction").value.trim()
      });
      speak("Feedback saved. ORION can use it to propose a tested improvement.");
      sendFeedback.disabled = true;
    } catch (error) {
      speak("Feedback was not saved. " + error.message);
    }
  });

  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("./service-worker.js").catch(() => {});
  }
})();
