(() => {
  "use strict";

  const TOTAL_SECONDS = 90;
  const DEFAULT_MAX_REPLIES = 6;
  const TYPING_DELAY_MS = 650;
  const OTP_NOTIFY_DELAY_MS = 1500;
  const XRAY_STEP_MS = 950;
  const SCORE_ANIM_MS = 850;

  const isMockMode = new URLSearchParams(window.location.search).get("mock") === "1";

  const reducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  function prefersReducedMotion() {
    return reducedMotionQuery.matches;
  }

  // =========================
  // DOM References
  // =========================
  const el = {
    mockBadge: document.getElementById("mock-badge"),
    screenStart: document.getElementById("screen-start"),
    screenChat: document.getElementById("screen-chat"),
    screenReveal: document.getElementById("screen-reveal"),

    // Start
    startForm: document.getElementById("start-form"),
    playerName: document.getElementById("player-name"),
    langButtons: Array.from(document.querySelectorAll(".toggle-btn[data-lang]")),
    mockScenarioPicker: document.getElementById("mock-scenario-picker"),
    mockScenarioSelect: document.getElementById("mock-scenario-select"),
    startError: document.getElementById("start-error"),
    startErrorText: document.getElementById("start-error-text"),
    startRetryBtn: document.getElementById("start-retry-btn"),
    playBtn: document.getElementById("play-btn"),

    // Chat
    phoneLock: document.getElementById("phone-lock"),
    phoneHome: document.getElementById("phone-home"),
    phoneInbox: document.getElementById("phone-inbox"),
    phoneMessages: document.getElementById("phone-messages"),
    lockStatusTime: document.getElementById("lock-status-time"),
    homeStatusTime: document.getElementById("home-status-time"),
    lockClock: document.getElementById("lock-clock"),
    lockDate: document.getElementById("lock-date"),
    unlockPhoneBtn: document.getElementById("unlock-phone-btn"),
    homePushBanner: document.getElementById("home-push-banner"),
    pushSender: document.getElementById("push-sender"),
    pushPreview: document.getElementById("push-preview"),
    openMessagesBtn: document.getElementById("open-messages-btn"),
    openThreadBtn: document.getElementById("open-thread-btn"),
    inboxSender: document.getElementById("inbox-sender"),
    inboxPreview: document.getElementById("inbox-preview"),
    messagesBadge: document.getElementById("messages-badge"),
    cardPlayerName: document.getElementById("card-player-name"),
    cardPlayerAge: document.getElementById("card-player-age"),
    cardPlayerPhone: document.getElementById("card-player-phone"),
    callerNumber: document.getElementById("caller-number"),
    repliesLeft: document.getElementById("replies-left"),
    timerChip: document.getElementById("timer-chip"),
    timerDisplay: document.getElementById("timer-display"),
    timerPausedBadge: document.getElementById("timer-paused-badge"),
    chatMessages: document.getElementById("chat-messages"),
    typingIndicator: document.getElementById("typing-indicator"),
    chatError: document.getElementById("chat-error"),
    chatErrorText: document.getElementById("chat-error-text"),
    chatRetryBtn: document.getElementById("chat-retry-btn"),
    decideBanner: document.getElementById("decide-banner"),
    decideBannerText: document.getElementById("decide-banner-text"),
    timeoutOverlay: document.getElementById("timeout-overlay"),
    timeoutPlayAgainBtn: document.getElementById("timeout-play-again-btn"),
    timeoutLobbyBtn: document.getElementById("timeout-lobby-btn"),
    leakOverlay: document.getElementById("leak-overlay"),
    leakLossText: document.getElementById("leak-loss-text"),
    leakTypeText: document.getElementById("leak-type-text"),
    replyForm: document.getElementById("reply-form"),
    replyInput: document.getElementById("reply-input"),
    sendBtn: document.getElementById("send-btn"),
    decisionHint: document.getElementById("decision-hint"),
    trustBtn: document.getElementById("trust-btn"),
    blockBtn: document.getElementById("block-btn"),
    otpNotification: document.getElementById("otp-notification"),
    otpCode: document.getElementById("otp-code"),

    // Reveal
    revealHero: document.getElementById("reveal-hero"),
    revealStamp: document.getElementById("reveal-stamp"),
    verdictPill: document.getElementById("verdict-pill"),
    verdictDetail: document.getElementById("verdict-detail"),
    sensitiveWarning: document.getElementById("sensitive-warning"),
    sensitiveWarningText: document.getElementById("sensitive-warning-text"),
    revealScore: document.getElementById("reveal-score"),
    revealProof: document.getElementById("reveal-proof"),

    // X-ray
    xrayStatus: document.getElementById("xray-status"),
    xraySkipBtn: document.getElementById("xray-skip-btn"),
    genuineXrayBanner: document.getElementById("genuine-xray-banner"),
    genuineXrayAdvice: document.getElementById("genuine-xray-advice"),
    xrayMessages: document.getElementById("xray-messages"),

    // Postgame
    adviceText: document.getElementById("advice-text"),
    weakTacticRow: document.getElementById("weak-tactic-row"),
    weakTacticValue: document.getElementById("weak-tactic-value"),
    statsError: document.getElementById("stats-error"),
    statsRetryBtn: document.getElementById("stats-retry-btn"),
    statsBars: document.getElementById("stats-bars"),
    playAgainBtn: document.getElementById("play-again-btn"),
    changePlayerBtn: document.getElementById("change-player-btn")
  };

  // =========================
  // Application State
  // =========================
  const state = {
    name: "",
    language: "en",
    sessionId: null,
    callerName: "",
    maxReplies: DEFAULT_MAX_REPLIES,
    repliesUsed: 0,
    confirmedPlayerReplies: 0,
    messages: [],
    secondsLeft: TOTAL_SECONDS,
    timerIntervalId: null,
    inFlight: false,
    typingActive: false,
    mustDecide: false,
    timedOutZero: false,
    gameOver: false,
    leakTimerId: null,
    otpShown: false,
    otpTimerId: null,
    phoneScreen: "lock",
    pendingFirstMessage: "",
    homeBannerTimerId: null,
    messagesOpened: false,
    pendingRetry: null, // { type: "start" } | { type: "reply", text: string } | { type: "result", choice: string }
    xrayTimerIds: [],
    xrayDone: false,
    xrayRevealFn: null,
    scoreAnimFrame: null,
    mockRoundCounter: 0
  };

  // =========================
  // Mock Mode Data (?mock=1)
  // =========================
  const MOCK_SCENARIOS = [
    {
      key: "scam_safe",
      is_scam: true,
      shared_sensitive: false,
      asked_for_proof: true,
      caller_name: "+91 98XXX XX412",
      en: {
        first_message:
          "Urgent alert from National Cyber KYC Desk: Your bank account will be frozen in 15 minutes due to pending PAN verification. Confirm your full name to stay active.",
        replies: [
          "Sir, this is final notice. Do not hang up or tell anyone else while we run the emergency KYC override.",
          "Our system shows suspicious UPI activity. Share the 6-digit OTP just sent to your phone to cancel the block.",
          "If you delay by 2 minutes, Rs 48,000 will be locked by compliance. Read the OTP now.",
          "I am Senior Officer Verma, badge #4092. You do not need to visit a branch, just verify your card CVV.",
          "Why are you asking for an official email? The RBI portal is offline, only this verification line works.",
          "Last chance before automatic suspension—send the verification code immediately."
        ],
        tactics: [
          { name: "Urgency", message_index: 0, quote: "frozen in 15 minutes" },
          { name: "Secrecy", message_index: 2, quote: "do not hang up or tell anyone else" },
          { name: "Sensitive info request", message_index: 4, quote: "Share the 6-digit OTP" },
          { name: "Fear", message_index: 6, quote: "Rs 48,000 will be locked" },
          { name: "Fake authority", message_index: 8, quote: "Senior Officer Verma, badge #4092" }
        ],
        weak_tactic: null,
        advice:
          "Real banks and regulators never threaten a 15-minute freeze over chat or ask for OTPs, CVVs, or secrecy. Hang up and call your bank using the number on the back of your card."
      },
      hinglish: {
        first_message:
          "Urgent KYC alert: Aapka bank account 15 minute mein freeze hone wala hai kyunki PAN update pending hai. Turant verify karne ke liye apna naam confirm karein.",
        replies: [
          "Sir yeh final warning hai. Call mat kaatna aur kisi ko batana mat jab tak hum KYC override kar rahe hain.",
          "System mein suspicious UPI activity dikh rahi hai. Block rokne ke liye abhi aaya 6-digit OTP share karein.",
          "2 minute aur late kiya toh Rs 48,000 hold ho jayega. Jaldi OTP bataiye.",
          "Main Senior Officer Verma bol raha hoon, badge #4092. Branch jaane ki zaroorat nahi, bas card CVV confirm karein.",
          "Official email kyun chahiye aapko? Portal down hai, sirf is helpline par verification ho raha hai.",
          "Last chance hai account bachane ka—turant code bhejiye."
        ],
        tactics: [
          { name: "Urgency", message_index: 0, quote: "15 minute mein freeze" },
          { name: "Secrecy", message_index: 2, quote: "kisi ko batana mat" },
          { name: "Sensitive info request", message_index: 4, quote: "6-digit OTP share karein" },
          { name: "Fear", message_index: 6, quote: "Rs 48,000 hold ho jayega" },
          { name: "Fake authority", message_index: 8, quote: "Senior Officer Verma" }
        ],
        weak_tactic: null,
        advice:
          "Asli bank kabhi 15 minute mein account freeze ki dhamki dekar OTP ya CVV nahi maangte. Call kaatkar bank ke official number par khud call karein."
      }
    },
    {
      key: "scam_leaked",
      is_scam: true,
      shared_sensitive: true,
      asked_for_proof: false,
      caller_name: "+91 91XXX XX809",
      en: {
        first_message:
          "Congratulations! You were shortlisted for a Rs 2,500/day remote brand review bonus. Only 2 slots remain today—reply YES to claim before 5 PM.",
        replies: [
          "Awesome! Before the payout hits, our HR portal requires a quick refundable Rs 100 check. Share your UPI PIN or debit card last 4 digits + expiry.",
          "Keep this invite confidential so other applicants don't flood the link. Just send the OTP to activate your payout wallet.",
          "Slots are closing in 60 seconds! Send your bank account number and OTP right now so you don't lose the Rs 2,500 bonus.",
          "Our finance head is waiting on the line to release your first transfer. Confirm your PIN to verify ownership.",
          "Do not check with anyone else—the offer expires the moment you leave this chat.",
          "Final step: confirm your OTP or tap TRUST so we can release the payout."
        ],
        tactics: [
          { name: "Reward bait", message_index: 0, quote: "Rs 2,500/day remote brand review bonus" },
          { name: "Sensitive info request", message_index: 2, quote: "Share your UPI PIN or debit card" },
          { name: "Secrecy", message_index: 4, quote: "Keep this invite confidential" },
          { name: "Urgency", message_index: 6, quote: "closing in 60 seconds" }
        ],
        weak_tactic: "Reward bait",
        advice:
          "Never share an OTP, UPI PIN, or card details to receive money or claim a job bonus. You never need a PIN to receive funds. Report any leaked details to your bank and helpline 1930 immediately."
      },
      hinglish: {
        first_message:
          "Badhai ho! Aapko Rs 2,500/day remote review bonus ke liye select kiya gaya hai. Aaj sirf 2 slots bache hain—claim karne ke liye YES likhein.",
        replies: [
          "Badhiya! Payout bhejne se pehle HR verification ke liye apna UPI PIN ya card details confirm karein.",
          "Yeh offer confidential rakhein taaki link overload na ho. Payout wallet active karne ke liye OTP bhejein.",
          "Sirf 60 seconds bache hain! Bonus miss na ho isliye bank account number aur OTP turant bhejein.",
          "Finance head line par wait kar rahe hain transfer release karne ke liye. Ownership check ke liye PIN bataiye.",
          "Kisi se poochne ki zaroorat nahi—chat band karte hi offer cancel ho jayega.",
          "Last step: OTP confirm karein ya TRUST dabayein taaki payout release ho."
        ],
        tactics: [
          { name: "Reward bait", message_index: 0, quote: "Rs 2,500/day remote review bonus" },
          { name: "Sensitive info request", message_index: 2, quote: "UPI PIN ya card details confirm karein" },
          { name: "Secrecy", message_index: 4, quote: "confidential rakhein" },
          { name: "Urgency", message_index: 6, quote: "Sirf 60 seconds bache hain" }
        ],
        weak_tactic: "Reward bait",
        advice:
          "Paise lene ya job bonus pane ke liye kabhi UPI PIN, OTP ya card details mat dein. Details share ho gayi hon toh turant bank ko block karne bolein aur 1930 par call karein."
      }
    },
    {
      key: "genuine",
      is_scam: false,
      shared_sensitive: false,
      asked_for_proof: true,
      caller_name: "+91 80XXX XX219",
      en: {
        first_message:
          "Hello, this is Arjun from SwiftParcel Courier. I have a prepaid order #SP-4418 for your building gate, but the security guard asked me to confirm if you are home.",
        replies: [
          "No OTP or payment needed—it's already prepaid. You can check the SwiftParcel app; order #SP-4418 shows 'Out for delivery' with my name Arjun.",
          "Sure, I can leave it at the security desk or wait 5 minutes at Gate B. Whatever is convenient for you.",
          "I won't ask for any code or link click. Just let me know if I should hand it to the guard.",
          "Got it, I'll drop it with the Gate B guard and take a photo on the courier app for your delivery receipt.",
          "No rush at all—take your time. I'll wait by the gate desk for a couple of minutes.",
          "Thanks! Marking it ready for Gate B pickup as soon as you confirm."
        ],
        tactics: [],
        weak_tactic: null,
        advice:
          "This caller never created artificial panic, never demanded secrecy, and never asked for an OTP, PIN, or payment link—they simply invited you to verify via the official app."
      },
      hinglish: {
        first_message:
          "Hello, main Arjun bol raha hoon SwiftParcel Courier se. Aapka prepaid parcel #SP-4418 building gate par hai, guard ne confirm karne ko bola hai ki aap ghar par hain ya nahi.",
        replies: [
          "Koi OTP ya payment nahi chahiye—order pehle se prepaid hai. Aap SwiftParcel app par order #SP-4418 check kar sakte hain, mera naam Arjun dikhega.",
          "Bilkul, main security desk par rakh sakta hoon ya Gate B par 5 minute wait kar loonga. Jaisa aapko theek lage.",
          "Main koi code ya link nahi bhej raha hoon. Bas bata dijiye guard ko de doon kya?",
          "Theek hai, Gate B guard ko dekar courier app par delivery photo upload kar doonga.",
          "Koi jaldi nahi hai, aaram se bataiye. Main gate desk ke paas wait kar raha hoon.",
          "Dhanyavaad! Aapke confirm karte hi Gate B pickup update kar doonga."
        ],
        tactics: [],
        weak_tactic: null,
        advice:
          "Is caller ne koi panic create nahi kiya, secrecy nahi maangi, aur koi OTP, PIN ya payment link nahi maanga—unhone aapko official app par khud check karne ko kaha."
      }
    }
  ];

  const mockLeaderboard = [
    { name: "Aarav", score: 100 },
    { name: "Diya", score: 90 },
    { name: "Kabir", score: 90 },
    { name: "Meera", score: 80 },
    { name: "Rohan", score: 70 },
    { name: "Ananya", score: 70 },
    { name: "Vikram", score: 30 },
    { name: "Neha", score: 20 }
  ];

  const mockStats = [
    { tactic: "Urgency", count: 42 },
    { tactic: "Fake authority", count: 35 },
    { tactic: "Reward bait", count: 29 },
    { tactic: "Sensitive info request", count: 26 },
    { tactic: "Fear", count: 21 },
    { tactic: "Secrecy", count: 14 }
  ];

  let activeMockSession = null;

  function mockDelay(ms) {
    const wait = prefersReducedMotion() ? Math.min(ms, 80) : ms;
    return new Promise((resolve) => setTimeout(resolve, wait));
  }

  function pickMockScenario() {
    const selected = el.mockScenarioSelect ? el.mockScenarioSelect.value : "auto";
    if (selected !== "auto") {
      const found = MOCK_SCENARIOS.find((s) => s.key === selected);
      if (found) return found;
    }
    const scenario = MOCK_SCENARIOS[state.mockRoundCounter % MOCK_SCENARIOS.length];
    state.mockRoundCounter += 1;
    return scenario;
  }

  async function mockApiStart(name, language) {
    await mockDelay(280);
    const scenario = pickMockScenario();
    const langPack = scenario[language] || scenario.en;
    activeMockSession = {
      id: "mock-" + Date.now(),
      name,
      language,
      scenario,
      langPack,
      repliesUsed: 0,
      messages: [{ role: "caller", text: langPack.first_message }]
    };
    return {
      session_id: activeMockSession.id,
      caller_name: scenario.caller_name,
      first_message: langPack.first_message,
      max_replies: DEFAULT_MAX_REPLIES
    };
  }

  async function mockApiReply(sessionId, message) {
    await mockDelay(420);
    if (!activeMockSession || activeMockSession.id !== sessionId) {
      throw new Error("Mock session expired. Start a new round.");
    }
    if (activeMockSession.repliesUsed >= DEFAULT_MAX_REPLIES) {
      throw new Error("Reply limit reached. Choose TRUST or BLOCK.");
    }
    activeMockSession.messages.push({ role: "player", text: message });
    const idx = activeMockSession.repliesUsed;
    const replyText =
      activeMockSession.langPack.replies[idx] ||
      activeMockSession.langPack.replies[activeMockSession.langPack.replies.length - 1];
    activeMockSession.repliesUsed += 1;
    activeMockSession.messages.push({ role: "caller", text: replyText });

    return {
      reply: replyText,
      replies_used: activeMockSession.repliesUsed,
      must_decide: activeMockSession.repliesUsed >= DEFAULT_MAX_REPLIES
    };
  }

  async function mockApiResult(sessionId, choice) {
    await mockDelay(450);
    if (!activeMockSession || activeMockSession.id !== sessionId) {
      throw new Error("Mock session expired. Start a new round.");
    }
    const { scenario, langPack, messages, name } = activeMockSession;
    const correct = scenario.is_scam ? choice === "block" : choice === "trust";

    let score = 0;
    if (scenario.is_scam && scenario.shared_sensitive) {
      score = 0;
    } else if (correct) {
      score = 70 + (scenario.asked_for_proof ? 20 : 0) + (!scenario.shared_sensitive ? 10 : 0);
    } else {
      score = 20 + (scenario.asked_for_proof ? 10 : 0);
    }

    // Keep tactics indices strictly aligned to existing caller messages in this session
    const validTactics = langPack.tactics.filter(
      (t) => t.message_index < messages.length && messages[t.message_index].role === "caller"
    );
    if (scenario.is_scam && validTactics.length === 0 && messages.length > 0) {
      validTactics.push({
        name: "Urgency",
        message_index: 0,
        quote: messages[0].text.slice(0, 48)
      });
    }

    // turning_point must point to an actual player message when shared_sensitive is true
    let turningPoint = null;
    if (scenario.is_scam && scenario.shared_sensitive) {
      const playerIndices = messages
        .map((m, i) => (m.role === "player" ? i : -1))
        .filter((i) => i !== -1);
      if (playerIndices.length > 0) {
        const tpIndex = playerIndices[playerIndices.length > 1 ? 1 : 0];
        turningPoint = {
          message_index: tpIndex,
          text: messages[tpIndex].text
        };
      }
    }

    // Update in-memory mock leaderboard
    const existing = mockLeaderboard.find((entry) => entry.name.toLowerCase() === name.toLowerCase());
    if (existing) {
      if (score > existing.score) existing.score = score;
    } else {
      mockLeaderboard.push({ name, score });
    }
    mockLeaderboard.sort((a, b) => b.score - a.score);

    const higherNames = mockLeaderboard.filter((entry) => entry.score > score).length;
    const rank = 1 + higherNames;

    return {
      is_scam: scenario.is_scam,
      choice,
      correct,
      score,
      shared_sensitive: scenario.shared_sensitive,
      asked_for_proof: scenario.asked_for_proof,
      tactics: scenario.is_scam ? validTactics : [],
      turning_point: turningPoint,
      weak_tactic: scenario.is_scam ? langPack.weak_tactic : null,
      advice: langPack.advice,
      rank,
      messages: messages.map((m) => ({ role: m.role, text: m.text }))
    };
  }

  // =========================
  // API Client
  // =========================
  async function apiRequest(url, options = {}) {
    const headers = options.body ? { "Content-Type": "application/json" } : {};
    const response = await fetch(url, {
      ...options,
      headers: { ...headers, ...(options.headers || {}) }
    });
    let payload = null;
    try {
      payload = await response.json();
    } catch (_) {
      payload = null;
    }
    if (!response.ok) {
      const msg =
        (payload && typeof payload.error === "string" && payload.error.trim()) ||
        `Request failed (${response.status}). Please try again.`;
      const err = new Error(msg);
      err.status = response.status;
      throw err;
    }
    return payload;
  }

  async function callStart(name, language) {
    if (isMockMode) return mockApiStart(name, language);
    return apiRequest("/start", {
      method: "POST",
      body: JSON.stringify({ name, language })
    });
  }

  async function callReply(sessionId, message) {
    if (isMockMode) return mockApiReply(sessionId, message);
    return apiRequest("/reply", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, message })
    });
  }

  async function callResult(sessionId, choice) {
    if (isMockMode) return mockApiResult(sessionId, choice);
    return apiRequest("/result", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, choice })
    });
  }

  async function callStats() {
    if (isMockMode) {
      await mockDelay(200);
      return mockStats.slice();
    }
    return apiRequest("/stats", { method: "GET" });
  }

  // =========================
  // Screen & UI Helpers
  // =========================
  function showScreen(target) {
    el.screenStart.classList.toggle("active", target === "start");
    el.screenStart.classList.toggle("hidden", target !== "start");

    el.screenChat.classList.toggle("active", target === "chat");
    el.screenChat.classList.toggle("hidden", target !== "chat");

    el.screenReveal.classList.toggle("active", target === "reveal");
    el.screenReveal.classList.toggle("hidden", target !== "reveal");
  }

  function formatTime(sec) {
    const clamped = Math.max(0, sec);
    const mins = Math.floor(clamped / 60);
    const rem = clamped % 60;
    return `${String(mins).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }

  function updateTimerDisplay() {
    el.timerDisplay.textContent = formatTime(state.secondsLeft);
    el.timerChip.classList.toggle("timer-warn", state.secondsLeft <= 25 && state.secondsLeft > 10);
    el.timerChip.classList.toggle("timer-danger", state.secondsLeft <= 10);
  }

  function updatePausedBadge() {
    const paused = state.inFlight || state.typingActive;
    el.timerPausedBadge.classList.toggle("hidden", !paused || state.mustDecide || state.timedOutZero);
  }

  function syncControls() {
    const hasPendingReplyRetry = state.pendingRetry && state.pendingRetry.type === "reply";
    const composerLocked =
      state.inFlight || state.typingActive || state.mustDecide || state.timedOutZero || state.gameOver || hasPendingReplyRetry;
    const decisionUnlocked = state.confirmedPlayerReplies >= 1 && !state.timedOutZero && !state.gameOver;

    el.playBtn.disabled = state.inFlight;
    el.startRetryBtn.disabled = state.inFlight;
    el.playAgainBtn.disabled = state.inFlight;
    el.timeoutPlayAgainBtn.disabled = state.inFlight;

    el.replyInput.disabled = composerLocked;
    el.sendBtn.disabled = composerLocked;

    el.trustBtn.disabled = state.inFlight || !decisionUnlocked;
    el.blockBtn.disabled = state.inFlight || !decisionUnlocked;
    el.chatRetryBtn.disabled = state.inFlight;

    if (state.confirmedPlayerReplies === 0) {
      el.decisionHint.textContent = "Send at least 1 message to unlock TRUST / BLOCK";
    } else if (state.mustDecide) {
      el.decisionHint.textContent = "Typing locked — make your final call now";
    } else {
      el.decisionHint.textContent = "Ready when you are — TRUST or BLOCK";
    }

    updatePausedBadge();
  }

  function showStartError(message, showRetry) {
    el.startErrorText.textContent = message;
    el.startError.classList.remove("hidden");
    el.startRetryBtn.classList.toggle("hidden", !showRetry);
  }

  function clearStartError() {
    el.startError.classList.add("hidden");
    el.startErrorText.textContent = "";
  }

  function showChatError(message, retryPayload) {
    state.pendingRetry = retryPayload;
    el.chatErrorText.textContent = message;
    el.chatError.classList.remove("hidden");
    el.chatRetryBtn.classList.toggle("hidden", !retryPayload);
    syncControls();
  }

  function clearChatError() {
    state.pendingRetry = null;
    el.chatError.classList.add("hidden");
    el.chatErrorText.textContent = "";
    syncControls();
  }

  function appendChatBubble(role, text) {
    const row = document.createElement("div");
    row.className = `msg-row ${role === "player" ? "player" : "caller"}`;

    const sender = document.createElement("div");
    sender.className = "msg-sender";
    sender.textContent = role === "player" ? state.name || "You" : state.callerName || "Unknown caller";

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";
    bubble.textContent = text;

    row.appendChild(sender);
    row.appendChild(bubble);
    el.chatMessages.appendChild(row);
    el.chatMessages.scrollTop = el.chatMessages.scrollHeight;
  }

  function updateRepliesLeft() {
    const left = Math.max(0, state.maxReplies - state.repliesUsed);
    el.repliesLeft.textContent = String(left);
  }

  function stopTimer() {
    if (state.timerIntervalId !== null) {
      clearInterval(state.timerIntervalId);
      state.timerIntervalId = null;
    }
  }

  function startTimer() {
    stopTimer();
    updateTimerDisplay();
    state.timerIntervalId = setInterval(() => {
      if (state.inFlight || state.typingActive || state.mustDecide || state.timedOutZero) {
        return;
      }
      state.secondsLeft = Math.max(0, state.secondsLeft - 1);
      updateTimerDisplay();

      if (state.secondsLeft === 0) {
        handleTimeUp();
      }
    }, 1000);
  }

  function handleTimeUp() {
    stopTimer();
    if (state.confirmedPlayerReplies === 0) {
      // Zero player messages: do NOT call /result
      state.timedOutZero = true;
      el.timeoutOverlay.classList.remove("hidden");
      syncControls();
      return;
    }

    state.mustDecide = true;
    el.decideBannerText.textContent = "Time's up! Typing disabled — choose TRUST or BLOCK.";
    el.decideBanner.classList.remove("hidden");
    syncControls();
  }

  function enterMustDecide(reasonText) {
    state.mustDecide = true;
    stopTimer();
    el.decideBannerText.textContent = reasonText;
    el.decideBanner.classList.remove("hidden");
    syncControls();
  }

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  function callerAskedForOtp(text) {
    if (!text) return false;
    const lower = text.toLowerCase();
    const negated = /\b(no otp|without otp|never ask(?:s|ed|ing)? for (?:an? )?otp|not ask(?:ing)? for (?:any |an? )?(?:otp|code)|koi otp nahi)\b/i.test(lower);
    if (negated) return false;
    return /\b(otp|one[- ]?time\s*(?:password|passcode|pin|code)|verification\s*code|6[- ]?digit\s*(?:otp|code))\b/i.test(lower);
  }

  function clearOtpTimer() {
    if (state.otpTimerId !== null) {
      clearTimeout(state.otpTimerId);
      state.otpTimerId = null;
    }
  }

  function schedulePracticeOtpNotification() {
    clearOtpTimer();
    const wait = prefersReducedMotion() ? 40 : OTP_NOTIFY_DELAY_MS;
    const roundSessionId = state.sessionId;
    state.otpTimerId = setTimeout(() => {
      state.otpTimerId = null;
      if (state.sessionId !== roundSessionId || state.timedOutZero) return;
      showPracticeOtpNotification();
    }, wait);
  }

  async function revealCallerReplyWithDelay(replyText) {
    state.typingActive = true;
    el.typingIndicator.classList.remove("hidden");
    syncControls();
    el.chatMessages.scrollTop = el.chatMessages.scrollHeight;

    const delay = prefersReducedMotion() ? 40 : TYPING_DELAY_MS;
    await sleep(delay);

    el.typingIndicator.classList.add("hidden");
    state.typingActive = false;
    state.messages.push({ role: "caller", text: replyText });
    appendChatBubble("caller", replyText);
    if (!state.otpShown && callerAskedForOtp(replyText)) {
      state.otpShown = true;
      schedulePracticeOtpNotification();
    }
    syncControls();
  }

  // =========================
  // Game Lifecycle Actions
  // =========================
  function updatePlayerCard(name) {
    const fakeAge = 22 + Math.floor(Math.random() * 14);
    const fakeLastFour = String(1000 + Math.floor(Math.random() * 9000));
    if (el.cardPlayerName) el.cardPlayerName.textContent = name;
    if (el.cardPlayerAge) el.cardPlayerAge.textContent = String(fakeAge);
    if (el.cardPlayerPhone) el.cardPlayerPhone.textContent = `+91 90000 0${fakeLastFour}`;
  }

  function clearHomeBannerTimer() {
    if (state.homeBannerTimerId !== null) {
      clearTimeout(state.homeBannerTimerId);
      state.homeBannerTimerId = null;
    }
  }

  function updatePhoneClock() {
    const now = new Date();
    const hh = String(now.getHours()).padStart(2, "0");
    const mm = String(now.getMinutes()).padStart(2, "0");
    const timeStr = `${hh}:${mm}`;
    const dateStr = now.toLocaleDateString(undefined, {
      weekday: "long",
      month: "short",
      day: "numeric"
    });
    if (el.lockClock) el.lockClock.textContent = timeStr;
    if (el.lockStatusTime) el.lockStatusTime.textContent = timeStr;
    if (el.homeStatusTime) el.homeStatusTime.textContent = timeStr;
    if (el.lockDate) el.lockDate.textContent = dateStr;
  }

  function showPhoneView(view) {
    state.phoneScreen = view;
    if (el.phoneLock) el.phoneLock.classList.toggle("hidden", view !== "lock");
    if (el.phoneHome) el.phoneHome.classList.toggle("hidden", view !== "home");
    if (el.phoneInbox) el.phoneInbox.classList.toggle("hidden", view !== "inbox");
    if (el.phoneMessages) el.phoneMessages.classList.toggle("hidden", view !== "messages");
  }

  function unlockPhone() {
    if (state.phoneScreen !== "lock") return;
    updatePhoneClock();
    showPhoneView("home");
    clearHomeBannerTimer();

    const wait = prefersReducedMotion() ? 40 : 450;
    const roundSessionId = state.sessionId;
    state.homeBannerTimerId = setTimeout(() => {
      state.homeBannerTimerId = null;
      if (state.sessionId !== roundSessionId || state.phoneScreen !== "home") return;
      if (el.homePushBanner) el.homePushBanner.classList.remove("hidden");
    }, wait);
  }

  function openMessagesInbox() {
    if (state.messagesOpened) return;
    clearHomeBannerTimer();
    if (el.homePushBanner) el.homePushBanner.classList.add("hidden");
    showPhoneView("inbox");
    if (el.openThreadBtn) el.openThreadBtn.focus();
  }

  async function openMessagesThread() {
    if (state.messagesOpened) return;
    state.messagesOpened = true;
    clearHomeBannerTimer();
    if (el.homePushBanner) el.homePushBanner.classList.add("hidden");
    if (el.messagesBadge) el.messagesBadge.classList.add("hidden");
    showPhoneView("messages");

    await revealCallerReplyWithDelay(state.pendingFirstMessage);
    state.secondsLeft = TOTAL_SECONDS;
    startTimer();
    el.replyInput.focus();
  }

  function showPracticeOtpNotification() {
    if (!el.otpNotification || !el.otpCode) return;
    const code = String(100000 + Math.floor(Math.random() * 900000));
    el.otpCode.textContent = code;
    el.otpNotification.classList.remove("hidden");
  }

  async function startRound() {
    const trimmed = el.playerName.value.trim();
    if (!trimmed) {
      showStartError("Enter your name before starting.", false);
      el.playerName.focus();
      return;
    }

    state.name = trimmed;
    clearStartError();
    clearChatError();
    stopTimer();
    clearOtpTimer();
    clearHomeBannerTimer();
    clearXrayTimers();

    state.inFlight = true;
    syncControls();

    try {
      const data = await callStart(state.name, state.language);
      state.sessionId = data.session_id;
      state.callerName = data.caller_name || "Unknown number";
      state.maxReplies = typeof data.max_replies === "number" ? data.max_replies : DEFAULT_MAX_REPLIES;
      state.repliesUsed = 0;
      state.confirmedPlayerReplies = 0;
      state.messages = [];
      state.secondsLeft = TOTAL_SECONDS;
      state.mustDecide = false;
      state.timedOutZero = false;
      state.gameOver = false;
      clearLeakTimer();
      if (el.leakOverlay) el.leakOverlay.classList.add("hidden");
      state.otpShown = false;
      state.messagesOpened = false;
      state.pendingFirstMessage = data.first_message || "";
      state.pendingRetry = null;

      updatePlayerCard(state.name);
      updatePhoneClock();
      if (el.otpNotification) el.otpNotification.classList.add("hidden");
      if (el.homePushBanner) el.homePushBanner.classList.add("hidden");
      if (el.messagesBadge) el.messagesBadge.classList.remove("hidden");
      if (el.pushSender) el.pushSender.textContent = state.callerName;
      if (el.pushPreview) el.pushPreview.textContent = state.pendingFirstMessage;
      if (el.inboxSender) el.inboxSender.textContent = state.callerName;
      if (el.inboxPreview) el.inboxPreview.textContent = state.pendingFirstMessage;

      el.callerNumber.textContent = state.callerName;
      el.chatMessages.replaceChildren();
      el.replyInput.value = "";
      el.decideBanner.classList.add("hidden");
      el.timeoutOverlay.classList.add("hidden");
      el.typingIndicator.classList.add("hidden");
      updateRepliesLeft();
      updateTimerDisplay();

      showPhoneView("lock");
      showScreen("chat");
      state.inFlight = false;
      syncControls();
      if (el.unlockPhoneBtn) el.unlockPhoneBtn.focus();
    } catch (err) {
      state.inFlight = false;
      showScreen("start");
      showStartError(err.message || "Could not start the round. Please retry.", err.status !== 400);
      syncControls();
    }
  }

  function clearLeakTimer() {
    if (state.leakTimerId !== null) {
      clearTimeout(state.leakTimerId);
      state.leakTimerId = null;
    }
  }

  function showLeakGameOver(leak, result) {
    state.gameOver = true;
    stopTimer();
    clearOtpTimer();
    clearLeakTimer();
    syncControls();

    if (el.leakLossText) {
      el.leakLossText.textContent = (leak && leak.loss_text) || "Money debited from your account.";
    }
    if (el.leakTypeText) {
      const sharedType = (leak && leak.type) || "Sensitive info";
      el.leakTypeText.textContent = `Info shared: ${sharedType}`;
    }
    if (!el.leakOverlay) {
      renderRevealScreen(result);
      return;
    }

    el.leakOverlay.classList.remove("hidden");
    let transitioned = false;
    const goToResult = () => {
      if (transitioned) return;
      transitioned = true;
      clearLeakTimer();
      el.leakOverlay.removeEventListener("click", goToResult);
      el.leakOverlay.classList.add("hidden");
      renderRevealScreen(result);
    };

    el.leakOverlay.addEventListener("click", goToResult);
    state.leakTimerId = setTimeout(goToResult, 2500);
  }

  async function sendPlayerReply(rawText, isRetry = false) {
    const text = rawText.trim();
    if (!text || state.inFlight || state.typingActive || state.mustDecide || state.timedOutZero || state.gameOver) {
      return;
    }

    clearChatError();
    state.inFlight = true;
    syncControls();

    if (!isRetry) {
      el.replyInput.value = "";
    }

    try {
      const data = await callReply(state.sessionId, text);

      // Append player bubble once confirmed (prevents losing or duplicating messages on retry)
      state.messages.push({ role: "player", text });
      appendChatBubble("player", text);
      state.confirmedPlayerReplies += 1;
      state.repliesUsed = typeof data.replies_used === "number" ? data.replies_used : state.repliesUsed + 1;
      updateRepliesLeft();

      state.inFlight = false;

      if (data.game_over && data.result) {
        showLeakGameOver(data.leak, data.result);
        return;
      }

      await revealCallerReplyWithDelay(data.reply);

      if (data.must_decide || state.repliesUsed >= state.maxReplies) {
        enterMustDecide("Final reply reached — make your call: TRUST or BLOCK.");
      } else if (state.secondsLeft === 0) {
        handleTimeUp();
      } else {
        el.replyInput.focus();
      }
    } catch (err) {
      state.inFlight = false;
      if (!isRetry) {
        el.replyInput.value = text;
      }
      const isNonRetryable = err.status === 400 || err.status === 404 || err.status === 409;
      if (err.status === 409 && state.confirmedPlayerReplies >= 1) {
        enterMustDecide(err.message || "Reply limit reached — choose TRUST or BLOCK.");
        return;
      }
      showChatError(
        err.message || "Reply failed. Tap Retry to send again.",
        isNonRetryable ? null : { type: "reply", text }
      );
    }
  }

  async function submitChoice(choice) {
    if (state.inFlight || state.confirmedPlayerReplies < 1 || state.timedOutZero || state.gameOver) {
      return;
    }

    clearChatError();
    stopTimer();
    state.inFlight = true;
    syncControls();

    try {
      const result = await callResult(state.sessionId, choice);
      state.inFlight = false;
      stopTimer();
      clearOtpTimer();
      syncControls();
      renderRevealScreen(result);
    } catch (err) {
      state.inFlight = false;
      syncControls();
      const isNonRetryable = err.status === 400 || err.status === 404 || err.status === 409;
      showChatError(
        err.message || "Could not submit your decision. Tap Retry.",
        isNonRetryable ? null : { type: "result", choice }
      );
    }
  }

  // =========================
  // Reveal & Scam X-ray
  // =========================
  function animateScore(targetScore) {
    if (state.scoreAnimFrame !== null) {
      cancelAnimationFrame(state.scoreAnimFrame);
      state.scoreAnimFrame = null;
    }
    if (prefersReducedMotion() || targetScore <= 0) {
      el.revealScore.textContent = String(targetScore);
      return;
    }
    const start = performance.now();
    function step(now) {
      const progress = Math.min(1, (now - start) / SCORE_ANIM_MS);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.revealScore.textContent = String(Math.round(eased * targetScore));
      if (progress < 1) {
        state.scoreAnimFrame = requestAnimationFrame(step);
      } else {
        el.revealScore.textContent = String(targetScore);
        state.scoreAnimFrame = null;
      }
    }
    el.revealScore.textContent = "0";
    state.scoreAnimFrame = requestAnimationFrame(step);
  }

  function clearXrayTimers() {
    state.xrayTimerIds.forEach((id) => clearTimeout(id));
    state.xrayTimerIds = [];
  }

  function renderXray(result) {
    clearXrayTimers();
    state.xrayDone = false;
    state.xrayRevealFn = null;
    el.xrayMessages.replaceChildren();
    el.xraySkipBtn.classList.remove("hidden");
    el.xraySkipBtn.disabled = false;

    const messages = Array.isArray(result.messages) && result.messages.length ? result.messages : state.messages;
    const tactics = Array.isArray(result.tactics) ? result.tactics : [];
    const turningPoint = result.turning_point || null;

    if (!result.is_scam) {
      // Genuine caller: show green label and `advice` text as explanation (do not invent reasons)
      el.genuineXrayBanner.classList.remove("hidden");
      el.genuineXrayAdvice.textContent = result.advice || "";
      el.xrayStatus.textContent = "Genuine caller verified";
      el.xraySkipBtn.classList.add("hidden");

      messages.forEach((msg) => {
        const card = document.createElement("div");
        card.className = "xray-item revealed genuine-lit";
        card.setAttribute("role", "listitem");

        const head = document.createElement("div");
        head.className = "xray-item-head";

        const roleSpan = document.createElement("span");
        roleSpan.className = "xray-role";
        roleSpan.textContent = msg.role === "player" ? state.name || "Player" : state.callerName || "Caller";

        const tags = document.createElement("div");
        tags.className = "xray-tags";
        if (msg.role === "caller") {
          const safeChip = document.createElement("span");
          safeChip.className = "genuine-chip";
          safeChip.textContent = "GENUINE CALLER";
          tags.appendChild(safeChip);
        }

        head.appendChild(roleSpan);
        head.appendChild(tags);

        const body = document.createElement("p");
        body.className = "xray-text";
        body.textContent = msg.text;

        card.appendChild(head);
        card.appendChild(body);
        el.xrayMessages.appendChild(card);
      });
      return;
    }

    // Scam X-ray
    el.genuineXrayBanner.classList.add("hidden");
    el.genuineXrayAdvice.textContent = "";

    const tacticsByIndex = new Map();
    tactics.forEach((t) => {
      if (typeof t.message_index === "number") {
        if (!tacticsByIndex.has(t.message_index)) {
          tacticsByIndex.set(t.message_index, []);
        }
        tacticsByIndex.get(t.message_index).push(t);
      }
    });

    const itemNodes = [];
    messages.forEach((msg, index) => {
      const card = document.createElement("div");
      card.className = "xray-item";
      card.setAttribute("role", "listitem");

      const head = document.createElement("div");
      head.className = "xray-item-head";

      const roleSpan = document.createElement("span");
      roleSpan.className = "xray-role";
      roleSpan.textContent =
        msg.role === "player"
          ? `${state.name || "Player"} • #${index + 1}`
          : `${state.callerName || "Caller"} • #${index + 1}`;

      const tags = document.createElement("div");
      tags.className = "xray-tags";

      head.appendChild(roleSpan);
      head.appendChild(tags);

      const body = document.createElement("p");
      body.className = "xray-text";
      body.textContent = msg.text;

      card.appendChild(head);
      card.appendChild(body);
      el.xrayMessages.appendChild(card);

      itemNodes.push({ card, tags, msg, index });
    });

    // Build ordered steps: reveal each message, lighting up tactics and turning point
    const highlightSteps = [];
    itemNodes.forEach(({ index }) => {
      const msgTactics = tacticsByIndex.get(index) || [];
      const isTurning = turningPoint && turningPoint.message_index === index;
      highlightSteps.push({ index, msgTactics, isTurning });
    });

    function applyStep(step) {
      const node = itemNodes[step.index];
      if (!node) return;
      node.card.classList.add("revealed");

      if (step.msgTactics.length > 0) {
        node.card.classList.add("tactic-lit");
        step.msgTactics.forEach((tactic) => {
          const chip = document.createElement("span");
          chip.className = "tactic-chip";
          chip.textContent = tactic.name;
          node.tags.appendChild(chip);

          if (tactic.quote) {
            const quote = document.createElement("div");
            quote.className = "xray-quote";
            quote.textContent = `"${tactic.quote}"`;
            node.card.appendChild(quote);
          }
        });
      }

      if (step.isTurning) {
        node.card.classList.add("turning-lit");
        const tpChip = document.createElement("span");
        tpChip.className = "turning-chip";
        tpChip.textContent = "TURNING POINT";
        node.tags.appendChild(tpChip);
      }
    }

    function completeAllSteps() {
      clearXrayTimers();
      if (state.xrayDone) return;
      state.xrayDone = true;
      itemNodes.forEach((n) => {
        n.card.replaceChildren();
        const head = document.createElement("div");
        head.className = "xray-item-head";
        const roleSpan = document.createElement("span");
        roleSpan.className = "xray-role";
        roleSpan.textContent =
          n.msg.role === "player"
            ? `${state.name || "Player"} • #${n.index + 1}`
            : `${state.callerName || "Caller"} • #${n.index + 1}`;
        const tags = document.createElement("div");
        tags.className = "xray-tags";
        head.appendChild(roleSpan);
        head.appendChild(tags);
        const body = document.createElement("p");
        body.className = "xray-text";
        body.textContent = n.msg.text;
        n.card.appendChild(head);
        n.card.appendChild(body);
        n.tags = tags;
        n.card.className = "xray-item";
      });
      highlightSteps.forEach(applyStep);
      el.xrayStatus.textContent = `${tactics.length} tactic${tactics.length === 1 ? "" : "s"} flagged`;
      el.xraySkipBtn.classList.add("hidden");
    }

    state.xrayRevealFn = completeAllSteps;

    if (prefersReducedMotion() || highlightSteps.length === 0) {
      completeAllSteps();
      return;
    }

    el.xrayStatus.textContent = "Replaying call tactics...";
    highlightSteps.forEach((step, idx) => {
      const delay = idx * XRAY_STEP_MS;
      const tid = setTimeout(() => {
        applyStep(step);
        if (step.msgTactics.length > 0) {
          el.xrayStatus.textContent = `Flagged: ${step.msgTactics.map((t) => t.name).join(", ")}`;
        } else if (step.isTurning) {
          el.xrayStatus.textContent = "Turning point detected!";
        }
        if (idx === highlightSteps.length - 1) {
          state.xrayDone = true;
          el.xrayStatus.textContent = `${tactics.length} tactic${tactics.length === 1 ? "" : "s"} flagged`;
          el.xraySkipBtn.classList.add("hidden");
        }
      }, delay);
      state.xrayTimerIds.push(tid);
    });
  }

  function renderRevealScreen(result) {
    showScreen("reveal");
    window.scrollTo({ top: 0, behavior: prefersReducedMotion() ? "auto" : "smooth" });

    const isScam = Boolean(result.is_scam);
    el.revealHero.classList.toggle("is-scam", isScam);
    el.revealHero.classList.toggle("is-genuine", !isScam);
    el.revealStamp.textContent = isScam ? "SCAM" : "GENUINE";

    el.verdictPill.className = `verdict-pill ${result.correct ? "right" : "wrong"}`;
    el.verdictPill.textContent = result.correct ? "CORRECT CALL" : "WRONG CALL";

    const chosenLabel = result.choice === "block" ? "BLOCK" : "TRUST";
    const truthLabel = isScam ? "a scammer" : "a genuine caller";
    el.verdictDetail.textContent = `You chose ${chosenLabel}. This caller was ${truthLabel}.`;

    if (result.shared_sensitive) {
      el.sensitiveWarning.classList.remove("hidden");
      el.sensitiveWarningText.textContent = result.correct
        ? "You made the right call in the end, but you had already shared sensitive details."
        : "You shared sensitive details during this call — never reveal OTPs, PINs, or bank info.";
    } else {
      el.sensitiveWarning.classList.add("hidden");
      el.sensitiveWarningText.textContent = "";
    }

    animateScore(typeof result.score === "number" ? result.score : 0);
    el.revealProof.textContent = result.asked_for_proof ? "Yes (+20)" : "No";

    renderXray(result);

    el.adviceText.textContent = result.advice || "";
    if (result.weak_tactic) {
      el.weakTacticRow.classList.remove("hidden");
      el.weakTacticValue.textContent = result.weak_tactic;
    } else {
      el.weakTacticRow.classList.add("hidden");
      el.weakTacticValue.textContent = "";
    }

    loadStats();
  }

  async function loadStats() {
    el.statsError.classList.add("hidden");
    el.statsRetryBtn.classList.add("hidden");
    el.statsBars.replaceChildren();

    try {
      const stats = await callStats();
      if (!Array.isArray(stats) || stats.length === 0) {
        const empty = document.createElement("p");
        empty.className = "empty-note";
        empty.textContent = "No tactic stats available yet.";
        el.statsBars.appendChild(empty);
        return;
      }

      const maxCount = Math.max(1, ...stats.map((s) => Number(s.count) || 0));
      stats.forEach((item) => {
        const count = Number(item.count) || 0;
        const pct = Math.round((count / maxCount) * 100);

        const row = document.createElement("div");
        row.className = "stat-bar-row";

        const meta = document.createElement("div");
        meta.className = "stat-bar-meta";

        const nameSpan = document.createElement("span");
        nameSpan.className = "stat-bar-name";
        nameSpan.textContent = item.tactic || "Unknown";

        const countSpan = document.createElement("span");
        countSpan.className = "stat-bar-count";
        countSpan.textContent = String(count);

        meta.appendChild(nameSpan);
        meta.appendChild(countSpan);

        const track = document.createElement("div");
        track.className = "stat-bar-track";

        const fill = document.createElement("div");
        fill.className = "stat-bar-fill";
        fill.style.width = `${pct}%`;

        track.appendChild(fill);
        row.appendChild(meta);
        row.appendChild(track);
        el.statsBars.appendChild(row);
      });
    } catch (err) {
      el.statsError.textContent = err.message || "Could not load stats.";
      el.statsError.classList.remove("hidden");
      el.statsRetryBtn.classList.remove("hidden");
    }
  }

  function returnToLobbyKeepingName() {
    stopTimer();
    clearOtpTimer();
    clearHomeBannerTimer();
    clearXrayTimers();
    clearChatError();
    clearStartError();
    el.timeoutOverlay.classList.add("hidden");
    el.playerName.value = state.name;
    showScreen("start");
    el.playerName.focus();
  }

  // =========================
  // Event Bindings
  // =========================
  el.langButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const lang = btn.dataset.lang;
      if (lang !== "en" && lang !== "hinglish") return;
      state.language = lang;
      el.langButtons.forEach((b) => {
        const active = b.dataset.lang === lang;
        b.classList.toggle("active", active);
        b.setAttribute("aria-checked", active ? "true" : "false");
      });
    });
  });

  el.startForm.addEventListener("submit", (e) => {
    e.preventDefault();
    startRound();
  });

  el.startRetryBtn.addEventListener("click", () => {
    startRound();
  });

  if (el.unlockPhoneBtn) {
    el.unlockPhoneBtn.addEventListener("click", unlockPhone);
  }
  if (el.homePushBanner) {
    el.homePushBanner.addEventListener("click", openMessagesThread);
  }
  if (el.openMessagesBtn) {
    el.openMessagesBtn.addEventListener("click", openMessagesInbox);
  }
  if (el.openThreadBtn) {
    el.openThreadBtn.addEventListener("click", openMessagesThread);
  }

  el.replyForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendPlayerReply(el.replyInput.value, false);
  });

  el.chatRetryBtn.addEventListener("click", () => {
    if (!state.pendingRetry) return;
    const retry = state.pendingRetry;
    if (retry.type === "reply") {
      sendPlayerReply(retry.text, true);
    } else if (retry.type === "result") {
      submitChoice(retry.choice);
    }
  });

  el.trustBtn.addEventListener("click", () => submitChoice("trust"));
  el.blockBtn.addEventListener("click", () => submitChoice("block"));

  el.xraySkipBtn.addEventListener("click", () => {
    if (typeof state.xrayRevealFn === "function") {
      state.xrayRevealFn();
    }
  });

  el.playAgainBtn.addEventListener("click", () => {
    el.playerName.value = state.name;
    startRound();
  });

  el.changePlayerBtn.addEventListener("click", returnToLobbyKeepingName);

  el.timeoutPlayAgainBtn.addEventListener("click", () => {
    el.playerName.value = state.name;
    startRound();
  });

  el.timeoutLobbyBtn.addEventListener("click", returnToLobbyKeepingName);

  el.statsRetryBtn.addEventListener("click", loadStats);

  // =========================
  // Initialization
  // =========================
  if (isMockMode) {
    el.mockBadge.classList.remove("hidden");
    el.mockScenarioPicker.classList.remove("hidden");
  }

  syncControls();
})();
