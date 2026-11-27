// =============================================================
// CoreCheck — Developer Interview Workspace
// Frontend Controller
// =============================================================

const API_BASE = "http://localhost:5000";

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
const topicSelect           = document.getElementById("topicSelect");
const difficultySelect      = document.getElementById("difficultySelect");
const randomQuestionBtn     = document.getElementById("randomQuestionBtn");
const pqTopic               = document.getElementById("pqTopic");
const pqSubtopic            = document.getElementById("pqSubtopic");
const pqDifficulty          = document.getElementById("pqDifficulty");
const pqText                = document.getElementById("pqText");
const pqTags                = document.getElementById("pqTags");
const pqRubricContent       = document.getElementById("pqRubricContent");
const practiceUserAnswer    = document.getElementById("practiceUserAnswer");
const pqPrevBtn             = document.getElementById("pqPrevBtn");
const pqNextBtn             = document.getElementById("pqNextBtn");
const pqToggleReferencesBtn = document.getElementById("pqToggleReferencesBtn");
const pqToggleAnswerBtn     = document.getElementById("pqToggleAnswerBtn");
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
const mockSubmissionsList = document.getElementById("mockSubmissionsList");
const mockRestartBtn      = document.getElementById("mockRestartBtn");

// Report & Export Elements
const mockSummaryRankBadge = document.getElementById("mockSummaryRankBadge");
const reportEmailInput     = document.getElementById("reportEmailInput");
const reportSendEmailBtn   = document.getElementById("reportSendEmailBtn");
const reportCopyBtn        = document.getElementById("reportCopyBtn");
const reportDownloadBtn    = document.getElementById("reportDownloadBtn");
const reportStatusMsg      = document.getElementById("reportStatusMsg");

// Chat
const messagesDiv = document.getElementById("messages");
const userInput   = document.getElementById("userInput");
const sendBtn     = document.getElementById("sendBtn");
const newChatBtn  = document.getElementById("newChatBtn");

// Theme & Mobile references
const themeToggleBtn       = document.getElementById("themeToggleBtn");
const themeIcon            = document.getElementById("themeIcon");
const themeLabel           = document.getElementById("themeLabel");
const mobileMenuBtn        = document.getElementById("mobileMenuBtn");
const sidebar              = document.getElementById("sidebar");
const sidebarBackdrop      = document.getElementById("sidebarBackdrop");
const mockDifficultySelect = document.getElementById("mockDifficultySelect");


// ── APPLICATION STATE ─────────────────────────────────────────
let currentMode           = "home";
let practiceQuestions     = [];
let currentPracticeIndex  = 0;
let currentPracticeQuestion = null;
let activeMockState       = null;
let topicsData            = [];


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
      await loadPastHistory();
      await checkActiveMockSession();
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
  if (mode === "chat")  messagesDiv.scrollTop = messagesDiv.scrollHeight;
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


// ── PRACTICE DRILL ────────────────────────────────────────────
async function loadTopics() {
  try {
    const res = await fetch(`${API_BASE}/api/topics`);
    if (!res.ok) return;
    const data = await res.json();
    topicsData = data.topics || [];

    const total = topicsData.reduce((acc, t) => acc + t.question_count, 0);
    topicSelect.innerHTML = `<option value="">All Topics (${total})</option>`;
    topicsData.forEach(t => {
      const opt = document.createElement("option");
      opt.value = t.topic;
      opt.textContent = `${t.topic} (${t.question_count})`;
      topicSelect.appendChild(opt);
    });
  } catch (err) {
    console.warn("Could not load topics:", err);
  }
}

async function fetchPracticeQuestions() {
  const topic      = topicSelect ? topicSelect.value : "";
  const difficulty = difficultySelect ? difficultySelect.value : "";
  const params = new URLSearchParams();
  if (topic)      params.append("topic", topic);
  if (difficulty) params.append("difficulty", difficulty);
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
    pqIdealAnswerCard.classList.add("hidden");
    return;
  }

  currentPracticeQuestion = practiceQuestions[currentPracticeIndex];
  pqTopic.textContent      = currentPracticeQuestion.topic      || "ML";
  pqSubtopic.textContent   = currentPracticeQuestion.subtopic   || "Core";
  pqDifficulty.textContent = currentPracticeQuestion.difficulty || "Mid";
  pqText.textContent       = currentPracticeQuestion.question;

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

  practiceUserAnswer.value = "";
  pqIdealAnswerCard.classList.add("hidden");
  pqToggleAnswerBtn.textContent = "Ideal Answer";
  if (pqReferencesCard)      pqReferencesCard.classList.add("hidden");
  if (pqToggleReferencesBtn) pqToggleReferencesBtn.textContent = "References";
  if (pqScorecard)           pqScorecard.classList.add("hidden");
}

topicSelect      && topicSelect.addEventListener("change",      fetchPracticeQuestions);
difficultySelect && difficultySelect.addEventListener("change", fetchPracticeQuestions);

randomQuestionBtn && randomQuestionBtn.addEventListener("click", () => {
  if (practiceQuestions.length > 1) {
    let idx = Math.floor(Math.random() * practiceQuestions.length);
    if (idx === currentPracticeIndex) idx = (idx + 1) % practiceQuestions.length;
    currentPracticeIndex = idx;
    renderPracticeQuestion();
  }
});

pqPrevBtn && pqPrevBtn.addEventListener("click", () => {
  if (practiceQuestions.length > 0) {
    currentPracticeIndex = (currentPracticeIndex - 1 + practiceQuestions.length) % practiceQuestions.length;
    renderPracticeQuestion();
  }
});

pqNextBtn && pqNextBtn.addEventListener("click", () => {
  if (practiceQuestions.length > 0) {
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
      if (pqReferencesMethod) pqReferencesMethod.textContent = data.retrieval_method || "hybrid";

      if (data.citations && data.citations.length > 0) {
        pqReferencesBody.innerHTML = "";
        data.citations.forEach(c => {
          const item = document.createElement("div");
          item.className  = "reference-snippet-item";
          item.innerHTML  = `
            <div class="reference-snippet-header">
              <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;">
                <span class="ref-pill">Source #${c.ref_number}</span>
                <strong style="color:#e2e8f0; font-size:0.78rem;">${escapeHtml(c.source_file)}</strong>
                <span style="color:#475569; font-size:0.72rem;">${escapeHtml(c.section)}</span>
              </div>
              <span style="color:#475569; font-size:0.68rem; font-family:monospace;">${(Number(c.score || 0) * 100).toFixed(0)}%</span>
            </div>
            <div class="reference-snippet-text">${escapeHtml(c.snippet)}</div>
          `;
          pqReferencesBody.appendChild(item);
        });
      } else {
        pqReferencesBody.innerHTML = `<p style="color:#71717a">No matching references found for this question.</p>`;
      }
    }
  } catch {
    pqReferencesBody.innerHTML = `<p style="color:#ef4444">Could not fetch references. Is the backend running?</p>`;
  }
}

pqToggleReferencesBtn && pqToggleReferencesBtn.addEventListener("click", loadGroundedReferences);

// Ideal answer toggle
pqToggleAnswerBtn && pqToggleAnswerBtn.addEventListener("click", () => {
  if (!currentPracticeQuestion) return;
  const hidden = pqIdealAnswerCard.classList.contains("hidden");
  if (hidden) {
    pqIdealAnswerBody.innerHTML  = marked.parse(currentPracticeQuestion.ideal_answer || "No model answer provided.");
    pqIdealAnswerCard.classList.remove("hidden");
    pqToggleAnswerBtn.textContent = "Hide Answer";
  } else {
    pqIdealAnswerCard.classList.add("hidden");
    pqToggleAnswerBtn.textContent = "Ideal Answer";
  }
});

// Evaluate answer
pqEvaluateBtn && pqEvaluateBtn.addEventListener("click", async () => {
  const ans = practiceUserAnswer ? practiceUserAnswer.value.trim() : "";
  if (!ans) { showToast("Write your answer first, then evaluate.", "warning"); return; }
  if (!currentPracticeQuestion) return;

  pqEvaluateBtn.disabled    = true;
  pqEvaluateBtn.textContent = "Evaluating…";

  try {
    const res = await fetch(`${API_BASE}/api/evaluate`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({
        question_id: currentPracticeQuestion.id,
        user_answer: ans,
        session_id:  currentSessionId,
      }),
    });

    if (!res.ok) throw new Error(`Server ${res.status}`);
    const data = await res.json();
    renderEvaluationScorecard(data.evaluation);
  } catch (err) {
    showToast(`Evaluation failed: ${err.message}`, "error");
  } finally {
    pqEvaluateBtn.disabled    = false;
    pqEvaluateBtn.textContent = "Evaluate";
  }
});

function renderEvaluationScorecard(ev) {
  if (!ev || !pqScorecard) return;

  scorecardVerdict.textContent    = ev.verdict || "Evaluated";
  scorecardOverallNum.textContent = Number(ev.overall_score).toFixed(1);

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

  scorecardMissingList.innerHTML = "";
  (ev.missing_concepts || []).forEach(m => {
    const li = document.createElement("li"); li.textContent = m;
    scorecardMissingList.appendChild(li);
  });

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
  pqScorecard.scrollIntoView({ behavior: "smooth", block: "start" });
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
    return;
  }

  mockActivePanel  && mockActivePanel.classList.remove("hidden");
  mockSummaryPanel && mockSummaryPanel.classList.add("hidden");

  const currIdx = activeMockState.current_index || 0;
  const total   = activeMockState.total_questions || 3;
  const currQ   = activeMockState.questions ? activeMockState.questions[currIdx] : null;
  if (!currQ) return;

  mockStepIndicator.textContent = `Question ${currIdx + 1} of ${total}`;
  mockProgressFill.style.width  = `${Math.max(5, Math.round((currIdx / total) * 100))}%`;
  mockTopicBadge.textContent    = currQ.topic      || "ML";
  mockDiffBadge.textContent     = currQ.difficulty || "Senior";
  mockQuestionText.textContent  = currQ.question;

  mockQuestionTags.innerHTML = "";
  (currQ.tags || []).forEach(t => {
    const span = document.createElement("span");
    span.className = "tag-item"; span.textContent = `#${t}`;
    mockQuestionTags.appendChild(span);
  });

  mockAnswerInput.value = "";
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
      if (ev.strengths?.length)      details += `<div style="margin-top:5px; color:#34d399; font-size:0.76rem;"><strong>Strengths:</strong> ${escapeHtml(ev.strengths.slice(0, 2).join("; "))}</div>`;
      if (ev.missing_concepts?.length) details += `<div style="margin-top:3px; color:#fbbf24; font-size:0.76rem;"><strong>Gaps:</strong> ${escapeHtml(ev.missing_concepts.slice(0, 2).join("; "))}</div>`;
    }

    item.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px; flex-wrap:wrap;">
        <strong style="font-size:0.82rem;">Q${i + 1}: ${escapeHtml(qObj ? qObj.question : "Question")}</strong>
        ${scoreBadge}
      </div>
      <p style="margin-top:6px; color:#a1a1aa; font-size:0.76rem;"><em>Your answer:</em> ${escapeHtml(sub.user_answer)}</p>
      ${details}
    `;
    mockSubmissionsList.appendChild(item);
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
  mockSubmitAnswerBtn.textContent = "Saving…";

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
      activeMockState = data.mock_interview;
      renderMockState();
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


// ── CHAT COACH ────────────────────────────────────────────────
async function loadPastHistory() {
  try {
    const res = await fetch(`${API_BASE}/history?session_id=${currentSessionId}`);
    if (!res.ok) return;
    const data = await res.json();
    if (data.history?.length) {
      messagesDiv.innerHTML = "";
      for (const msg of data.history) {
        renderChatMessage(msg.role === "assistant" ? "bot" : "user", msg.content, false);
      }
      messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }
  } catch {}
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
    const formatted = (text || "").replace(/\[Ref\s*(\d+)\]/g, '<span class="ref-pill">Ref $1</span>');
    content.innerHTML = marked.parse(formatted);
  }

  wrapper.appendChild(content);
  messagesDiv.appendChild(wrapper);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
  return wrapper;
}

async function sendMessage(messageText) {
  const text = messageText || (userInput ? userInput.value.trim() : "");
  if (!text) return;

  if (userInput) { userInput.value = ""; autoResize(userInput); }
  if (sendBtn)   sendBtn.disabled = true;

  renderChatMessage("user", text);
  const botWrapper = renderChatMessage("bot", "", true);
  const botContent = botWrapper.querySelector(".message-content");

  let accumulated = "";
  let streamDone  = false;
  let streamCitations = null;

  try {
    const res = await fetch(`${API_BASE}/chat`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ message: text, session_id: currentSessionId }),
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
          if (parsed.citations)   streamCitations = parsed.citations;
          if (parsed.chunk) {
            if (!accumulated) botWrapper.classList.remove("thinking");
            accumulated += parsed.chunk;
            const html = marked.parse(accumulated.replace(/\[Ref\s*(\d+)\]/g, '<span class="ref-pill">Ref $1</span>'));
            botContent.innerHTML = html;
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
          }
        } catch {}
      }
    }

    // Citation chips
    if (streamCitations?.length && accumulated) {
      const citesDiv = document.createElement("div");
      citesDiv.className = "message-citations";
      citesDiv.innerHTML = `<span class="message-citations-title">References</span><div class="citation-chips"></div>`;
      const chips = citesDiv.querySelector(".citation-chips");
      streamCitations.forEach(c => {
        const chip = document.createElement("span");
        chip.className   = "citation-chip";
        chip.textContent = `${c.source_file} · ${c.section}`;
        chip.title       = c.snippet;
        chips.appendChild(chip);
      });
      botContent.appendChild(citesDiv);
    }

    if (!accumulated && !botContent.textContent.startsWith("Error")) {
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

if (newChatBtn) {
  newChatBtn.addEventListener("click", async () => {
    try {
      await fetch(`${API_BASE}/clear`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ session_id: currentSessionId }),
      });
    } catch {}

    if (messagesDiv) {
      messagesDiv.innerHTML = `
        <div class="message bot-message">
          <div class="message-content">
            Hey! Fresh chat thread started with CoreCheck AI Coach.<br><br>
            Ask me anything: <em>"Explain FlashAttention"</em>, <em>"How does KV cache scaling work?"</em>, or <em>"What should I study next?"</em>
          </div>
        </div>
      `;
    }
    if (userInput) {
      userInput.value = "";
      autoResize(userInput);
      userInput.focus();
    }
    showToast("Fresh chat thread ready.", "info");
  });
}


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

  if (sessionDisplay) {
    sessionDisplay.textContent = currentSessionId.slice(0, 8) + "…";
    sessionDisplay.title       = currentSessionId;
  }

  messagesDiv.innerHTML = "";
  renderChatMessage("bot", "Session reset. Fresh start!");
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
