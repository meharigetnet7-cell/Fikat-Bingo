document.addEventListener("DOMContentLoaded", function () {
  let userName = "Fikat";
  if (window.Telegram && window.Telegram.WebApp) {
    window.Telegram.WebApp.ready();
    window.Telegram.WebApp.expand();
    if (window.Telegram.WebApp.initDataUnsafe && window.Telegram.WebApp.initDataUnsafe.user) {
      userName = window.Telegram.WebApp.initDataUnsafe.user.first_name || userName;
    }
  }

  const BUYING_SECONDS = 30;
  const NEXT_ROUND_SECONDS = 10;
  const CALL_INTERVAL_MS = 2800;
  const BALL_COLORS = ["#2563eb", "#10b981", "#f59e0b", "#dc2626", "#9333ea"];

  const WEBSITE_INVITE_URL = "https://6b08192cbc09b0e91cf717ac--clever-pasca-e42fb5.netlify.app/";
  const TELEGRAM_GROUP_URL = "https://t.me/FikatBingoGroup";

  const TRANSLATIONS = {
    "am": {
      "vip_badge": "VIP 👑", "time_label": "TIME", "balance_label": "BAL",
      "welcome_message": "እንኳን ወደ Fikat Bingo በደህና መጡ!",
      "insufficient_balance": "⚠️ በቂ ባላንስ የለዎትም! እባክዎ ባላንስ ይሙሉ።",
      "sms_instruction": "የሜሴጅ ደረሰኝ በቦቱ ላይ ይላኩ።",
      "copy_text": "Copy",
      "select_stake": "መደብ ይምረጡ",
      "btn_play": "▶️ Play Game", "btn_balance": "💰 Balance",
      "btn_deposit": "➕ Deposit", "btn_withdraw": "💸 Withdraw",
      "menu_invite": "Invite", "menu_group": "Group", "menu_story": "Story",
      "menu_howtoplay": "How to Play", "menu_sendcredit": "Send Credit",
      "lang_display": "🇪🇹 አማርኛ",
      "select_cards": "ካርድ ይምረጡ", "stake_label": "መደብ", "btn_back": "ተመለስ",
      "btn_join": "ጨዋታ ይግቡ (JOIN)",
      "stat_derash": "DERASH", "stat_balls": "BALLS", "stat_players": "PLAYERS",
      "calling_number_label": "የሚጠራ ቁጥር",
      "winner_title": "አሸናፊ", "next_round_text": "ቀጣይ ዙር በ", "seconds_text": "ሰከንድ ይጀምራል"
    },
    "om": {
      "vip_badge": "VIP 👑", "time_label": "YEROO", "balance_label": "QALQALLII",
      "welcome_message": "Fikat Bingo irratti nagaan dhuftan!",
      "insufficient_balance": "⚠️ Baasiin gahaa hin qabdu! Maallaqa guuti.",
      "sms_instruction": "Nagahee ergaa bot irratti ergaa.",
      "copy_text": "Copy",
      "select_stake": "Filannoo filadhu",
      "btn_play": "▶️ Play Game", "btn_balance": "💰 Balance",
      "btn_deposit": "➕ Deposit", "btn_withdraw": "💸 Withdraw",
      "menu_invite": "Invite", "menu_group": "Group", "menu_story": "Story",
      "menu_howtoplay": "How to Play", "menu_sendcredit": "Send Credit",
      "lang_display": "Oromoo",
      "select_cards": "Kaardii filadhu",
      "select_cards": "Kaardii filadhu", "stake_label": "Gatii", "btn_back": "Duubatti",
      "btn_join": "Taphatti seeni",
      "stat_derash": "DERASH", "stat_balls": "BALLS", "stat_players": "PLAYERS",
      "calling_number_label": "Lakkoofsi waamamu",
      "winner_title": "W1NNATAAN", "next_round_text": "Theyna itti aanu", "seconds_text": "sekkeendii keessatti jalqaba"
    },
    "ti": {
      "vip_badge": "VIP 👑", "time_label": "ጊዜ", "balance_label": "ባላንስ",
      "welcome_message": "ናብ Fikat Bingo ብድሓን መጻኹም!",
      "insufficient_balance": "⚠️ እኹል ባላንስ የብልኩምን! ሕጂ ባላንስ መልኡ።",
      "sms_instruction": "ናይ መልእኽቲ ደረሰኝ ኣብቲ ቦት ስደዱ.",
      "copy_text": "Copy",
      "select_stake": "ደረጃ ምረጹ",
      "btn_play": "▶️ Play Game", "btn_balance": "💰 Balance",
      "btn_deposit": "➕ Deposit", "btn_withdraw": "💸 Withdraw",
      "menu_invite": "Invite", "menu_group": "Group", "menu_story": "Story",
      "menu_howtoplay": "How to Play", "menu_sendcredit": "Send Credit",
      "lang_display": "ትግርኛ",
      "select_cards": "ካርድ ምረጹ", "stake_label": "ደረጃ", "btn_back": "ምለስ",
      "btn_join": "ናብ ጸወታ እተው",
      "stat_derash": "DERASH", "stat_balls": "BALLS", "stat_players": "PLAYERS",
      "calling_number_label": "ዝጽዋዕ ቁጽሪ",
      "winner_title": "ተዓዋታይ", "next_round_text": "ቀጻሊ ዙር ኣብ", "seconds_text": "ሰከንድ ይጅምር"
    },
    "en": {
      "vip_badge": "VIP 👑", "time_label": "TIME", "balance_label": "BALANCE",
      "welcome_message": "Welcome to Fikat Bingo!",
      "insufficient_balance": "⚠️ Insufficient balance! Please top up.",
      "sms_instruction": "Send the SMS receipt to the bot.",
      "copy_text": "Copy",
      "select_stake": "Select Stake",
      "btn_play": "▶️ Play Game", "btn_balance": "💰 Balance",
      "btn_deposit": "➕ Deposit", "btn_withdraw": "💸 Withdraw",
      "menu_invite": "Invite", "menu_group": "Group", "menu_story": "Story",
      "menu_howtoplay": "How to Play", "menu_sendcredit": "Send Credit",
      "lang_display": "English",
      "select_cards": "Select Cards", "stake_label": "Stake", "btn_back": "Back",
      "btn_join": "JOIN GAME",
      "stat_derash": "DERASH",
      "stat_balls": "BALLS", "stat_players": "PLAYERS",
      "calling_number_label": "Calling Number",
      "winner_title": "WINNER", "next_round_text": "Next round in", "seconds_text": "seconds"
    }
  };

  let currentLangIndex = 0;
  const supportedLangs = ["am", "om", "ti", "en"];
  let currentLang = supportedLangs[currentLangIndex];

  function applyTranslations() {
    const dict = TRANSLATIONS[currentLang];
    document.querySelectorAll("[data-key]").forEach(element => {
      const key = element.getAttribute("data-key");
      if (dict[key]) {
        element.textContent = dict[key];
      }
    });
    const langBtnDisplay = document.getElementById("lang-name-display");
    if (langBtnDisplay) {
      langBtnDisplay.textContent = dict["lang_display"];
    }
  }

  window.cycleLanguage = function () {
    currentLangIndex = (currentLangIndex + 1) % supportedLangs.length;
    currentLang = supportedLangs[currentLangIndex];
    applyTranslations();
  };

  let balance = 0;
  let currentStake = 10;
  const maxCardsPerRound = 2;

  let timeLeft = BUYING_SECONDS;
  let nextRoundLeft = NEXT_ROUND_SECONDS;
  let soldCount = 0;
  let activePlayers = 0;
  let selectedSlots = [];
  let playerCards = [];
  let calledBalls = [];
  let masterNumbers = [];
  let hasJoinedRound = false;

  let buyingInterval = null;
  let callingInterval = null;
  let nextRoundInterval = null;

  const statusBanner = document.getElementById("status-banner");
  const gameHeaderBar = document.getElementById("game-header-bar");
  const hdrSold = document.getElementById("hdr-sold");
  const hdrTime = document.getElementById("hdr-time");
  const hdrBalance = document.getElementById("hdr-balance");

  const botInterfaceView = document.getElementById("bot-interface-view");
  const roomPopupMenu = document.getElementById("room-popup-menu");
  const depositPromptBox = document.getElementById("deposit-prompt-box");
  const botPlayBtn = document.getElementById("bot-play-btn");
  const botBalanceBtn = document.getElementById("bot-balance-btn");
  const botDepositBtn = document.getElementById("bot-deposit-btn");
  const botWithdrawBtn = document.getElementById("bot-withdraw-btn");
  const copyAccBtn = document.getElementById("copy-acc-btn");
  const copyCbeBtn = document.getElementById("copy-cbe-btn");

  const buyingView = document.getElementById("buying-view");
  const callingView = document.getElementById("calling-view");
  const selectionGrid = document.getElementById("selection-grid");
  const slot1El = document.getElementById("slot-1");
  const slot2El = document.getElementById("slot-2");
  const joinGameBtn = document.getElementById("join-game-btn");
  const backToBotBtn = document.getElementById("back-to-bot-btn");
  const activeRoomLabel = document.getElementById("active-room-label");

  const masterBoardEl = document.getElementById("master-board");
  const currentCallBallEl = document.getElementById("current-call-ball");
  const recentCallsEl = document.getElementById("recent-calls");
  const playerCardsArea = document.getElementById("player-cards-area");

  const winnerModal = document.getElementById("winner-modal");
  const winnerNameEl = document.getElementById("winner-name");
  const winnerPrizeEl = document.getElementById("winner-prize");
  const winnerCardPreviewEl = document.getElementById("winner-card-preview");
  const nextRoundTimerEl = document.getElementById("next-round-timer");

  function getMaxCardForStake(stake) {
    return stake >= 50 ? 1250 : 600;
  }

  function showStatus(msg, isSuccess) {
    if (!statusBanner) return;
    statusBanner.textContent = msg;
    statusBanner.style.backgroundColor = isSuccess ? "#10b981" : "#dc2626";
    statusBanner.classList.remove("hidden-phase");
  }

  function hideStatus() {
    if (statusBanner) statusBanner.classList.add("hidden-phase");
  }

  function getSenderUsername() {
    if (
      window.Telegram &&
      window.Telegram.WebApp &&
      window.Telegram.WebApp.initDataUnsafe &&
      window.Telegram.WebApp.initDataUnsafe.user
    ) {
      const tgUser = window.Telegram.WebApp.initDataUnsafe.user;
      if (tgUser.username) {
        return "@" + tgUser.username.trim();
      }
      if (tgUser.first_name) {
        return tgUser.first_name.trim();
      }
    }
    return typeof userName !== "undefined" && userName ? userName : "UnknownSender";
  }

  function normalizeTelegramUsername(rawUsername) {
    if (!rawUsername) return "";
    let cleaned = rawUsername.trim();
    if (!cleaned.startsWith("@")) {
      cleaned = "@" + cleaned;
    }
    return cleaned;
  }

  window.triggerMenu = function (action) {
    switch (action) {
      case 'invite':
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(WEBSITE_INVITE_URL).then(function () {
            showStatus("ሊንክ ኮፒ ተደርጓል: " + WEBSITE_INVITE_URL, true);
          }, function () {
            showStatus("የመጋበዣ ሊንክ: " + WEBSITE_INVITE_URL, true);
          });
        } else {
          showStatus("የመጋበዣ ሊንክ: " + WEBSITE_INVITE_URL, true);
        }
        break;
      case 'group':
        if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.openTelegramLink) {
          window.Telegram.WebApp.openTelegramLink(TELEGRAM_GROUP_URL);
        } else {
          window.open(TELEGRAM_GROUP_URL, "_blank");
        }
        showStatus("ወደ ግሩፕ በመሄድ ላይ...", true);
        break;
      case 'story':
        showStatus("የአሸናፊዎች ታሪክ በመጫን ላይ...", true);
        break;
      case 'howtoplay':
        showStatus("5 ቁጥሮች በአንድ መስመር (አግድም፣ ቋሚ ወይም ሰያፍ) ሲሞሉ BINGO ነው!", true);
        break;
      case 'sendcredit':
        if (balance <= 0) {
          depositPromptBox.classList.remove("hidden-phase");
          showStatus("ክሬዲት ለመላክ በቂ ባላንስ የለዎትም! እባክዎ ባላንስ ይሙሉ።", false);
          return;
        }
        const recipientInput = prompt("የተቀባይን የቴሌግራም ዩዘርኔም ያስገቡ (ለምሳሌ: @username):");
        if (!recipientInput) return;
        const recipient = normalizeTelegramUsername(recipientInput);
        const sender = getSenderUsername();

        if (recipient === "@" || recipient === "") {
          showStatus("እባክዎ ትክክለኛ የቴሌግራም ዩዘርኔም ያስገቡ።", false);
          return;
        }
        if (sender.toLowerCase() === recipient.toLowerCase()) {
          showStatus("ለራስዎ ኮይን መላክ አይችሉም።", false);
          return;
        }

        const amountStr = prompt("የሚልኩትን የኮይን መጠን ያስገቡ (ያለዎት ባላንስ: " + balance.toFixed(0) + " ETB):");
        const amount = parseFloat(amountStr);
        if (isNaN(amount) || amount <= 0) {
          showStatus("ትክክለኛ የኮይን መጠን ያስገቡ።", false);
          return;
        }
        if (amount > balance) {
          showStatus("በቂ ባላንስ የለዎትም!", false);
          return;
        }

        balance -= amount;
        updateHeaderBarUI();
        showStatus(amount.toFixed(0) + " የውስጥ ኮይን ወደ " + recipient + " ተላልፏል!", true);
        break;
      default:
        showStatus(action + " selected.", true);
    }
  };

  function updateHeaderBarUI() {
    if (hdrSold) hdrSold.textContent = soldCount;
    if (hdrTime) hdrTime.textContent = (callingView.classList.contains("hidden-phase") ? timeLeft : nextRoundLeft) + "s";
    if (hdrBalance) hdrBalance.textContent = balance.toFixed(0) + " ETB";
  }

  function updateStatsUI() {
    updateHeaderBarUI();
    const totalPool = Math.max(soldCount * currentStake, currentStake * 5);
    const derashPrize = totalPool * 0.80;

    const prizeEl = document.getElementById("prize-display");
    const ballsEl = document.getElementById("balls-count");
    const callingPlayersEl = document.getElementById("calling-players-count");

    if (prizeEl) prizeEl.textContent = derashPrize.toFixed(0) + " ETB";
    if (ballsEl) ballsEl.textContent = calledBalls.length + "/75";
    if (callingPlayersEl) callingPlayersEl.textContent = activePlayers;
  }

  function getBingoLetter(num) {
    if (num <= 15) return "B";
    if (num <= 30) return "I";
    if (num <= 45) return "N";
    if (num <= 60) return "G";
    return "O";
  }

  function hasNumber(arr, val) {
    return arr.indexOf(val) !== -1;
  }

  function showBotInterface() {
    clearInterval(buyingInterval);
    clearInterval(callingInterval);
    clearInterval(nextRoundInterval);

    botInterfaceView.classList.remove("hidden-phase");
    buyingView.classList.add("hidden-phase");
    callingView.classList.add("hidden-phase");
    winnerModal.classList.add("hidden-phase");
    roomPopupMenu.classList.add("hidden-phase");
    gameHeaderBar.classList.add("hidden-phase");
    hideStatus();
    updateHeaderBarUI();
    applyTranslations();
  }

  botPlayBtn.addEventListener("click", function () {
    hideStatus();
    depositPromptBox.classList.add("hidden-phase");
    roomPopupMenu.classList.toggle("hidden-phase");
  });

  botBalanceBtn.addEventListener("click", function () {
    showStatus("Current Balance: " + balance.toFixed(0) + " ETB", true);
  });

  botDepositBtn.addEventListener("click", function () {
    roomPopupMenu.classList.add("hidden-phase");
    depositPromptBox.classList.remove("hidden-phase");
    hideStatus();
  });

  botWithdrawBtn.addEventListener("click", function () {
    if (balance < 50) {
      showStatus("Minimum withdrawal is 50 ETB.", false);
    } else {
      showStatus("Withdrawal request submitted (" + balance.toFixed(0) + " ETB).", true);
    }
  });

  if (copyAccBtn) {
    copyAccBtn.addEventListener("click", function () {
      const accText = document.getElementById("deposit-acc-num").textContent;
      if (navigator.clipboard) navigator.clipboard.writeText(accText);
      copyAccBtn.textContent = "Copied ✓";
      setTimeout(function () { copyAccBtn.textContent = "Copy"; }, 1800);
    });
  }

  if (copyCbeBtn) {
    copyCbeBtn.addEventListener("click", function () {
      const cbeText = document.getElementById("deposit-cbe-num").textContent;
      if (navigator.clipboard) navigator.clipboard.writeText(cbeText);
      copyCbeBtn.textContent = "Copied ✓";
      setTimeout(function () { copyCbeBtn.textContent = "Copy"; }, 1800);
    });
  }

  document.querySelectorAll(".room-choice-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const chosenStake = parseInt(btn.getAttribute("data-stake"), 10);

      if (chosenStake > 10 && balance < chosenStake) {
        roomPopupMenu.classList.add("hidden-phase");
        depositPromptBox.classList.remove("hidden-phase");
        showStatus("በቂ ባላንስ የለዎትም! እባክዎ ባላንስ ይሙሉ።", false);
        return;
      }

      currentStake = chosenStake;
      roomPopupMenu.classList.add("hidden-phase");
      depositPromptBox.classList.add("hidden-phase");
      botInterfaceView.classList.add("hidden-phase");
      hideStatus();
      startBuyingPhase();
    });
  });

  backToBotBtn.addEventListener("click", function () {
    if (hasJoinedRound) {
      showStatus("Active round in progress; please wait.", false);
      return;
    }
    showBotInterface();
  });

  function generateBingoCard(cardNumber) {
    let seed = cardNumber * 9301 + 49297;
    function nextRand() {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    }
    const columns = [];
    for (let col = 0; col < 5; col++) {
      const min = col * 15 + 1;
      const range = [];
      for (let n = 0; n < 15; n++) range.push(min + n);
      for (let i = range.length - 1; i > 0; i--) {
        const j = Math.floor(nextRand() * (i + 1));
        const tmp = range[i]; range[i] = range[j]; range[j] = tmp;
      }
      columns.push(range.slice(0, 5));
    }
    const grid = [];
    for (let r = 0; r < 5; r++) {
      const rowArr = [];
      for (let c = 0; c < 5; c++) {
        rowArr.push((r === 2 && c === 2) ? 0 : columns[c][r]);
      }
      grid.push(rowArr);
    }
    return grid;
  }

  function renderSlots() {
    [slot1El, slot2El].forEach(function (el, idx) {
      const picked = selectedSlots[idx];
      if (picked) {
        el.className = "slot-box filled";
        el.innerHTML = "<strong>Card #" + picked + "</strong><br><span>Ready</span>";
      } else {
        el.className = "slot-box empty";
        el.innerHTML = "+ SLOT " + (idx + 1) + "<br>EMPTY";
      }
    });
  }

  function buildSelectionGrid() {
    selectionGrid.innerHTML = "";
    const maxCardNum = getMaxCardForStake(currentStake);
    for (let i = 1; i <= maxCardNum; i++) {
      (function (numVal) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "grid-num-btn";
        btn.textContent = String(numVal);
        btn.addEventListener("click", function () {
          if (hasJoinedRound) return;

          if (balance < currentStake) {
            showBotInterface();
            depositPromptBox.classList.remove("hidden-phase");
            showStatus("ካርድ ለመምረጥ ባላንስ የለዎትም! እባክዎ ባላንስ ይሙሉ።", false);
            return;
          }

          const existsIndex = selectedSlots.indexOf(numVal);
          if (existsIndex !== -1) {
            selectedSlots.splice(existsIndex, 1);
            btn.classList.remove("selected");
            renderSlots();
            return;
          }
          if (selectedSlots.length >= maxCardsPerRound) {
            showStatus("Maximum " + maxCardsPerRound + " cards allowed.", false);
            return;
          }
          if (balance < (selectedSlots.length + 1) * currentStake) {
            showStatus("ለተጨማሪ ካርድ በቂ ባላንስ የለዎትም!", false);
            return;
          }

          selectedSlots.push(numVal);
          btn.classList.add("selected");
          hideStatus();
          renderSlots();
        });
        selectionGrid.appendChild(btn);
      })(i);
    }
  }

  function startBuyingPhase() {
    clearInterval(buyingInterval);
    clearInterval(callingInterval);
    clearInterval(nextRoundInterval);

    if (currentStake > 10 && balance < currentStake) {
      showBotInterface();
      depositPromptBox.classList.remove("hidden-phase");
      showStatus("Top up required for next round!", false);
      return;
    }

    winnerModal.classList.add("hidden-phase");
    callingView.classList.add("hidden-phase");
    buyingView.classList.remove("hidden-phase");
    gameHeaderBar.classList.remove("hidden-phase");

    if (activeRoomLabel) {
      activeRoomLabel.textContent = (currentStake >= 50 ? "VIP " : "") + currentStake + " ETB";
    }

    timeLeft = BUYING_SECONDS;
    soldCount = Math.floor(Math.random() * 8) + 4;
    activePlayers = soldCount + Math.floor(Math.random() * 4) + 2;
    selectedSlots = [];
    playerCards = [];
    calledBalls = [];
    masterNumbers = [];
    hasJoinedRound = false;

    joinGameBtn.disabled = false;
    joinGameBtn.textContent = "JOIN GAME";
    applyTranslations();
    hideStatus();

    buildSelectionGrid();
    renderSlots();
    updateHeaderBarUI();

    buyingInterval = setInterval(function () {
      timeLeft--;
      if (Math.random() < 0.4 && soldCount < 45) { soldCount++; activePlayers++; }
      updateHeaderBarUI();
      if (timeLeft <= 0) {
        clearInterval(buyingInterval);
        startCallingPhase();
      }
    }, 1000);
  }

  joinGameBtn.addEventListener("click", function () {
    if (balance < currentStake) {
      showBotInterface();
      depositPromptBox.classList.remove("hidden-phase");
      showStatus("በቂ ባላንስ የለዎትም! እባክዎ ባላንስ ይሙሉ።", false);
      return;
    }
    if (selectedSlots.length === 0) { showStatus("Please select at least 1 card.", false); return; }
    const totalCost = selectedSlots.length * currentStake;
    if (balance < totalCost) { showStatus("Insufficient balance for selected cards.", false); return; }

    balance -= totalCost;
    soldCount += selectedSlots.length;
    activePlayers++;
    hasJoinedRound = true;
    joinGameBtn.disabled = true;
    joinGameBtn.textContent = "Registered ✓";

    playerCards = selectedSlots.map(function (num) { return { cardNumber: num, grid: generateBingoCard(num) }; });
    updateHeaderBarUI();
    showStatus(selectedSlots.length + " card(s) registered successfully!", true);
  });

  function buildMasterBoard() {
    masterBoardEl.innerHTML = "";
    masterNumbers = [];
    const headers = [
      { letter: "B", color: "#2563eb" }, { letter: "I", color: "#dc2626" },
      { letter: "N", color: "#d97706" }, { letter: "G", color: "#16a34a" }, { letter: "O", color: "#9333ea" }
    ];
    headers.forEach(function (h) {
      const hCell = document.createElement("div");
      hCell.className = "master-header-cell";
      hCell.style.backgroundColor = h.color;
      hCell.textContent = h.letter;
      masterBoardEl.appendChild(hCell);
    });

    for (let row = 1; row <= 15; row++) {
      for (let col = 0; col < 5; col++) {
        const num = col * 15 + row;
        const cell = document.createElement("div");
        cell.className = "master-cell";
        cell.id = "master-num-" + num;
        cell.textContent = num;
        masterBoardEl.appendChild(cell);
      }
    }
  }

  function updateMasterBoardVisuals() {
    const latestNum = masterNumbers[masterNumbers.length - 1];
    masterNumbers.forEach(function (num) {
      const cell = document.getElementById("master-num-" + num);
      if (cell) {
        cell.className = "master-cell " + (num === latestNum ? "current-green" : "previous-yellow");
      }
    });
  }

  function renderPlayerCardsArea() {
    playerCardsArea.innerHTML = "";
    if (!hasJoinedRound) return;

    playerCards.forEach(function (cardObj) {
      const box = document.createElement("div"); box.className = "bingo-card-box";
      const header = document.createElement("div"); header.className = "bingo-card-title";
      header.innerHTML = "<span>Card #" + cardObj.cardNumber + "</span><span>B I N G O</span>";
      box.appendChild(header);

      const gridEl = document.createElement("div"); gridEl.className = "bingo-card-grid";
      for (var r = 0; r < 5; r++) {
        for (var c = 0; c < 5; c++) {
          const val = cardObj.grid[r][c];
          const cell = document.createElement("div");
          cell.className = "card-cell " + ((val === 0 || hasNumber(masterNumbers, val)) ? "marked" : "");
          cell.id = "player-card-" + cardObj.cardNumber + "-cell-" + val;
          cell.textContent = val === 0 ? "★" : val;
          gridEl.appendChild(cell);
        }
      }
      box.appendChild(gridEl);
      playerCardsArea.appendChild(box);
    });
  }

  function updatePlayerCardsUI() {
    if (!hasJoinedRound) return;
    playerCards.forEach(function (cCard) {
      for (let r = 0; r < 5; r++) {
        for (let c = 0; c < 5; c++) {
          const val = cCard.grid[r][c];
          if (val !== 0 && hasNumber(masterNumbers, val)) {
            const el = document.getElementById("player-card-" + cCard.cardNumber + "-cell-" + val);
            if (el) el.classList.add("marked");
          }
        }
      }
    });
  }

  function updateRecentCallsUI() {
    recentCallsEl.innerHTML = "";
    calledBalls.slice(-3).reverse().forEach(function (ball) {
      const chip = document.createElement("span");
      chip.className = "recent-chip";
      chip.textContent = ball.letter + "-" + ball.num;
      recentCallsEl.appendChild(chip);
    });
  }

  function checkCardWin(grid) {
    function isMarked(r, c) { return grid[r][c] === 0 || hasNumber(masterNumbers, grid[r][c]); }
    for (let i = 0; i < 5; i++) {
      let rowWin = true, colWin = true;
      for (let j = 0; j < 5; j++) {
        if (!isMarked(i, j)) rowWin = false;
        if (!isMarked(j, i)) colWin = false;
      }
      if (rowWin || colWin) return true;
    }
    let diag1 = true, diag2 = true;
    for (let d = 0; d < 5; d++) {
      if (!isMarked(d, d)) diag1 = false;
      if (!isMarked(d, 4 - d)) diag2 = false;
    }
    return diag1 || diag2;
  }

  function startCallingPhase() {
    hideStatus();
    buyingView.classList.add("hidden-phase");
    callingView.classList.remove("hidden-phase");
    gameHeaderBar.classList.remove("hidden-phase");

    currentCallBallEl.textContent = "--";
    recentCallsEl.innerHTML = "";
    buildMasterBoard();
    renderPlayerCardsArea();
    updateStatsUI();

    const pool = Array.from({ length: 75 }, function (_, i) { return i + 1; }).sort(function () { return Math.random() - 0.5; });
    let callIndex = 0;
    const maxCalls = Math.floor(Math.random() * 12) + 28;

    callingInterval = setInterval(function () {
      if (callIndex >= pool.length || callIndex >= maxCalls) {
        clearInterval(callingInterval);
        showWinnerModal(null);
        return;
      }

      const num = pool[callIndex++];
      const letter = getBingoLetter(num);
      calledBalls.push({ letter: letter, num: num });
      masterNumbers.push(num);

      currentCallBallEl.textContent = letter + "-" + num;
      currentCallBallEl.style.backgroundColor = BALL_COLORS[callIndex % BALL_COLORS.length];

      updateMasterBoardVisuals();
      updatePlayerCardsUI();
      updateRecentCallsUI();
      updateStatsUI();

      if (hasJoinedRound && playerCards.some(function (c) { return checkCardWin(c.grid); })) {
        clearInterval(callingInterval);
        const winningCard = playerCards.find(function (c) { return checkCardWin(c.grid); });
        showWinnerModal(winningCard);
      }
    }, CALL_INTERVAL_MS);
  }

  function buildWinnerPreview(winningCard) {
    winnerCardPreviewEl.innerHTML = "";
    const gridData = winningCard ? winningCard.grid : [[4,19,36,52,68],[9,24,0,57,72],[1,12,33,48,60],[15,28,40,55,65],[5,21,39,50,70]];
    gridData.forEach(function (row) {
      row.forEach(function (val) {
        const box = document.createElement("div");
        box.className = "card-cell " + ((val === 0 || hasNumber(masterNumbers, val)) ? "marked" : "");
        box.textContent = val === 0 ? "★" : val;
        winnerCardPreviewEl.appendChild(box);
      });
    });
  }

  function showWinnerModal(winningCard) {
    updateMasterBoardVisuals();
    const sampleWinners = ["@gashew_tele", "@deresh_bingo", "@selam_winner", "@dawit_et", "@helen_fikat"];
    const chosenWinner = sampleWinners[Math.floor(Math.random() * sampleWinners.length)];
    const totalPool = Math.max(soldCount * currentStake, currentStake * 5);
    const derashPrize = totalPool * 0.80;

    if (winningCard) {
      balance += derashPrize;
      updateHeaderBarUI();
      winnerNameEl.textContent = "BINGO! You Won!";
    } else {
      winnerNameEl.textContent = chosenWinner + " won!";
    }

    winnerPrizeEl.textContent = derashPrize.toFixed(0) + " ETB";
    buildWinnerPreview(winningCard);

    winnerModal.classList.remove("hidden-phase");
    nextRoundLeft = NEXT_ROUND_SECONDS;
    if (nextRoundTimerEl) nextRoundTimerEl.textContent = nextRoundLeft;

    clearInterval(nextRoundInterval);
    nextRoundInterval = setInterval(function () {
      nextRoundLeft--;
      if (nextRoundTimerEl) nextRoundTimerEl.textContent = nextRoundLeft;
      if (nextRoundLeft <= 0) {
        clearInterval(nextRoundInterval);
        startBuyingPhase();
      }
    }, 1000);
  }

  showBotInterface();
});