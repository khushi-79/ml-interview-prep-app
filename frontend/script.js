// =============================================================
// CoreCheck — Developer Interview Workspace
// Frontend Controller
// =============================================================

// Same-origin in production; keep local file:// usage compatible with the
// existing developer workflow where the frontend is opened directly.
const API_BASE = window.location.protocol === "file:" ? "http://localhost:5000" : "";

// ── MARKDOWN CONFIG ───────────────────────────────────────────
if (typeof marked !== "undefined") {
  marked.setOptions({ breaks: true, gfm: true });
}

// ── SESSION MANAGEMENT ───────────────────────────────────────
function getOrCreateSessionId() {
  let sessId = localStorage.getItem("corecheck_session_id")
            || localStorage.getItem("ml_prep_session_id"); // migrate old key
  if (!sessId) {
    sessId = typeof crypto !== "undefined" && crypto.randomUUID
      ? crypto.randomUUID()
      : "sess_" + Math.random().toString(36).substring(2, 10);
  }
  localStorage.setItem("corecheck_session_id", sessId);
  return sessId;
}

let currentSessionId = getOrCreateSessionId();

// ── TOAST NOTIFICATIONS ──────────────────────────────────────
function showToast(message, type = "info") {
  let toast = document.getElementById("corecheckToast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "corecheckToast";
    toast.className = "corecheck-toast";
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.className = `corecheck-toast ${type} show`;
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => {
    toast.classList.remove("show");
  }, 3500);
}

// ── DOM REFERENCES ───────────────────────────────────────────
const statusDot      = document.getElementById("statusDot");
const statusText     = document.getElementById("statusText");
const viewTitle      = document.getElementById("viewTitle");
const sessionDisplay = document.getElementById("sessionDisplay");
const clearBtn       = document.getElementById("clearBtn");

// Nav buttons
const modeHomeBtn     = document.getElementById("modeHomeBtn");
const modePracticeBtn = document.getElementById("modePracticeBtn");
const modeMockBtn     = document.getElementById("modeMockBtn");
const modeChatBtn     = document.getElementById("modeChatBtn");

// Views
const homeView     = document.getElementById("homeView");
const practiceView = document.getElementById("practiceView");
const mockView     = document.getElementById("mockView");
const chatView     = document.getElementById("chatView");

// Sidebar contextual sections
const practiceSidebarSection = document.getElementById("practiceSidebarSection");
const mockSidebarSection     = document.getElementById("mockSidebarSection");
const chatSidebarSection     = document.getElementById("chatSidebarSection");

// Home elements
const homeStatusPill  = document.getElementById("homeStatusPill");
const homeStatusDot   = document.getElementById("homeStatusDot");
const homeStatusLabel = document.getElementById("homeStatusLabel");
const offlineBanner   = document.getElementById("offlineBanner");
const homeGoPractice  = document.getElementById("homeGoPractice");
const homeGoMock      = document.getElementById("homeGoMock");
const homeGoChat      = document.getElementById("homeGoChat");
const boardGrid       = document.getElementById("boardGrid");
const readinessBadge  = document.getElementById("readinessBadge");
const recentScoresRow = document.getElementById("recentScoresRow");

// Practice elements
const formatSelect          = document.getElementById("formatSelect");
const topicSelect           = document.getElementById("topicSelect");
const difficultySelect      = document.getElementById("difficultySelect");
const randomQuestionBtn     = document.getElementById("randomQuestionBtn");
const pqTopic               = document.getElementById("pqTopic");
const pqSubtopic            = document.getElementById("pqSubtopic");
const pqDifficulty          = document.getElementById("pqDifficulty");
const pqText                = document.getElementById("pqText");
const pqTags                = document.getElementById("pqTags");
const pqMcqContainer        = document.getElementById("pqMcqContainer");
const pqRubricContent       = document.getElementById("pqRubricContent");
const pqAnswerLabel         = document.getElementById("pqAnswerLabel");
const practiceUserAnswer    = document.getElementById("practiceUserAnswer");
const pqPrevBtn             = document.getElementById("pqPrevBtn");
const pqNextBtn             = document.getElementById("pqNextBtn");
const pqToggleReferencesBtn = document.getElementById("pqToggleReferencesBtn");
const pqToggleAnswerBtn     = document.getElementById("pqToggleAnswerBtn");
const pqExplainSimplyBtn    = document.getElementById("pqExplainSimplyBtn");
const pqSkipReviewedBtn     = document.getElementById("pqSkipReviewedBtn");
const pqEvaluateBtn         = document.getElementById("pqEvaluateBtn");
const pqReferencesCard      = document.getElementById("pqReferencesCard");
const pqReferencesMethod    = document.getElementById("pqReferencesMethod");
const pqReferencesBody      = document.getElementById("pqReferencesBody");
const pqIdealAnswerCard     = document.getElementById("pqIdealAnswerCard");
const pqIdealAnswerBody     = document.getElementById("pqIdealAnswerBody");

// Scorecard
const pqScorecard            = document.getElementById("pqScorecard");
const scorecardVerdict       = document.getElementById("scorecardVerdict");
const scorecardOverallNum    = document.getElementById("scorecardOverallNum");
const bdTechAcc              = document.getElementById("bdTechAcc");
const bdKeyCov               = document.getElementById("bdKeyCov");
const bdTradeoffs            = document.getElementById("bdTradeoffs");
const bdClarity              = document.getElementById("bdClarity");
const meterTechAcc           = document.getElementById("meterTechAcc");
const meterKeyCov            = document.getElementById("meterKeyCov");
const meterTradeoffs         = document.getElementById("meterTradeoffs");
const meterClarity           = document.getElementById("meterClarity");
const scorecardStrengthsList = document.getElementById("scorecardStrengthsList");
const scorecardMissingList   = document.getElementById("scorecardMissingList");
const scorecardErrorsBlock   = document.getElementById("scorecardErrorsBlock");
const scorecardErrorsList    = document.getElementById("scorecardErrorsList");
const scorecardFollowupText  = document.getElementById("scorecardFollowupText");
const practiceFollowupBtn    = document.getElementById("practiceFollowupBtn");

// Mock Interview
const mockStartPanel      = document.getElementById("mockStartPanel");
const mockMainStartBtn    = document.getElementById("mockMainStartBtn");
const startMockBtn        = document.getElementById("startMockBtn");
const mockActivePanel     = document.getElementById("mockActivePanel");
const mockSummaryPanel    = document.getElementById("mockSummaryPanel");
const mockSummaryAvgScore = document.getElementById("mockSummaryAvgScore");
const mockSummaryVerdict  = document.getElementById("mockSummaryVerdict");
const mockProgressFill    = document.getElementById("mockProgressFill");
const mockStepIndicator   = document.getElementById("mockStepIndicator");
const mockTopicBadge      = document.getElementById("mockTopicBadge");
const mockDiffBadge       = document.getElementById("mockDiffBadge");
const mockQuestionText    = document.getElementById("mockQuestionText");
const mockQuestionTags    = document.getElementById("mockQuestionTags");
const mockAnswerInput     = document.getElementById("mockAnswerInput");
const mockSubmitAnswerBtn = document.getElementById("mockSubmitAnswerBtn");
const mockHintBtn         = document.getElementById("mockHintBtn");
const mockAttemptStatus   = document.getElementById("mockAttemptStatus");
const mockHintPanel       = document.getElementById("mockHintPanel");
const mockHintText        = document.getElementById("mockHintText");
const mockHintMeta        = document.getElementById("mockHintMeta");
let mockRenderedQuestionId = null;
const mockSubmissionsList = document.getElementById("mockSubmissionsList");
const mockRestartBtn      = document.getElementById("mockRestartBtn");
const pastMocksList       = document.getElementById("pastMocksList");
const mockReplayPanel     = document.getElementById("mockReplayPanel");
const mockReplayTitle     = document.getElementById("mockReplayTitle");
const mockReplayMeta      = document.getElementById("mockReplayMeta");
const mockReplayScoreRow  = document.getElementById("mockReplayScoreRow");
const mockReplaySubmissions = document.getElementById("mockReplaySubmissions");
const mockReplayBackBtn   = document.getElementById("mockReplayBackBtn");

// Report & Export Elements
const mockSummaryRankBadge = document.getElementById("mockSummaryRankBadge");
const reportEmailInput     = document.getElementById("reportEmailInput");
const reportSendEmailBtn   = document.getElementById("reportSendEmailBtn");
const reportCopyBtn        = document.getElementById("reportCopyBtn");
const reportDownloadBtn    = document.getElementById("reportDownloadBtn");
const reportStatusMsg      = document.getElementById("reportStatusMsg");

// Chat & Threads
const messagesDiv        = document.getElementById("messages");
const userInput          = document.getElementById("userInput");
const sendBtn            = document.getElementById("sendBtn");
const newChatBtn         = document.getElementById("newChatBtn");
const previousChatsList  = document.getElementById("previousChatsList");
const sidebarNewChatBtn  = document.getElementById("sidebarNewChatBtn");
const chatAttachBtn         = document.getElementById("chatAttachBtn");
const chatAttachmentInput   = document.getElementById("chatAttachmentInput");
const chatAttachmentPreview = document.getElementById("chatAttachmentPreview");
let pendingChatAttachments  = [];

// Voice & Speech Elements
const voiceToggleBtn    = document.getElementById("voiceToggleBtn");
const voiceToggleIcon   = document.getElementById("voiceToggleIcon");
const voiceToggleLabel  = document.getElementById("voiceToggleLabel");
const voiceRecordBtn    = document.getElementById("voiceRecordBtn");
const micIcon           = document.getElementById("micIcon");
const voiceStatusBar    = document.getElementById("voiceStatusBar");
const voiceStatusText   = document.getElementById("voiceStatusText");
const voiceCancelBtn    = document.getElementById("voiceCancelBtn");
const practiceMicBtn    = document.getElementById("practiceMicBtn");
const mockMicBtn        = document.getElementById("mockMicBtn");

// Theme & Mobile references
const themeToggleBtn       = document.getElementById("themeToggleBtn");
const themeIcon            = document.getElementById("themeIcon");
const themeLabel           = document.getElementById("themeLabel");
const mobileMenuBtn        = document.getElementById("mobileMenuBtn");
const sidebar              = document.getElementById("sidebar");
const sidebarBackdrop      = document.getElementById("sidebarBackdrop");
const mockDifficultySelect = document.getElementById("mockDifficultySelect");

// ── KATEX FORMULA RENDERING HELPER ────────────────────────────
function renderMath(element) {
  if (!element) return;
  if (typeof renderMathInElement === "function") {
    try {
      renderMathInElement(element, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "\\[", right: "\\]", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false }
        ],
        throwOnError: false
      });
    } catch (err) {
      console.warn("KaTeX render notice:", err);
    }
  }
}

function getDefaultThreadId(sessionId) {
  return "th_" + String(sessionId || "default").replace(/[^a-zA-Z0-9]/g, "").slice(0, 8) + "_main";
}

// ── APPLICATION STATE ─────────────────────────────────────────
let currentMode             = "home";
let practiceQuestions       = [];
let currentPracticeIndex    = 0;
let currentPracticeQuestion = null;
let activeMockState         = null;
let topicsData              = [];
const _storedThread         = localStorage.getItem("corecheck_active_thread");
let currentThreadId         = (_storedThread && _storedThread !== "main") ? _storedThread : getDefaultThreadId(currentSessionId);
let chatThreads             = [];
let voiceAutoPlay           = localStorage.getItem("corecheck_voice_reply") === "true";
let activeSpeechRecognition = null;
let isRecordingVoice        = false;
let mediaRecorder           = null;
let audioChunks             = [];
let currentUtterance        = null;
let currentAudioPlayer      = null;


// ── THEME MANAGEMENT ─────────────────────────────────────────
function initTheme() {
  const savedTheme = localStorage.getItem("corecheck_theme") || "dark";
  applyTheme(savedTheme);
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("corecheck_theme", theme);
  if (themeIcon) themeIcon.textContent = theme === "light" ? "🌙" : "☀️";
  if (themeLabel) themeLabel.textContent = theme === "light" ? "Dark" : "Light";
}

if (themeToggleBtn) {
  themeToggleBtn.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "dark";
    applyTheme(current === "light" ? "dark" : "light");
  });
}

// ── MOBILE DRAWER ────────────────────────────────────────────
function toggleMobileDrawer(open) {
  if (!sidebar) return;
  const shouldOpen = open !== undefined ? open : !sidebar.classList.contains("open");
  sidebar.classList.toggle("open", shouldOpen);
  if (sidebarBackdrop) sidebarBackdrop.classList.toggle("active", shouldOpen);
}

function closeMobileDrawer() {
  if (sidebar && sidebar.classList.contains("open")) {
    sidebar.classList.remove("open");
  }
  if (sidebarBackdrop && sidebarBackdrop.classList.contains("active")) {
    sidebarBackdrop.classList.remove("active");
  }
}

if (mobileMenuBtn) {
  mobileMenuBtn.addEventListener("click", () => toggleMobileDrawer());
}
if (sidebarBackdrop) {
  sidebarBackdrop.addEventListener("click", () => closeMobileDrawer());
}


// ── INITIALIZATION ────────────────────────────────────────────
async function initApp() {
  initTheme();
  if (sessionDisplay) {
    sessionDisplay.textContent = currentSessionId.slice(0, 8) + "…";
    sessionDisplay.title = currentSessionId;
  }

  try {
    const res = await fetch(`${API_BASE}/health`);
    if (res.ok) {
      // Top-bar status
      statusDot.className = "status-dot online";
      statusText.textContent = "Online";

      // Home pill
      if (homeStatusDot)   homeStatusDot.className = "status-dot-sm online";
      if (homeStatusLabel) homeStatusLabel.textContent = "Backend online";
      if (offlineBanner)   offlineBanner.classList.add("hidden");

      // Load data
      await loadTopics();
      await fetchPracticeQuestions();
      await loadChatThreads();
      await loadPastHistory(currentThreadId);
      await checkActiveMockSession();
      await loadMockHistory();
      renderBoard();
    } else {
      throw new Error("not ok");
    }
  } catch {
    statusDot.className = "status-dot offline";
    statusText.textContent = "Offline";

    if (homeStatusDot)   homeStatusDot.className = "status-dot-sm offline";
    if (homeStatusLabel) homeStatusLabel.textContent = "Backend offline";
    if (offlineBanner)   offlineBanner.classList.remove("hidden");

    renderBoard(); // still render with 0 data
  }
}

initApp();


// ── MODE SWITCHING ────────────────────────────────────────────
const ALL_BTNS  = [modeHomeBtn, modePracticeBtn, modeMockBtn, modeChatBtn].filter(Boolean);
const ALL_VIEWS = [homeView, practiceView, mockView, chatView].filter(Boolean);
const ALL_SECTS = [practiceSidebarSection, mockSidebarSection, chatSidebarSection].filter(Boolean);

function switchMode(mode) {
  closeMobileDrawer();
  currentMode = mode;

  ALL_BTNS.forEach(b  => b.classList.remove("active"));
  ALL_VIEWS.forEach(v => v.classList.add("hidden"));
  ALL_SECTS.forEach(s => s.classList.add("hidden"));

  const map = {
    home:     { btn: modeHomeBtn,     view: homeView,     sect: null,                   title: "Home" },
    practice: { btn: modePracticeBtn, view: practiceView, sect: practiceSidebarSection, title: "Practice" },
    mock:     { btn: modeMockBtn,     view: mockView,     sect: mockSidebarSection,     title: "Mock Interview" },
    chat:     { btn: modeChatBtn,     view: chatView,     sect: chatSidebarSection,     title: "AI Coach" },
  };

  const m = map[mode];
  if (!m) return;

  if (m.btn)  m.btn.classList.add("active");
  if (m.view) m.view.classList.remove("hidden");
  if (m.sect) m.sect.classList.remove("hidden");
  if (viewTitle) viewTitle.textContent = m.title;

  if (mode === "mock")  renderMockState();
  if (mode === "chat") {
    loadChatThreads();
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
  }
  if (mode === "home")  renderBoard();
}

modeHomeBtn     && modeHomeBtn.addEventListener("click",     () => switchMode("home"));
modePracticeBtn && modePracticeBtn.addEventListener("click", () => switchMode("practice"));
modeMockBtn     && modeMockBtn.addEventListener("click",     () => switchMode("mock"));
modeChatBtn     && modeChatBtn.addEventListener("click",     () => switchMode("chat"));

// Home entry card buttons
homeGoPractice && homeGoPractice.addEventListener("click", () => switchMode("practice"));
homeGoMock     && homeGoMock.addEventListener("click",     () => switchMode("mock"));
homeGoChat     && homeGoChat.addEventListener("click",     () => switchMode("chat"));


// ── BOARD / HOME ─────────────────────────────────────────────
function renderBoard() {
  if (!boardGrid) return;

  if (topicsData.length === 0) {
    // Show placeholder skeletons - already in HTML
    return;
  }

  boardGrid.innerHTML = "";
  topicsData.forEach(t => {
    const card = document.createElement("div");
    card.className = "board-topic-card";

    const pct = t.question_count > 0 ? Math.min(100, Math.round((t.question_count / 5) * 100)) : 0;

    card.innerHTML = `
      <div class="board-topic-name">${escapeHtml(t.topic)}</div>
      <div class="board-topic-count">${t.question_count} question${t.question_count !== 1 ? "s" : ""}</div>
      <div class="board-topic-bar-bg">
        <div class="board-topic-bar-fill" style="width:${pct}%"></div>
      </div>
    `;
    card.style.cursor = "pointer";
    card.addEventListener("click", () => {
      topicSelect.value = t.topic;
      fetchPracticeQuestions().then(() => switchMode("practice"));
    });
    boardGrid.appendChild(card);
  });

  // Readiness rank from recent mock scores
  updateReadinessRank();
}

function computeClientScoreRank(score) {
  if (score >= 9.0) return "Production-Ready (Staff Level)";
  if (score >= 7.5) return "Production-Ready (Senior Level)";
  if (score >= 6.0) return "Applied (Mid Level)";
  return "Foundation (Developing)";
}

function updateReadinessRank() {
  if (!readinessBadge) return;

  const scores = JSON.parse(localStorage.getItem("corecheck_scores") || "[]");
  if (scores.length === 0) {
    readinessBadge.textContent = "— Not started";
    if (recentScoresRow) recentScoresRow.innerHTML = "";
    return;
  }

  const avg = scores.slice(-5).reduce((s, x) => s + x, 0) / Math.min(scores.length, 5);
  let rank = "Foundation";
  if (avg >= 9.0) rank = "Production-Ready (Staff)";
  else if (avg >= 7.5) rank = "Production-Ready (Senior)";
  else if (avg >= 6.0) rank = "Applied (Mid)";
  else if (avg >= 5.0) rank = "Developing";

  readinessBadge.textContent = `${rank} · avg ${avg.toFixed(1)} / 10`;

  if (recentScoresRow) {
    recentScoresRow.innerHTML = "";
    scores.slice(-5).forEach((s, i) => {
      const chip = document.createElement("span");
      chip.className = "recent-score-chip";
      chip.textContent = `Mock ${scores.length - scores.slice(-5).length + i + 1}: ${s} / 10`;
      recentScoresRow.appendChild(chip);
    });
  }
}

function persistMockScore(score) {
  const scores = JSON.parse(localStorage.getItem("corecheck_scores") || "[]");
  scores.push(Number(score));
  localStorage.setItem("corecheck_scores", JSON.stringify(scores.slice(-20)));
}


// ── PRACTICE STATE PERSISTENCE ────────────────────────────────
function getPracticeCache(key) {
  try {
    const raw = localStorage.getItem(`corecheck_${key}_${currentSessionId}`);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

function setPracticeCache(key, data) {
  try {
    localStorage.setItem(`corecheck_${key}_${currentSessionId}`, JSON.stringify(data));
  } catch (err) {
    console.warn("Storage save failed", err);
  }
}

let practiceDraftsCache     = getPracticeCache("drafts");
let practiceEvalsCache      = getPracticeCache("evals");
let practiceRevealedCache   = getPracticeCache("revealed");
let practiceSelectedOptions = getPracticeCache("mcq_options");

function saveCurrentQuestionDraft() {
  if (currentPracticeQuestion && practiceUserAnswer) {
    practiceDraftsCache[currentPracticeQuestion.id] = practiceUserAnswer.value;
    setPracticeCache("drafts", practiceDraftsCache);
  }
}

if (practiceUserAnswer) {
  practiceUserAnswer.addEventListener("input", () => {
    if (currentPracticeQuestion) {
      practiceDraftsCache[currentPracticeQuestion.id] = practiceUserAnswer.value;
      setPracticeCache("drafts", practiceDraftsCache);
    }
  });
}

// ── PRACTICE DRILL ────────────────────────────────────────────
async function loadTopics() {
  try {
    const format_type = formatSelect ? formatSelect.value : "";
    const params = new URLSearchParams();
    if (format_type) params.append("format_type", format_type);

    const res = await fetch(`${API_BASE}/api/topics?${params}`);
    if (!res.ok) return;
    const data = await res.json();
    topicsData = data.topics || [];

    const total = topicsData.reduce((acc, t) => acc + t.question_count, 0);
    const prevTopic = topicSelect ? topicSelect.value : "";
    topicSelect.innerHTML = `<option value="">All Topics (${total})</option>`;
    let hasPrevTopic = false;
    topicsData.forEach(t => {
      const opt = document.createElement("option");
      opt.value = t.topic;
      opt.textContent = `${t.topic} (${t.question_count})`;
      if (t.topic === prevTopic) {
        opt.selected = true;
        hasPrevTopic = true;
      }
      topicSelect.appendChild(opt);
    });
    if (!hasPrevTopic && topicSelect) {
      topicSelect.value = "";
    }
  } catch (err) {
    console.warn("Could not load topics:", err);
  }
}

async function fetchPracticeQuestions() {
  saveCurrentQuestionDraft();
  const topic       = topicSelect ? topicSelect.value : "";
  const difficulty  = difficultySelect ? difficultySelect.value : "";
  const format_type = formatSelect ? formatSelect.value : "";
  const params = new URLSearchParams();
  if (topic)       params.append("topic", topic);
  if (difficulty)  params.append("difficulty", difficulty);
  if (format_type) params.append("format_type", format_type);
  params.append("include_answers", "true");

  try {
    const res = await fetch(`${API_BASE}/api/questions?${params}`);
    if (!res.ok) return;
    const data = await res.json();
    practiceQuestions    = data.questions || [];
    currentPracticeIndex = 0;
    renderPracticeQuestion();
  } catch (err) {
    console.warn("Could not fetch questions:", err);
  }
}

function renderPracticeQuestion() {
  if (practiceQuestions.length === 0) {
    pqText.textContent          = "No questions match the selected filters.";
    pqTopic.textContent         = "—";
    pqSubtopic.textContent      = "—";
    pqDifficulty.textContent    = "—";
    pqTags.innerHTML            = "";
    pqRubricContent.innerHTML   = "<p>Adjust the filters above to load questions.</p>";
    if (pqMcqContainer) pqMcqContainer.classList.add("hidden");
    pqIdealAnswerCard.classList.add("hidden");
    if (pqSkipReviewedBtn) pqSkipReviewedBtn.classList.add("hidden");
    if (pqScorecard) pqScorecard.classList.add("hidden");
    return;
  }

  currentPracticeQuestion = practiceQuestions[currentPracticeIndex];
  const qid = currentPracticeQuestion.id;

  pqTopic.textContent      = currentPracticeQuestion.topic      || "ML";
  pqSubtopic.textContent   = currentPracticeQuestion.subtopic   || "Core";
  pqDifficulty.textContent = currentPracticeQuestion.difficulty || "Mid";
  pqText.textContent       = currentPracticeQuestion.question;
  renderMath(pqText);

  pqTags.innerHTML = "";
  (currentPracticeQuestion.tags || []).forEach(t => {
    const span = document.createElement("span");
    span.className   = "tag-item";
    span.textContent = `#${t}`;
    pqTags.appendChild(span);
  });

  const rubric = currentPracticeQuestion.rubric || {};
  let rubricHtml = "<strong>Key Concepts:</strong><ul>";
  (rubric.key_concepts || []).forEach(kc => { rubricHtml += `<li>${escapeHtml(kc)}</li>`; });
  rubricHtml += "</ul>";
  if (rubric.trade_offs_and_edge_cases?.length) {
    rubricHtml += "<strong>Trade-offs:</strong><ul>";
    rubric.trade_offs_and_edge_cases.forEach(to => { rubricHtml += `<li>${escapeHtml(to)}</li>`; });
    rubricHtml += "</ul>";
  }
  pqRubricContent.innerHTML = rubricHtml;
  renderMath(pqRubricContent);

  // Restore user draft
  practiceUserAnswer.value = practiceDraftsCache[qid] || "";

  // Handle MCQ vs Written question UI
  const isMcq = currentPracticeQuestion.type === "mcq";
  const answerBox = practiceUserAnswer ? practiceUserAnswer.closest(".practice-answer-box") : null;
  const answerBoxHeader = practiceUserAnswer ? practiceUserAnswer.previousElementSibling : null;
  if (isMcq) {
    if (answerBox) answerBox.classList.add("mcq-actions-only");
    if (answerBoxHeader) answerBoxHeader.classList.add("hidden");
    if (practiceUserAnswer) practiceUserAnswer.classList.add("hidden");
    renderMcqOptions();
  } else {
    if (answerBox) answerBox.classList.remove("mcq-actions-only");
    if (pqMcqContainer) pqMcqContainer.classList.add("hidden");
    if (answerBoxHeader) answerBoxHeader.classList.remove("hidden");
    if (practiceUserAnswer) practiceUserAnswer.classList.remove("hidden");
    if (pqAnswerLabel) pqAnswerLabel.textContent = "Your Answer";
    if (practiceUserAnswer) {
      practiceUserAnswer.placeholder = "Write or speak your answer here — cover the core concept, trade-offs, and when you'd use it in production…";
    }
  }
  updatePracticeActionStates();

  // Restore Ideal Answer state
  const isRevealed = Boolean(practiceRevealedCache[qid]);
  if (isRevealed) {
    pqIdealAnswerBody.innerHTML = marked.parse(currentPracticeQuestion.ideal_answer || "No model answer provided.");
    renderMath(pqIdealAnswerBody);
    pqIdealAnswerCard.classList.remove("hidden");
    pqToggleAnswerBtn.textContent = "Hide Answer";
    if (pqSkipReviewedBtn) pqSkipReviewedBtn.classList.remove("hidden");
  } else {
    pqIdealAnswerCard.classList.add("hidden");
    pqToggleAnswerBtn.textContent = "Ideal Answer";
    if (pqSkipReviewedBtn) pqSkipReviewedBtn.classList.add("hidden");
  }

  // Reset references card
  if (pqReferencesCard) pqReferencesCard.classList.add("hidden");
  if (pqToggleReferencesBtn) pqToggleReferencesBtn.textContent = "References";

  // Restore scorecard
  const cachedEval = practiceEvalsCache[qid];
  if (cachedEval) {
    renderEvaluationScorecard(cachedEval, false);
  } else {
    if (pqScorecard) pqScorecard.classList.add("hidden");
  }
}

function renderMcqOptions() {
  if (!pqMcqContainer || !currentPracticeQuestion || currentPracticeQuestion.type !== "mcq") {
    if (pqMcqContainer) pqMcqContainer.classList.add("hidden");
    return;
  }

  const qid = currentPracticeQuestion.id;
  const rawOpts = currentPracticeQuestion.options || [];
  const chosenOpt = (practiceSelectedOptions[qid] || "").trim().toUpperCase();
  const evalResult = practiceEvalsCache[qid];
  const isRevealed = Boolean(practiceRevealedCache[qid]);
  const correctRaw = currentPracticeQuestion.correct_answer || currentPracticeQuestion.correct_option || "";
  const correctKey = correctRaw.trim().toUpperCase().charAt(0);

  pqMcqContainer.innerHTML = "";
  pqMcqContainer.classList.remove("hidden");

  rawOpts.forEach((opt, idx) => {
    let key = "";
    let text = "";
    if (typeof opt === "string") {
      const match = opt.match(/^([A-Da-d])[\)\.]\s*(.*)$/);
      if (match) {
        key = match[1].toUpperCase();
        text = match[2];
      } else {
        const fallbackLetters = ["A", "B", "C", "D"];
        key = fallbackLetters[idx] || "A";
        text = opt;
      }
    } else if (opt && typeof opt === "object") {
      key = (opt.key || "").toUpperCase();
      text = opt.text || "";
    }

    const optCard = document.createElement("div");
    optCard.className = "mcq-option-card";
    optCard.dataset.key = key;

    if (chosenOpt === key) {
      optCard.classList.add("selected");
    }

    if (evalResult || isRevealed) {
      if (key === correctKey) {
        optCard.classList.add("correct");
      } else if (chosenOpt === key && key !== correctKey) {
        optCard.classList.add("incorrect");
      }
    }

    let badgeHtml = "";
    if (evalResult || isRevealed) {
      if (key === correctKey) {
        badgeHtml = `<span class="mcq-badge-indicator correct-label">✓ Correct</span>`;
      } else if (chosenOpt === key) {
        badgeHtml = `<span class="mcq-badge-indicator incorrect-label">✗ Your Choice</span>`;
      }
    }

    optCard.innerHTML = `
      <span class="mcq-option-key">${key}</span>
      <span class="mcq-option-text">${escapeHtml(text)}</span>
      ${badgeHtml}
    `;

    optCard.addEventListener("click", () => {
      if (practiceEvalsCache[qid]) return; // lock once checked
      practiceSelectedOptions[qid] = key;
      renderMcqOptions();
      updatePracticeActionStates();
    });

    pqMcqContainer.appendChild(optCard);
  });

  renderMath(pqMcqContainer);
}

formatSelect     && formatSelect.addEventListener("change", async () => {
  await loadTopics();
  await fetchPracticeQuestions();
});
topicSelect      && topicSelect.addEventListener("change",      fetchPracticeQuestions);
difficultySelect && difficultySelect.addEventListener("change", fetchPracticeQuestions);

randomQuestionBtn && randomQuestionBtn.addEventListener("click", () => {
  if (practiceQuestions.length > 1) {
    saveCurrentQuestionDraft();
    let idx = Math.floor(Math.random() * practiceQuestions.length);
    if (idx === currentPracticeIndex) idx = (idx + 1) % practiceQuestions.length;
    currentPracticeIndex = idx;
    renderPracticeQuestion();
  }
});

function updatePracticeActionStates() {
  if (!currentPracticeQuestion) return;
  const qid = currentPracticeQuestion.id;
  const isMcq = currentPracticeQuestion.type === "mcq";
  const hasMultiple = practiceQuestions.length > 1;
  if (pqPrevBtn) pqPrevBtn.disabled = !hasMultiple;
  if (pqNextBtn) pqNextBtn.disabled = !hasMultiple;

  if (isMcq && pqEvaluateBtn) {
    const isEvaluated = Boolean(practiceEvalsCache[qid]);
    const hasSelection = Boolean(practiceSelectedOptions[qid]);
    pqEvaluateBtn.textContent = isEvaluated ? "Checked ✓" : "Check Answer";
    pqEvaluateBtn.disabled = !hasSelection || isEvaluated;
  } else if (pqEvaluateBtn) {
    pqEvaluateBtn.textContent = "Evaluate";
    pqEvaluateBtn.disabled = false;
  }
}

pqPrevBtn && pqPrevBtn.addEventListener("click", () => {
  if (practiceQuestions.length > 0) {
    const hadDraft = currentPracticeQuestion && currentPracticeQuestion.type !== "mcq" && practiceUserAnswer && practiceUserAnswer.value.trim().length > 0;
    saveCurrentQuestionDraft();
    if (hadDraft) showToast("Draft saved", "info");
    currentPracticeIndex = (currentPracticeIndex - 1 + practiceQuestions.length) % practiceQuestions.length;
    renderPracticeQuestion();
  }
});

pqNextBtn && pqNextBtn.addEventListener("click", async () => {
  if (practiceQuestions.length > 0) {
    const qid = currentPracticeQuestion ? currentPracticeQuestion.id : null;
    const isMcq = currentPracticeQuestion && currentPracticeQuestion.type === "mcq";
    if (isMcq && qid && practiceSelectedOptions[qid] && !practiceEvalsCache[qid]) {
      setPracticeCache("mcq_options", practiceSelectedOptions);
      await evaluatePracticeAnswer({
        user_answer: "",
        revealed_answer: Boolean(practiceRevealedCache[qid]),
        selected_option: practiceSelectedOptions[qid],
      });
    } else {
      const hadDraft = currentPracticeQuestion && !isMcq && practiceUserAnswer && practiceUserAnswer.value.trim().length > 0;
      saveCurrentQuestionDraft();
      if (hadDraft) showToast("Draft saved", "info");
    }
    currentPracticeIndex = (currentPracticeIndex + 1) % practiceQuestions.length;
    renderPracticeQuestion();
  }
});

// References toggle
async function loadGroundedReferences() {
  if (!currentPracticeQuestion) return;
  const isHidden = pqReferencesCard.classList.contains("hidden");

  if (!isHidden) {
    pqReferencesCard.classList.add("hidden");
    pqToggleReferencesBtn.textContent = "References";
    return;
  }

  pqReferencesBody.innerHTML = `<p style="color:#93c5fd">Fetching references…</p>`;
  pqReferencesCard.classList.remove("hidden");
  pqToggleReferencesBtn.textContent = "Hide References";

  try {
    const query = `${currentPracticeQuestion.question} ${(currentPracticeQuestion.tags || []).join(" ")}`;
    const res   = await fetch(`${API_BASE}/api/explain`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ query, top_k: 3 }),
    });

    if (res.ok) {
      const data = await res.json();
      if (pqReferencesMethod) pqReferencesMethod.textContent = "Study Notes";

      if (data.citations && data.citations.length > 0) {
        pqReferencesBody.innerHTML = "";
        data.citations.forEach(c => {
          const item = document.createElement("div");
          item.className  = "reference-snippet-item";
          const formattedSnippet = typeof marked !== "undefined"
            ? marked.parse(c.snippet || "")
            : escapeHtml(c.snippet || "");
          item.innerHTML  = `
            <div class="reference-snippet-header">
              <strong class="ref-section-title">${escapeHtml(c.section || "Reference Note")}</strong>
            </div>
            <div class="reference-snippet-text">${formattedSnippet}</div>
          `;
          pqReferencesBody.appendChild(item);
        });
        renderMath(pqReferencesBody);
      } else {
        pqReferencesBody.innerHTML = `<p style="color:#71717a">No matching references found for this question.</p>`;
      }
    }
  } catch {
    pqReferencesBody.innerHTML = `<p style="color:#ef4444">Could not fetch references. Is the backend running?</p>`;
  }
}

pqToggleReferencesBtn && pqToggleReferencesBtn.addEventListener("click", loadGroundedReferences);

pqExplainSimplyBtn && pqExplainSimplyBtn.addEventListener("click", () => {
  if (!currentPracticeQuestion) return;
  const qText = currentPracticeQuestion.question || "";
  switchMode("chat");
  sendMessage(`Explain this question and its core concept in simple, beginner-friendly words:\n\n"${qText}"`);
});

// Ideal answer toggle
pqToggleAnswerBtn && pqToggleAnswerBtn.addEventListener("click", () => {
  if (!currentPracticeQuestion) return;
  const qid = currentPracticeQuestion.id;
  const hidden = pqIdealAnswerCard.classList.contains("hidden");
  if (hidden) {
    pqIdealAnswerBody.innerHTML  = marked.parse(currentPracticeQuestion.ideal_answer || "No model answer provided.");
    renderMath(pqIdealAnswerBody);
    pqIdealAnswerCard.classList.remove("hidden");
    pqToggleAnswerBtn.textContent = "Hide Answer";
    if (pqSkipReviewedBtn) pqSkipReviewedBtn.classList.remove("hidden");
    practiceRevealedCache[qid] = true;
    setPracticeCache("revealed", practiceRevealedCache);
    if (currentPracticeQuestion.type === "mcq") renderMcqOptions();
  } else {
    pqIdealAnswerCard.classList.add("hidden");
    pqToggleAnswerBtn.textContent = "Ideal Answer";
    if (pqSkipReviewedBtn) pqSkipReviewedBtn.classList.add("hidden");
    practiceRevealedCache[qid] = false;
    setPracticeCache("revealed", practiceRevealedCache);
  }
});

// Evaluate answer
async function evaluatePracticeAnswer(opts = {}) {
  if (!currentPracticeQuestion) return;
  const qid = currentPracticeQuestion.id;

  pqEvaluateBtn.disabled    = true;
  pqEvaluateBtn.textContent = "Evaluating…";

  try {
    const payload = {
      question_id:     qid,
      user_answer:     opts.user_answer !== undefined ? opts.user_answer : (practiceUserAnswer.value.trim()),
      session_id:      currentSessionId,
      revealed_answer: Boolean(opts.revealed_answer),
      selected_option: opts.selected_option || practiceSelectedOptions[qid] || null,
    };

    const res = await fetch(`${API_BASE}/api/evaluate`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.error || `Server ${res.status}`);
    }

    const data = await res.json();
    if (currentPracticeQuestion.type === "mcq" && payload.selected_option) {
      practiceSelectedOptions[qid] = payload.selected_option;
      setPracticeCache("mcq_options", practiceSelectedOptions);
    }
    practiceEvalsCache[qid] = data.evaluation;
    setPracticeCache("evals", practiceEvalsCache);

    renderEvaluationScorecard(data.evaluation, true);
    if (currentPracticeQuestion.type === "mcq") {
      renderMcqOptions();
    }
    updatePracticeActionStates();
  } catch (err) {
    showToast(`Evaluation failed: ${err.message}`, "error");
  } finally {
    if (pqEvaluateBtn) {
      updatePracticeActionStates();
    }
  }
}

pqEvaluateBtn && pqEvaluateBtn.addEventListener("click", async () => {
  if (!currentPracticeQuestion) return;
  const qid = currentPracticeQuestion.id;
  const ans = practiceUserAnswer ? practiceUserAnswer.value.trim() : "";
  const isAnswerRevealed = Boolean(practiceRevealedCache[qid] || !pqIdealAnswerCard.classList.contains("hidden"));
  const isMcq = currentPracticeQuestion.type === "mcq";
  const selectedOpt = practiceSelectedOptions[qid] || null;

  // 1. If user revealed answer and didn't write anything: mark 0/10 study mode without error
  if (!ans && isAnswerRevealed) {
    await evaluatePracticeAnswer({
      user_answer: "(Model answer revealed before answering - Study Mode)",
      revealed_answer: true,
      selected_option: selectedOpt
    });
    return;
  }

  // 2. If MCQ with option selected: evaluate
  if (isMcq) {
    if (!selectedOpt) {
      showToast("Please choose an option (A, B, C, or D) before evaluating.", "warning");
      return;
    }
    await evaluatePracticeAnswer({
      user_answer: ans,
      revealed_answer: isAnswerRevealed,
      selected_option: selectedOpt
    });
    return;
  }

  // 3. Written drill with no answer:
  if (!ans) {
    showToast("Write your answer first, or click 'Ideal Answer' to study the model answer.", "warning");
    return;
  }

  await evaluatePracticeAnswer({
    user_answer: ans,
    revealed_answer: isAnswerRevealed,
    selected_option: null
  });
});

pqSkipReviewedBtn && pqSkipReviewedBtn.addEventListener("click", async () => {
  if (!currentPracticeQuestion) return;
  const qid = currentPracticeQuestion.id;
  await evaluatePracticeAnswer({
    user_answer: practiceUserAnswer.value.trim() || "(Model answer reviewed in Study Mode)",
    revealed_answer: true,
    selected_option: practiceSelectedOptions[qid] || null
  });
});

function renderEvaluationScorecard(ev, shouldScroll = true) {
  if (!ev || !pqScorecard) return;

  const isMcq = currentPracticeQuestion && currentPracticeQuestion.type === "mcq";
  const overallDen = document.querySelector("#pqScorecard .overall-den");
  const breakdownGrid = document.querySelector("#pqScorecard .scorecard-breakdown-grid");
  const strengthsBlock = document.querySelector("#pqScorecard .strengths-block");
  const missingBlock = document.querySelector("#pqScorecard .missing-block");

  if (isMcq) {
    const isCorrect = Number(ev.overall_score) >= 7;
    const mcqIds = practiceQuestions.filter(q => q.type === "mcq").map(q => q.id);
    const answeredMcqs = mcqIds.filter(id => practiceEvalsCache[id]);
    const correctMcqs = answeredMcqs.filter(id => Number(practiceEvalsCache[id].overall_score) >= 7);
    scorecardVerdict.textContent = `${isCorrect ? "Correct" : "Incorrect"} · Quiz ${correctMcqs.length}/${answeredMcqs.length || 1}`;
    scorecardVerdict.classList.toggle("verdict-incorrect", !isCorrect);
    scorecardOverallNum.textContent = isCorrect ? "✓" : "✗";
    if (overallDen) overallDen.classList.add("hidden");
    if (breakdownGrid) breakdownGrid.classList.add("hidden");
  } else {
    scorecardVerdict.textContent    = ev.verdict || "Evaluated";
    scorecardVerdict.classList.remove("verdict-incorrect");
    scorecardOverallNum.textContent = Number(ev.overall_score).toFixed(1);
    if (overallDen) overallDen.classList.remove("hidden");
    if (breakdownGrid) breakdownGrid.classList.remove("hidden");
  }

  const bd       = ev.breakdown || {};
  const techAcc  = bd.technical_accuracy       ?? 7;
  const keyCov   = bd.key_concepts_coverage    ?? 7;
  const tradeoffs = bd.tradeoffs_and_edge_cases ?? 6;
  const clarity  = bd.communication_clarity    ?? 8;

  bdTechAcc.textContent        = `${techAcc} / 10`;
  meterTechAcc.style.width     = `${techAcc * 10}%`;
  bdKeyCov.textContent         = `${keyCov} / 10`;
  meterKeyCov.style.width      = `${keyCov * 10}%`;
  bdTradeoffs.textContent      = `${tradeoffs} / 10`;
  meterTradeoffs.style.width   = `${tradeoffs * 10}%`;
  bdClarity.textContent        = `${clarity} / 10`;
  meterClarity.style.width     = `${clarity * 10}%`;

  scorecardStrengthsList.innerHTML = "";
  (ev.strengths || []).forEach(s => {
    const li = document.createElement("li"); li.textContent = s;
    scorecardStrengthsList.appendChild(li);
  });
  if (strengthsBlock) strengthsBlock.classList.toggle("hidden", !(ev.strengths && ev.strengths.length));

  scorecardMissingList.innerHTML = "";
  (ev.missing_concepts || []).forEach(m => {
    const li = document.createElement("li"); li.textContent = m;
    scorecardMissingList.appendChild(li);
  });
  if (missingBlock) missingBlock.classList.toggle("hidden", !(ev.missing_concepts && ev.missing_concepts.length));

  if (ev.misconceptions_or_errors?.length) {
    scorecardErrorsList.innerHTML = "";
    ev.misconceptions_or_errors.forEach(e => {
      const li = document.createElement("li"); li.textContent = e;
      scorecardErrorsList.appendChild(li);
    });
    scorecardErrorsBlock.classList.remove("hidden");
  } else {
    scorecardErrorsBlock.classList.add("hidden");
  }

  scorecardFollowupText.textContent = ev.follow_up_question || "";

  pqScorecard.classList.remove("hidden");
  renderMath(pqScorecard);
  if (shouldScroll) {
    pqScorecard.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

practiceFollowupBtn && practiceFollowupBtn.addEventListener("click", () => {
  const followUp = scorecardFollowupText.textContent;
  if (!followUp) return;
  switchMode("chat");
  sendMessage(`Let's explore this follow-up: "${followUp}" — how should I approach it in an interview?`);
});


// ── MOCK INTERVIEW ────────────────────────────────────────────
async function checkActiveMockSession() {
  try {
    const res = await fetch(`${API_BASE}/api/mock/${currentSessionId}`);
    if (res.ok) {
      const data  = await res.json();
      activeMockState = data.mock_interview || null;
      renderMockState();
    }
  } catch {
    activeMockState = null;
  }
}

async function startNewMock() {
  const btns = [startMockBtn, mockMainStartBtn, mockRestartBtn].filter(Boolean);
  btns.forEach(b => { b.disabled = true; b.dataset.origText = b.textContent; b.textContent = "Starting…"; });

  const chosenDiff = mockDifficultySelect ? mockDifficultySelect.value : "";

  try {
    const res = await fetch(`${API_BASE}/api/mock/start`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({
        session_id:    currentSessionId,
        role_target:   "Senior ML / Backend Engineer",
        num_questions: 3,
        difficulty:    chosenDiff,
      }),
    });

    if (res.ok) {
      const data  = await res.json();
      activeMockState = data.mock_interview;
      switchMode("mock");
      renderMockState();
      loadMockHistory();
    } else {
      const err = await res.json().catch(() => ({}));
      showToast(`Could not start mock: ${err.error || res.statusText}`, "error");
    }
  } catch (err) {
    showToast("Could not reach backend. Is python app.py running?", "error");
  } finally {
    btns.forEach(b => { b.disabled = false; if (b.dataset.origText) b.textContent = b.dataset.origText; });
  }
}

startMockBtn     && startMockBtn.addEventListener("click",     startNewMock);
mockMainStartBtn && mockMainStartBtn.addEventListener("click", startNewMock);
mockRestartBtn   && mockRestartBtn.addEventListener("click",   startNewMock);

function renderMockState() {
  if (!activeMockState) {
    mockStartPanel  && mockStartPanel.classList.remove("hidden");
    mockActivePanel && mockActivePanel.classList.add("hidden");
    mockSummaryPanel && mockSummaryPanel.classList.add("hidden");
    return;
  }

  mockStartPanel && mockStartPanel.classList.add("hidden");

  if (activeMockState.status === "completed") {
    mockActivePanel  && mockActivePanel.classList.add("hidden");
    mockSummaryPanel && mockSummaryPanel.classList.remove("hidden");
    renderMockSummary();
    loadMockHistory();
    return;
  }

  mockActivePanel  && mockActivePanel.classList.remove("hidden");
  mockSummaryPanel && mockSummaryPanel.classList.add("hidden");

  const currIdx = activeMockState.current_index || 0;
  const total   = activeMockState.total_questions || 3;
  const currQ   = activeMockState.questions ? activeMockState.questions[currIdx] : null;
  if (!currQ) return;
  const questionChanged = mockRenderedQuestionId !== currQ.id;
  mockRenderedQuestionId = currQ.id;

  mockStepIndicator.textContent = `Question ${currIdx + 1} of ${total}`;
  mockProgressFill.style.width  = `${Math.max(5, Math.round((currIdx / total) * 100))}%`;
  mockTopicBadge.textContent    = currQ.topic      || "ML";
  mockDiffBadge.textContent     = currQ.difficulty || "Senior";
  mockQuestionText.textContent  = currQ.question;
  renderMath(mockQuestionText);

  mockQuestionTags.innerHTML = "";
  (currQ.tags || []).forEach(t => {
    const span = document.createElement("span");
    span.className = "tag-item"; span.textContent = `#${t}`;
    mockQuestionTags.appendChild(span);
  });

  mockAnswerInput.value = "";
  const hints = activeMockState.hint_counts || {};
  if (mockAttemptStatus) {
    mockAttemptStatus.textContent = `Stage ${currIdx + 1} of ${total} · ${hints[currQ.id] || 0} hints used`;
  }
  if (mockHintBtn) {
    mockHintBtn.disabled = (hints[currQ.id] || 0) >= 3;
    mockHintBtn.textContent = mockHintBtn.disabled ? "Hints Used" : "💡 Get Hint";
  }
  if (questionChanged && mockHintPanel) {
    mockHintPanel.classList.add("hidden");
    if (mockHintText) mockHintText.textContent = "";
  }
  mockAnswerInput.focus();
}

function renderMockSummary() {
  mockSubmissionsList.innerHTML = "";

  const summary = activeMockState.summary || {};
  const avgScore = summary.average_score !== undefined ? summary.average_score : 0;
  if (mockSummaryAvgScore) {
    mockSummaryAvgScore.textContent = `${avgScore} / 10`;
    persistMockScore(avgScore);
    updateReadinessRank();
  }

  const scoreRank = summary.score_rank || computeClientScoreRank(avgScore);
  if (mockSummaryVerdict) mockSummaryVerdict.textContent = summary.verdict || scoreRank;
  if (mockSummaryRankBadge) mockSummaryRankBadge.textContent = `Readiness Rank: ${scoreRank}`;

  // Reset report box messages
  if (reportStatusMsg) {
    reportStatusMsg.classList.add("hidden");
    reportStatusMsg.textContent = "";
  }

  (activeMockState.submissions || []).forEach((sub, i) => {
    const qObj = activeMockState.questions[i];
    const ev   = sub.evaluation;
    const item = document.createElement("div");
    item.className = "submission-item";

    let scoreBadge = "";
    let details    = "";

    if (ev) {
      scoreBadge = `<span class="submission-score-pill">${ev.overall_score} / 10 · ${escapeHtml(ev.verdict || "")}</span>`;
      if (ev.strengths?.length)        details += `<div class="sub-strengths"><strong>Strengths:</strong> ${escapeHtml(ev.strengths.slice(0, 2).join("; "))}</div>`;
      if (ev.missing_concepts?.length) details += `<div class="sub-gaps"><strong>Gaps:</strong> ${escapeHtml(ev.missing_concepts.slice(0, 2).join("; "))}</div>`;
    }

    item.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px; flex-wrap:wrap;">
        <strong class="sub-question-title">Q${i + 1}: ${escapeHtml(qObj ? qObj.question : "Question")}</strong>
        ${scoreBadge}
      </div>
      <p class="sub-user-answer"><em>Your answer:</em> ${escapeHtml(sub.user_answer)}</p>
      ${details}
    `;
    mockSubmissionsList.appendChild(item);
  });
}

// ── MOCK HISTORY ──────────────────────────────────────────────
async function loadMockHistory() {
  if (!pastMocksList) return;
  try {
    const res = await fetch(`${API_BASE}/api/mock/history/${currentSessionId}`);
    if (!res.ok) return;
    const data = await res.json();
    renderMockHistoryList(data.history || []);
  } catch (err) {
    console.warn("Could not load mock history:", err);
  }
}

function renderMockHistoryList(records) {
  if (!pastMocksList) return;
  if (!records.length) {
    pastMocksList.innerHTML = `<div class="empty-threads-note">No past mocks yet.</div>`;
    return;
  }
  pastMocksList.innerHTML = "";
  records.forEach(r => {
    const avg   = r.score !== undefined && r.score !== null ? `${r.score} / 10` : "—";
    const diff  = r.difficulty || "Mixed";
    const date  = r.created_at ? new Date(r.created_at).toLocaleDateString() : "";
    const nQ    = r.num_answered !== undefined ? `${r.num_answered} Qs` : "";
    const card  = document.createElement("div");
    card.className = "past-mock-item";
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
        <span class="past-mock-diff-badge">${escapeHtml(diff)}</span>
        <button class="past-mock-delete" data-id="${escapeHtml(r.interview_id)}" title="Delete">✕</button>
      </div>
      <span class="past-mock-score">${avg}</span>
      ${r.verdict ? `<span class="past-mock-verdict">${escapeHtml(r.verdict)}</span>` : ""}
      <span class="past-mock-date">${date}${nQ ? " · " + nQ : ""}</span>
    `;
    card.addEventListener("click", (e) => {
      if (e.target.closest(".past-mock-delete")) return;
      switchMode("mock");
      loadPastMockById(r.interview_id);
    });
    card.querySelector(".past-mock-delete").addEventListener("click", async (e) => {
      e.stopPropagation();
      await fetch(`${API_BASE}/api/mock/${currentSessionId}/${r.interview_id}`, { method: "DELETE" });
      loadMockHistory();
    });
    pastMocksList.appendChild(card);
  });
}

async function loadPastMockById(interview_id) {
  try {
    const res = await fetch(`${API_BASE}/api/mock/${currentSessionId}/${interview_id}`);
    if (!res.ok) { showToast("Could not load past interview.", "error"); return; }
    const data = await res.json();
    renderMockReplay(data.mock_interview);
  } catch (err) {
    showToast("Could not load past interview.", "error");
  }
}

function renderMockReplay(state) {
  if (!mockReplayPanel) return;
  // hide other panels
  mockStartPanel   && mockStartPanel.classList.add("hidden");
  mockActivePanel  && mockActivePanel.classList.add("hidden");
  mockSummaryPanel && mockSummaryPanel.classList.add("hidden");
  mockReplayPanel.classList.remove("hidden");

  const diff    = state.difficulty || "Mixed";
  const summary = state.summary || {};
  const avg     = summary.average_score !== undefined ? `${summary.average_score} / 10` : "— / 10";
  const verdict = summary.verdict || summary.score_rank || "";
  const date    = state.created_at ? new Date(state.created_at).toLocaleDateString() : "";

  if (mockReplayTitle) mockReplayTitle.textContent = `Interview — ${diff} Level`;
  if (mockReplayMeta)  mockReplayMeta.textContent  = date;

  if (mockReplayScoreRow) {
    mockReplayScoreRow.innerHTML = `
      <span class="replay-score-num">${avg}</span>
      ${verdict ? `<span class="replay-verdict">${escapeHtml(verdict)}</span>` : ""}
    `;
  }

  if (mockReplaySubmissions) {
    mockReplaySubmissions.innerHTML = "";
    (state.submissions || []).forEach((sub, i) => {
      const qObj = state.questions ? state.questions[i] : null;
      const ev   = sub.evaluation;
      const item = document.createElement("div");
      item.className = "replay-submission";

      let evalHtml = "";
      if (ev) {
        evalHtml = `
          <div class="replay-eval-row">
            <span class="replay-eval-score">${ev.overall_score} / 10</span>
            ${ev.verdict ? `<span class="replay-eval-verdict">${escapeHtml(ev.verdict)}</span>` : ""}
          </div>
          ${ev.strengths?.length ? `<div style="font-size:0.78rem;color:var(--text-secondary);"><strong>Strengths:</strong> ${escapeHtml(ev.strengths.slice(0,2).join("; "))}</div>` : ""}
          ${ev.missing_concepts?.length ? `<div style="font-size:0.78rem;color:var(--text-secondary);"><strong>Gaps:</strong> ${escapeHtml(ev.missing_concepts.slice(0,2).join("; "))}</div>` : ""}
        `;
      }

      item.innerHTML = `
        <span class="replay-q-label">Q${i + 1}</span>
        <div class="replay-q-text">${escapeHtml(qObj ? qObj.question : "Question")}</div>
        <div class="replay-answer-label">Your Answer</div>
        <div class="replay-answer-text">${escapeHtml(sub.user_answer || "(no answer)")}</div>
        ${evalHtml}
      `;
      mockReplaySubmissions.appendChild(item);
    });
  }
}

// Back button for replay panel
if (mockReplayBackBtn) {
  mockReplayBackBtn.addEventListener("click", () => {
    mockReplayPanel && mockReplayPanel.classList.add("hidden");
    // show appropriate panel based on current active mock state
    if (activeMockState) {
      renderMockState();
    } else {
      mockStartPanel && mockStartPanel.classList.remove("hidden");
    }
  });
}

// ── EMAIL & REPORT EXPORT CONTROLLER ──────────────────────────
async function requestMockReport(email = "") {
  try {
    const res = await fetch(`${API_BASE}/api/mock/report`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: currentSessionId,
        email: email.trim()
      })
    });
    return await res.json();
  } catch (err) {
    return { error: err.message };
  }
}

if (reportSendEmailBtn) {
  reportSendEmailBtn.addEventListener("click", async () => {
    const emailVal = reportEmailInput ? reportEmailInput.value.trim() : "";
    if (!emailVal || !emailVal.includes("@")) {
      showToast("Please enter a valid email address (e.g. engineer@example.com).", "warning");
      if (reportEmailInput) reportEmailInput.focus();
      return;
    }

    reportSendEmailBtn.disabled = true;
    reportSendEmailBtn.textContent = "Sending…";
    if (reportStatusMsg) {
      reportStatusMsg.classList.remove("hidden");
      reportStatusMsg.textContent = "Connecting to email service…";
    }

    const data = await requestMockReport(emailVal);
    reportSendEmailBtn.disabled = false;
    reportSendEmailBtn.textContent = "Send Report";

    if (reportStatusMsg) {
      reportStatusMsg.classList.remove("hidden");
      if (data.email_sent) {
        reportStatusMsg.style.borderColor = "rgba(16, 185, 129, 0.4)";
        reportStatusMsg.style.color = "#34d399";
        reportStatusMsg.textContent = `✓ ${data.email_message || "Report dispatched successfully!"}`;
        showToast("Report emailed successfully!", "success");
      } else {
        reportStatusMsg.style.borderColor = "rgba(245, 158, 11, 0.4)";
        reportStatusMsg.style.color = "#fcd34d";
        reportStatusMsg.textContent = `ℹ️ ${data.email_message || "Report generated. You can copy or download below."}`;
        showToast("Report generated for download/copy.", "info");
      }
    }
  });
}

if (reportCopyBtn) {
  reportCopyBtn.addEventListener("click", async () => {
    reportCopyBtn.disabled = true;
    reportCopyBtn.textContent = "Generating…";

    const data = await requestMockReport();
    reportCopyBtn.disabled = false;
    reportCopyBtn.textContent = "📋 Copy Summary";

    const md = data.report_markdown || (activeMockState ? JSON.stringify(activeMockState, null, 2) : "");
    if (md && navigator.clipboard) {
      await navigator.clipboard.writeText(md);
      showToast("Markdown report copied to clipboard!", "success");
      if (reportStatusMsg) {
        reportStatusMsg.classList.remove("hidden");
        reportStatusMsg.style.borderColor = "rgba(16, 185, 129, 0.4)";
        reportStatusMsg.style.color = "#34d399";
        reportStatusMsg.textContent = "✓ Markdown report copied to clipboard!";
      }
    } else {
      showToast("Could not copy automatically. You can download the report below.", "warning");
    }
  });
}

if (reportDownloadBtn) {
  reportDownloadBtn.addEventListener("click", async () => {
    reportDownloadBtn.disabled = true;
    reportDownloadBtn.textContent = "Downloading…";

    const data = await requestMockReport();
    reportDownloadBtn.disabled = false;
    reportDownloadBtn.textContent = "⬇ Download (.md)";

    const md = data.report_markdown || "# CoreCheck Report\n\nNo report data.";
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `corecheck_interview_report_${currentSessionId.slice(0, 8)}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast("Report downloaded (.md)!", "success");

    if (reportStatusMsg) {
      reportStatusMsg.classList.remove("hidden");
      reportStatusMsg.style.borderColor = "rgba(16, 185, 129, 0.4)";
      reportStatusMsg.style.color = "#34d399";
      reportStatusMsg.textContent = "✓ Report downloaded (.md)!";
    }
  });
}

mockSubmitAnswerBtn && mockSubmitAnswerBtn.addEventListener("click", async () => {
  const answer = mockAnswerInput.value.trim();
  if (!answer) {
    showToast("Please write your answer before continuing.", "warning");
    return;
  }

  if (!activeMockState?.questions?.length) {
    showToast("Initializing mock interview session...", "info");
    await startNewMock();
    if (!activeMockState?.questions?.length) {
      showToast("Could not start mock session. Please click 'Start New Mock'.", "warning");
      return;
    }
  }

  const currIdx = activeMockState.current_index || 0;
  const currQ   = activeMockState.questions[currIdx];
  if (!currQ) {
    showToast("Could not identify the current question.", "error");
    return;
  }

  mockSubmitAnswerBtn.disabled    = true;
  mockSubmitAnswerBtn.textContent = "Evaluating & Saving…";

  try {
    const res = await fetch(`${API_BASE}/api/mock/answer`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({
        session_id:  currentSessionId,
        question_id: currQ.id,
        user_answer: answer,
      }),
    });

    if (res.ok) {
      const data = await res.json();
      const previousIndex = activeMockState?.current_index || 0;
      activeMockState = data.mock_interview;
      renderMockState();
      const latestSub = (activeMockState.submissions || []).slice(-1)[0];
      if (latestSub && latestSub.evaluation) {
        const sc = Number(latestSub.evaluation.overall_score || 0).toFixed(1);
        const msg = activeMockState.status === "completed"
          ? `Mock complete! Final question scored ${sc}/10.`
          : `Q${previousIndex + 1} scored ${sc}/10 — moving to next stage.`;
        showToast(msg, "success");
      }
    } else {
      const errData = await res.json().catch(() => ({}));
      const msg = errData.error || `Server ${res.status}`;
      showToast(`Submit failed: ${msg}`, "error");
      if (res.status === 400 && msg.includes("No active mock")) {
        activeMockState = null;
        renderMockState();
      }
    }
  } catch (err) {
    showToast(`Network error: ${err.message}`, "error");
  } finally {
    mockSubmitAnswerBtn.disabled    = false;
    mockSubmitAnswerBtn.textContent = "Submit & Continue →";
  }
});

mockHintBtn && mockHintBtn.addEventListener("click", async () => {
  const currIdx = activeMockState?.current_index || 0;
  const currQ = activeMockState?.questions?.[currIdx];
  if (!currQ) return;
  mockHintBtn.disabled = true;
  let hintsRemaining = 3;
  try {
    const res = await fetch(`${API_BASE}/api/mock/hint`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: currentSessionId, question_id: currQ.id }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Server ${res.status}`);
    hintsRemaining = data.hints_remaining;
    if (mockHintPanel) mockHintPanel.classList.remove("hidden");
    if (mockHintText) mockHintText.textContent = data.hint;
    if (mockHintMeta) mockHintMeta.textContent = `Hint ${data.hint_number} of 3 · ${data.hints_remaining} remaining`;
    if (mockAttemptStatus) {
      const currIdx = activeMockState?.current_index || 0;
      const total = activeMockState?.total_questions || 3;
      mockAttemptStatus.textContent = `Stage ${currIdx + 1} of ${total} · ${data.hint_number} hints used`;
    }
    activeMockState.hint_counts = activeMockState.hint_counts || {};
    activeMockState.hint_counts[currQ.id] = data.hint_number;
  } catch (err) {
    showToast(`Could not get hint: ${err.message}`, "error");
    mockHintBtn.disabled = false;
  }
  if (hintsRemaining === 0) mockHintBtn.textContent = "Hints Used";
});


// ── CHAT COACH & THREADS ──────────────────────────────────────
async function loadPastHistory(threadId = currentThreadId) {
  try {
    const res = await fetch(`${API_BASE}/history?session_id=${currentSessionId}&thread_id=${threadId}`);
    if (!res.ok) return;
    const data = await res.json();
    messagesDiv.innerHTML = "";
    if (data.history && data.history.length > 0) {
      for (const msg of data.history) {
        renderChatMessage(msg.role === "assistant" ? "bot" : "user", msg.content, false);
      }
      messagesDiv.scrollTop = messagesDiv.scrollHeight;
    } else {
      messagesDiv.innerHTML = `
        <div class="message bot-message">
          <div class="message-content">
            Hey! I'm your CoreCheck AI Coach.<br><br>
            Ask me any question in simple terms, or tap <strong>🎙️</strong> to speak your query. You can ask: <em>"Explain FlashAttention in simple words"</em>, <em>"How does Adam optimizer work?"</em>, or <em>"What should I study next?"</em>
          </div>
        </div>
      `;
    }
  } catch {}
}

async function loadChatThreads() {
  if (!previousChatsList) return;
  try {
    const res = await fetch(`${API_BASE}/api/chat/threads?session_id=${currentSessionId}`);
    if (!res.ok) return;
    const data = await res.json();
    chatThreads = data.threads || [];
    renderChatThreads();
  } catch (err) {
    console.warn("Could not load chat threads:", err);
  }
}

function renderChatThreads() {
  if (!previousChatsList) return;
  previousChatsList.innerHTML = "";

  if (!chatThreads.length) {
    previousChatsList.innerHTML = `<div class="empty-threads-note">No chats yet in this session. Ask a question to begin!</div>`;
    return;
  }

  chatThreads.forEach(t => {
    const item = document.createElement("div");
    item.className = `thread-item ${t.thread_id === currentThreadId ? "active" : ""}`;
    item.title = t.title || "Conversation";

    const iconSpan = document.createElement("span");
    iconSpan.className = "thread-icon";
    iconSpan.textContent = "💬";

    const contentDiv = document.createElement("div");
    contentDiv.className = "thread-content";

    const titleSpan = document.createElement("span");
    titleSpan.className = "thread-title";
    titleSpan.textContent = t.title || "Conversation";

    const metaSpan = document.createElement("span");
    metaSpan.className = "thread-meta";
    metaSpan.textContent = `${t.message_count || 0} msg${t.message_count === 1 ? "" : "s"}`;

    contentDiv.appendChild(titleSpan);
    contentDiv.appendChild(metaSpan);

    const delBtn = document.createElement("button");
    delBtn.className = "thread-del-btn";
    delBtn.type = "button";
    delBtn.title = "Delete this conversation";
    delBtn.innerHTML = "×";
    delBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      if (!confirm(`Delete conversation "${t.title}"?`)) return;
      try {
        await fetch(`${API_BASE}/api/chat/threads/${t.thread_id}?session_id=${currentSessionId}`, { method: "DELETE" });
        if (t.thread_id === currentThreadId) {
          currentThreadId = getDefaultThreadId(currentSessionId);
          localStorage.setItem("corecheck_active_thread", currentThreadId);
          await loadPastHistory(currentThreadId);
        }
        await loadChatThreads();
        showToast("Conversation deleted.", "info");
      } catch (err) {
        showToast("Failed to delete conversation: " + err.message, "error");
      }
    });

    item.appendChild(iconSpan);
    item.appendChild(contentDiv);
    item.appendChild(delBtn);

    item.addEventListener("click", async () => {
      if (t.thread_id === currentThreadId) return;
      stopVoicePlayback();
      currentThreadId = t.thread_id;
      localStorage.setItem("corecheck_active_thread", currentThreadId);
      renderChatThreads();
      await loadPastHistory(currentThreadId);
      showToast(`Opened: ${t.title}`, "info");
    });

    previousChatsList.appendChild(item);
  });
}

async function startFreshThread() {
  stopVoicePlayback();
  try {
    const res = await fetch(`${API_BASE}/api/chat/threads`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: currentSessionId, title: "New Conversation" })
    });
    if (res.ok) {
      const data = await res.json();
      currentThreadId = data.thread.thread_id;
      localStorage.setItem("corecheck_active_thread", currentThreadId);
    } else {
      currentThreadId = "th_" + Math.random().toString(36).substring(2, 9);
      localStorage.setItem("corecheck_active_thread", currentThreadId);
    }
  } catch {
    currentThreadId = "th_" + Math.random().toString(36).substring(2, 9);
    localStorage.setItem("corecheck_active_thread", currentThreadId);
  }

  if (messagesDiv) {
    messagesDiv.innerHTML = `
      <div class="message bot-message">
        <div class="message-content">
          Hey! Fresh chat thread ready with CoreCheck AI Coach.<br><br>
          Ask me any technical question in simple words, or click <strong>🎙️</strong> to speak.
        </div>
      </div>
    `;
  }
  if (userInput) {
    userInput.value = "";
    autoResize(userInput);
    userInput.focus();
  }
  await loadChatThreads();
  showToast("Fresh conversation thread started!", "info");
}

// ── VOICE & SPEECH CONTROLLER ─────────────────────────────────
function stopVoicePlayback() {
  if (window.speechSynthesis) {
    try { window.speechSynthesis.cancel(); } catch {}
  }
  if (currentAudioPlayer) {
    try { currentAudioPlayer.pause(); } catch {}
    currentAudioPlayer = null;
  }
  currentUtterance = null;
  document.querySelectorAll(".audio-play-btn").forEach(b => {
    b.classList.remove("playing");
    const icon = b.querySelector(".audio-btn-icon");
    const text = b.querySelector(".audio-btn-text");
    if (icon) icon.textContent = "🔊";
    if (text) text.textContent = "Listen";
  });
}

async function playVoice(text, btnElement = null) {
  stopVoicePlayback();
  if (!text) return;

  const clean = text
    .replace(/\[Ref\s*[^\]]*\]/gi, "")
    .replace(/\bRef\s*\d+\b/gi, "")
    .replace(/```[\s\S]*?```/g, "Code block omitted.")
    .replace(/[#*`$_]/g, "")
    .trim();

  if (!clean) return;

  if (btnElement) {
    btnElement.classList.add("playing");
    const icon = btnElement.querySelector(".audio-btn-icon");
    const textSpan = btnElement.querySelector(".audio-btn-text");
    if (icon) icon.textContent = "⏹";
    if (textSpan) textSpan.textContent = "Stop";
  }

  // Tier 1: HTML5 SpeechSynthesis (100% free, zero network lag, native)
  if ("speechSynthesis" in window) {
    try {
      const utterance = new SpeechSynthesisUtterance(clean);
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      const voices = window.speechSynthesis.getVoices();
      const naturalVoice = voices.find(v => v.lang.startsWith("en") && (
        v.name.includes("Google") || v.name.includes("Natural") || v.name.includes("Samantha") || v.name.includes("David")
      ));
      if (naturalVoice) utterance.voice = naturalVoice;

      utterance.onend = () => { stopVoicePlayback(); };
      utterance.onerror = () => { stopVoicePlayback(); };
      currentUtterance = utterance;
      window.speechSynthesis.speak(utterance);
      return;
    } catch (e) {
      console.warn("SpeechSynthesis failed, trying backend TTS:", e);
    }
  }

  // Tier 2: Backend /api/tts Endpoint (gTTS / pyttsx3 fallback)
  try {
    const res = await fetch(`${API_BASE}/api/tts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: clean, session_id: currentSessionId })
    });
    if (!res.ok) throw new Error("TTS generation failed");
    const blob = await res.blob();
    const audioUrl = URL.createObjectURL(blob);
    const audio = new Audio(audioUrl);
    currentAudioPlayer = audio;
    audio.onended = () => {
      stopVoicePlayback();
      URL.revokeObjectURL(audioUrl);
    };
    audio.onerror = () => {
      stopVoicePlayback();
      URL.revokeObjectURL(audioUrl);
    };
    audio.play();
  } catch (err) {
    stopVoicePlayback();
    console.warn("Audio playback error:", err);
  }
}

function updateVoiceToggleUI() {
  if (!voiceToggleBtn) return;
  if (voiceAutoPlay) {
    voiceToggleBtn.classList.add("active");
    if (voiceToggleIcon) voiceToggleIcon.textContent = "🔊";
    if (voiceToggleLabel) voiceToggleLabel.textContent = "Voice Reply: On";
  } else {
    voiceToggleBtn.classList.remove("active");
    if (voiceToggleIcon) voiceToggleIcon.textContent = "🔇";
    if (voiceToggleLabel) voiceToggleLabel.textContent = "Voice Reply: Off";
  }
}

if (voiceToggleBtn) {
  updateVoiceToggleUI();
  voiceToggleBtn.addEventListener("click", () => {
    voiceAutoPlay = !voiceAutoPlay;
    localStorage.setItem("corecheck_voice_reply", voiceAutoPlay);
    updateVoiceToggleUI();
    showToast(voiceAutoPlay ? "Voice reply enabled! Coach will speak answers." : "Voice reply disabled.", "info");
    if (!voiceAutoPlay) stopVoicePlayback();
  });
}

function updateVoiceStatusUI(recording, statusMsg = "") {
  if (!voiceStatusBar) return;
  if (recording) {
    voiceStatusBar.classList.remove("hidden");
    if (voiceStatusText) voiceStatusText.textContent = statusMsg || "Listening... Speak your query";
    if (voiceRecordBtn) voiceRecordBtn.classList.add("recording");
    if (micIcon) micIcon.textContent = "🔴";
  } else {
    voiceStatusBar.classList.add("hidden");
    if (voiceRecordBtn) voiceRecordBtn.classList.remove("recording");
    if (micIcon) micIcon.textContent = "🎙️";
  }
}

function startVoiceInput(targetTextarea, statusCallback) {
  if (isRecordingVoice) {
    stopVoiceInput();
    return;
  }

  // Tier 1: Web Speech Recognition API (instant client-side transcription)
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRecognition) {
    try {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = "en-US";

      let originalVal = targetTextarea.value;
      if (originalVal && !originalVal.endsWith(" ")) originalVal += " ";

      recognition.onstart = () => {
        isRecordingVoice = true;
        activeSpeechRecognition = recognition;
        if (statusCallback) statusCallback(true, "Listening... Speak now");
      };

      recognition.onresult = (e) => {
        let transcript = "";
        for (let i = e.resultIndex; i < e.results.length; ++i) {
          transcript += e.results[i][0].transcript;
        }
        targetTextarea.value = originalVal + transcript;
        autoResize(targetTextarea);
      };

      recognition.onerror = (e) => {
        console.warn("Speech recognition notice:", e.error);
        stopVoiceInput();
        if (e.error === "not-allowed") {
          showToast("Microphone permission denied. Please allow microphone in browser.", "warning");
        }
      };

      recognition.onend = () => {
        stopVoiceInput();
      };

      recognition.start();
      return;
    } catch (e) {
      console.warn("Web Speech API init error:", e);
    }
  }

  // Tier 2: MediaRecorder with backend /api/transcribe fallback
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
      isRecordingVoice = true;
      audioChunks = [];
      const rec = new MediaRecorder(stream);
      mediaRecorder = rec;
      rec.ondataavailable = e => { if (e.data.size > 0) audioChunks.push(e.data); };
      rec.onstop = async () => {
        stream.getTracks().forEach(t => t.stop());
        if (statusCallback) statusCallback(false, "Transcribing audio...");
        const blob = new Blob(audioChunks, { type: "audio/webm" });
        const reader = new FileReader();
        reader.onloadend = async () => {
          try {
            const res = await fetch(`${API_BASE}/api/transcribe`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                audio_base64: reader.result,
                mime_type: "audio/webm",
                session_id: currentSessionId
              })
            });
            const data = await res.json();
            if (data.text) {
              const prev = targetTextarea.value;
              targetTextarea.value = prev ? `${prev} ${data.text}` : data.text;
              autoResize(targetTextarea);
              showToast("Voice transcribed successfully!", "success");
            }
          } catch (err) {
            showToast("Transcription failed: " + err.message, "error");
          } finally {
            if (statusCallback) statusCallback(false, "");
          }
        };
        reader.readAsDataURL(blob);
      };
      rec.start();
      if (statusCallback) statusCallback(true, "Recording audio... Speak now");
    }).catch(err => {
      showToast("Could not access microphone: " + err.message, "error");
    });
  } else {
    showToast("Voice recording is not supported in this browser.", "warning");
  }
}

function stopVoiceInput() {
  if (activeSpeechRecognition) {
    try { activeSpeechRecognition.stop(); } catch {}
    activeSpeechRecognition = null;
  }
  if (mediaRecorder && mediaRecorder.state !== "inactive") {
    try { mediaRecorder.stop(); } catch {}
    mediaRecorder = null;
  }
  isRecordingVoice = false;
  updateVoiceStatusUI(false);
  if (practiceMicBtn) practiceMicBtn.classList.remove("recording");
  if (mockMicBtn) mockMicBtn.classList.remove("recording");
}

if (voiceRecordBtn) {
  voiceRecordBtn.addEventListener("click", () => {
    if (isRecordingVoice) {
      stopVoiceInput();
    } else {
      startVoiceInput(userInput, (recording, msg) => {
        updateVoiceStatusUI(recording, msg);
      });
    }
  });
}

if (voiceCancelBtn) {
  voiceCancelBtn.addEventListener("click", () => {
    stopVoiceInput();
  });
}

if (practiceMicBtn) {
  practiceMicBtn.addEventListener("click", () => {
    if (isRecordingVoice) {
      stopVoiceInput();
    } else {
      practiceMicBtn.classList.add("recording");
      startVoiceInput(practiceUserAnswer, (recording, msg) => {
        if (!recording) practiceMicBtn.classList.remove("recording");
      });
    }
  });
}

if (mockMicBtn) {
  mockMicBtn.addEventListener("click", () => {
    if (isRecordingVoice) {
      stopVoiceInput();
    } else {
      mockMicBtn.classList.add("recording");
      startVoiceInput(mockAnswerInput, (recording, msg) => {
        if (!recording) mockMicBtn.classList.remove("recording");
      });
    }
  });
}

function renderChatMessage(role, text = "", isThinking = false) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role === "user" ? "user-message" : "bot-message"}`;
  if (isThinking) wrapper.classList.add("thinking");

  const content = document.createElement("div");
  content.className = "message-content";

  if (isThinking) {
    content.innerHTML = `
      <div class="thinking-indicator">
        <span>Thinking</span>
        <span class="thinking-dots"><span></span><span></span><span></span></span>
      </div>`;
  } else if (role === "user") {
    content.textContent = text;
  } else {
    // Strip out all [Ref 1], [Ref 2], Ref 1, etc.
    const cleaned = (text || "")
      .replace(/\[Ref\s*[^\]]*\]/gi, "")
      .replace(/\bRef\s*\d+\b/gi, "")
      .trim();
    content.innerHTML = marked.parse(cleaned);
    renderMath(content);

    // Audio listen button for bot messages
    const audioBar = document.createElement("div");
    audioBar.className = "message-audio-bar";
    const playBtn = document.createElement("button");
    playBtn.className = "audio-play-btn";
    playBtn.type = "button";
    playBtn.title = "Listen to answer (Voice)";
    playBtn.innerHTML = `<span class="audio-btn-icon">🔊</span> <span class="audio-btn-text">Listen</span>`;
    playBtn.addEventListener("click", () => {
      if (playBtn.classList.contains("playing")) {
        stopVoicePlayback();
      } else {
        playVoice(cleaned, playBtn);
      }
    });
    audioBar.appendChild(playBtn);
    content.appendChild(audioBar);
  }

  wrapper.appendChild(content);
  messagesDiv.appendChild(wrapper);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
  return wrapper;
}

function renderAttachmentPreview() {
  if (!chatAttachmentPreview) return;
  chatAttachmentPreview.innerHTML = "";
  if (!pendingChatAttachments.length) {
    chatAttachmentPreview.classList.add("hidden");
    return;
  }
  chatAttachmentPreview.classList.remove("hidden");
  pendingChatAttachments.forEach((att, idx) => {
    const chip = document.createElement("div");
    chip.className = "attachment-chip";
    if (att.preview_url) {
      const img = document.createElement("img");
      img.src = att.preview_url;
      img.alt = att.name;
      chip.appendChild(img);
    }
    const nameSpan = document.createElement("span");
    nameSpan.textContent = att.name;
    chip.appendChild(nameSpan);

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "attachment-remove-btn";
    removeBtn.textContent = "×";
    removeBtn.title = "Remove attachment";
    removeBtn.addEventListener("click", () => {
      pendingChatAttachments.splice(idx, 1);
      renderAttachmentPreview();
    });
    chip.appendChild(removeBtn);
    chatAttachmentPreview.appendChild(chip);
  });
}

function handleSelectedChatFiles(files) {
  if (!files || !files.length) return;
  Array.from(files).slice(0, 3).forEach(file => {
    if (file.size > 5 * 1024 * 1024) {
      showToast(`"${file.name}" is larger than 5 MB.`, "warning");
      return;
    }
    const isImage = file.type.startsWith("image/");
    const isPdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
    const reader = new FileReader();
    if (isImage || isPdf) {
      reader.onload = () => {
        const result = String(reader.result || "");
        const base64 = result.includes(",") ? result.split(",")[1] : result;
        pendingChatAttachments.push({
          name: file.name,
          mime_type: file.type || (isPdf ? "application/pdf" : "image/png"),
          data_base64: base64,
          preview_url: isImage ? result : null,
        });
        renderAttachmentPreview();
      };
      reader.readAsDataURL(file);
    } else {
      reader.onload = () => {
        pendingChatAttachments.push({
          name: file.name,
          mime_type: file.type || "text/plain",
          text_content: String(reader.result || ""),
        });
        renderAttachmentPreview();
      };
      reader.readAsText(file);
    }
  });
}

chatAttachBtn && chatAttachBtn.addEventListener("click", () => {
  if (chatAttachmentInput) chatAttachmentInput.click();
});

chatAttachmentInput && chatAttachmentInput.addEventListener("change", (e) => {
  handleSelectedChatFiles(e.target.files);
  e.target.value = "";
});

userInput && userInput.addEventListener("paste", (e) => {
  const items = e.clipboardData ? Array.from(e.clipboardData.items || []) : [];
  const imageFiles = items
    .filter(item => item.kind === "file" && item.type.startsWith("image/"))
    .map(item => item.getAsFile())
    .filter(Boolean);
  if (imageFiles.length) {
    e.preventDefault();
    handleSelectedChatFiles(imageFiles);
    showToast("Screenshot attached!", "info");
  }
});

async function sendMessage(messageText) {
  const rawText = messageText || (userInput ? userInput.value.trim() : "");
  const attachmentsToSend = !messageText ? pendingChatAttachments.slice() : [];
  const text = rawText || (attachmentsToSend.length ? "Please review and explain the attached file." : "");
  if (!text) return;

  stopVoicePlayback();
  if (userInput && !messageText) { userInput.value = ""; autoResize(userInput); }
  if (!messageText) {
    pendingChatAttachments = [];
    renderAttachmentPreview();
  }
  if (sendBtn) sendBtn.disabled = true;

  const attLabel = attachmentsToSend.length
    ? `\n\n📎 ${attachmentsToSend.map(a => a.name).join(", ")}`
    : "";
  renderChatMessage("user", text + attLabel);
  const botWrapper = renderChatMessage("bot", "", true);
  const botContent = botWrapper.querySelector(".message-content");

  let accumulated = "";
  let streamDone  = false;

  try {
    const apiAttachments = attachmentsToSend.map(({ name, mime_type, data_base64, text_content }) => ({
      name,
      mime_type,
      ...(data_base64 ? { data_base64 } : {}),
      ...(text_content !== undefined ? { text_content } : {}),
    }));
    const res = await fetch(`${API_BASE}/chat`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({
        message: text,
        session_id: currentSessionId,
        thread_id: currentThreadId,
        attachments: apiAttachments,
      }),
    });

    const reader  = res.body.getReader();
    const decoder = new TextDecoder();
    let   buffer  = "";

    while (!streamDone) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop();

      for (const event of events) {
        const line = event.trim();
        if (!line.startsWith("data: ")) continue;
        const payload = line.slice(6).trim();
        if (payload === "[DONE]") { streamDone = true; break; }

        try {
          const parsed = JSON.parse(payload);
          if (parsed.error) {
            botWrapper.classList.remove("thinking");
            botContent.textContent = `Error: ${parsed.error}`;
            streamDone = true; break;
          }
          if (parsed.chunk) {
            if (!accumulated) botWrapper.classList.remove("thinking");
            accumulated += parsed.chunk;
            const cleaned = accumulated
              .replace(/\[Ref\s*[^\]]*\]/gi, "")
              .replace(/\bRef\s*\d+\b/gi, "");
            botContent.innerHTML = marked.parse(cleaned);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
          }
        } catch {}
      }
    }

    if (accumulated) {
      const finalCleaned = accumulated
        .replace(/\[Ref\s*[^\]]*\]/gi, "")
        .replace(/\bRef\s*\d+\b/gi, "")
        .trim();
      botContent.innerHTML = marked.parse(finalCleaned);
      renderMath(botContent);

      // Attach audio listen button
      const audioBar = document.createElement("div");
      audioBar.className = "message-audio-bar";
      const playBtn = document.createElement("button");
      playBtn.className = "audio-play-btn";
      playBtn.type = "button";
      playBtn.title = "Listen to answer (Voice)";
      playBtn.innerHTML = `<span class="audio-btn-icon">🔊</span> <span class="audio-btn-text">Listen</span>`;
      playBtn.addEventListener("click", () => {
        if (playBtn.classList.contains("playing")) {
          stopVoicePlayback();
        } else {
          playVoice(finalCleaned, playBtn);
        }
      });
      audioBar.appendChild(playBtn);
      botContent.appendChild(audioBar);

      // Auto-play voice reply if user has voice reply enabled
      if (voiceAutoPlay) {
        playVoice(finalCleaned, playBtn);
      }
      loadChatThreads();
    } else if (!botContent.textContent.startsWith("Error")) {
      botWrapper.classList.remove("thinking");
      botContent.textContent = "No response from model. Try again.";
    }

  } catch {
    botWrapper.classList.remove("thinking");
    botContent.textContent = "Could not reach the backend. Is python app.py running?";
  }

  if (sendBtn) sendBtn.disabled = false;
  if (userInput) userInput.focus();
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

sendBtn && sendBtn.addEventListener("click", () => sendMessage());

userInput && userInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});

userInput && userInput.addEventListener("input", () => autoResize(userInput));

document.querySelector(".quick-prompts")?.addEventListener("click", e => {
  const btn = e.target.closest(".prompt-btn");
  if (btn?.dataset.prompt) { switchMode("chat"); sendMessage(btn.dataset.prompt); }
});

newChatBtn && newChatBtn.addEventListener("click", startFreshThread);
sidebarNewChatBtn && sidebarNewChatBtn.addEventListener("click", startFreshThread);


// ── SESSION RESET ─────────────────────────────────────────────
async function resetSession() {
  if (!confirm("Reset your session? This clears chat history and mock state.")) return;
  try {
    await fetch(`${API_BASE}/clear`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ session_id: currentSessionId }),
    });
  } catch {}

  currentSessionId = typeof crypto !== "undefined" && crypto.randomUUID
    ? crypto.randomUUID()
    : "sess_" + Math.random().toString(36).substring(2, 10);
  localStorage.setItem("corecheck_session_id", currentSessionId);
  currentThreadId = getDefaultThreadId(currentSessionId);
  localStorage.setItem("corecheck_active_thread", currentThreadId);

  // Reset practice caches
  practiceDraftsCache = {};
  practiceEvalsCache = {};
  practiceRevealedCache = {};
  practiceSelectedOptions = {};

  if (sessionDisplay) {
    sessionDisplay.textContent = currentSessionId.slice(0, 8) + "…";
    sessionDisplay.title       = currentSessionId;
  }

  messagesDiv.innerHTML = "";
  renderChatMessage("bot", "Session reset. Fresh start!");
  loadChatThreads();
  activeMockState = null;
  switchMode("home");
}

clearBtn && clearBtn.addEventListener("click", resetSession);


// ── UTILITIES ─────────────────────────────────────────────────
function escapeHtml(text) {
  if (!text) return "";
  return String(text)
    .replace(/&/g,  "&amp;")
    .replace(/</g,  "&lt;")
    .replace(/>/g,  "&gt;")
    .replace(/"/g,  "&quot;")
    .replace(/'/g,  "&#039;");
}

function autoResize(el) {
  el.style.height = "auto";
  el.style.height = el.scrollHeight + "px";
}
