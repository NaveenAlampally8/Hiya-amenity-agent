const API_BASE = "http://localhost:8000";

// DOM elements
const recordBtn = document.getElementById("recordBtn");
const stopBtn = document.getElementById("stopBtn");
const resetBtn = document.getElementById("resetBtn");
const statusDiv = document.getElementById("status");
const conversationDiv = document.getElementById("conversation");

// Recording state
let mediaRecorder;
let audioChunks = [];
let isRecording = false;

// Initialize
document.addEventListener("DOMContentLoaded", () => {
  setupEventListeners();
  checkMicrophonePermission();
});

function setupEventListeners() {
  recordBtn.addEventListener("click", startRecording);
  stopBtn.addEventListener("click", stopRecording);
  resetBtn.addEventListener("click", resetConversation);
}

async function checkMicrophonePermission() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    updateStatus('Ready to help! Click "Start Recording" to begin.', "ready");
  } catch (error) {
    updateStatus(
      "⚠️ Microphone access denied. Please enable microphone permissions.",
      "error"
    );
    recordBtn.disabled = true;
  }
}

async function startRecording() {
  try {
    // Clear empty state
    const emptyState = conversationDiv.querySelector(".empty-state");
    if (emptyState) {
      emptyState.remove();
    }

    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });

    mediaRecorder = new MediaRecorder(stream, {
      mimeType: "audio/webm;codecs=opus",
    });

    audioChunks = [];

    mediaRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        audioChunks.push(event.data);
      }
    };

    mediaRecorder.onstop = async () => {
      const audioBlob = new Blob(audioChunks, { type: "audio/webm" });
      await processAudio(audioBlob);
      stream.getTracks().forEach((track) => track.stop());
    };

    mediaRecorder.start();
    isRecording = true;

    // UI updates
    recordBtn.style.display = "none";
    stopBtn.style.display = "flex";
    recordBtn.classList.add("recording");
    updateStatus("🎤 Listening... Speak now!", "listening");
  } catch (error) {
    console.error("Error starting recording:", error);
    updateStatus("Error accessing microphone: " + error.message, "error");
  }
}

function stopRecording() {
  if (mediaRecorder && isRecording) {
    mediaRecorder.stop();
    isRecording = false;

    // UI updates
    recordBtn.style.display = "flex";
    stopBtn.style.display = "none";
    recordBtn.classList.remove("recording");
    updateStatus("⏳ Processing your request...", "processing");
  }
}

async function processAudio(audioBlob) {
  try {
    // Create FormData
    const formData = new FormData();
    formData.append("audio", audioBlob, "audio.webm");

    // Send to backend
    const response = await fetch(`${API_BASE}/chat/voice`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`Server error: ${response.status}`);
    }

    // Get transcript from headers
    const encoding = response.headers.get("X-Encoding");
    let userTranscript = response.headers.get("X-Transcript");
    let agentResponseText = response.headers.get("X-Response-Text");

    // Decode base64 if needed
    if (encoding === "base64") {
      try {
        // Decode base64 to UTF-8
        userTranscript = decodeURIComponent(escape(atob(userTranscript)));
        agentResponseText = decodeURIComponent(escape(atob(agentResponseText)));
      } catch (e) {
        console.error("Error decoding base64:", e);
      }
    }

    // Add user message to conversation
    if (userTranscript) {
      addMessageToConversation(userTranscript, "user");
    }

    // Get audio response
    const audioData = await response.blob();

    // Add agent message to conversation
    if (agentResponseText) {
      addMessageToConversation(agentResponseText, "agent");
    }

    // Play audio response
    updateStatus("🔊 Playing response...", "speaking");
    await playAudio(audioData);

    updateStatus('Ready! Click "Start Recording" to continue.', "ready");
  } catch (error) {
    console.error("Error processing audio:", error);
    updateStatus("❌ Error: " + error.message, "error");

    // Fallback to text-based chat
    setTimeout(() => {
      updateStatus("Ready to try again.", "ready");
    }, 3000);
  }
}

function playAudio(audioBlob) {
  return new Promise((resolve, reject) => {
    const audio = new Audio(URL.createObjectURL(audioBlob));

    audio.onended = () => {
      URL.revokeObjectURL(audio.src);
      resolve();
    };

    audio.onerror = (error) => {
      URL.revokeObjectURL(audio.src);
      reject(error);
    };

    audio.play().catch(reject);
  });
}

function addMessageToConversation(text, sender) {
  const messageDiv = document.createElement("div");
  messageDiv.className = `message ${sender}-message`;

  const textDiv = document.createElement("div");
  textDiv.textContent = text;

  const timestampDiv = document.createElement("div");
  timestampDiv.className = "timestamp";
  timestampDiv.textContent = new Date().toLocaleTimeString();

  messageDiv.appendChild(textDiv);
  messageDiv.appendChild(timestampDiv);

  conversationDiv.appendChild(messageDiv);
  conversationDiv.scrollTop = conversationDiv.scrollHeight;
}

async function resetConversation() {
  try {
    await fetch(`${API_BASE}/reset`, { method: "POST" });

    // Clear conversation
    conversationDiv.innerHTML = `
            <div class="empty-state">
                <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"/>
                </svg>
                <p>Conversation reset. Start fresh!</p>
            </div>
        `;

    updateStatus("Conversation reset. Ready for a new booking!", "ready");
  } catch (error) {
    console.error("Error resetting conversation:", error);
    updateStatus("Error resetting conversation", "error");
  }
}

function updateStatus(message, state) {
  statusDiv.textContent = message;
  statusDiv.className = "status " + state;
}

// Test backend connection on load
fetch(`${API_BASE}/health`)
  .then((response) => response.json())
  .then((data) => {
    console.log("Backend connected:", data);
  })
  .catch((error) => {
    console.error("Backend connection failed:", error);
    updateStatus(
      "⚠️ Cannot connect to backend. Make sure the server is running on port 8000.",
      "error"
    );
    recordBtn.disabled = true;
  });
