document.addEventListener("DOMContentLoaded", function () {
  const ROOMS = [
    { id: "room-10", stake: 10, maxCards: 2, name: "ክፍል 10 ብር" },
    { id: "room-25", stake: 25, maxCards: 2, name: "ክፍል 25 ብር" },
    { id: "room-50", stake: 50, maxCards: 2, name: "ክፍል 50 ብር" }
  ];

  let currentRoom = ROOMS[0];
  const BUYING_SECONDS = 30;
  const NEXT_ROUND_SECONDS = 15;
  const CALL_INTERVAL_MS = 1600;

  let balance = 100.0;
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

  const soldEl = document.getElementById("sold-count");
  const playersEl = document.getElementById("players-count");
  const timerEl = document.getElementById("timer-display");
  const balanceEl = document.getElementById("balance-display");
  const stakeEl = document.getElementById("stake-display");
  const prizeEl = document.getElementById("prize-display");
  const ballsCountEl = document.getElementById("balls-count");

  const buyingView = document.getElementById("buying-view");
  const callingView = document.getElementById("calling-view");
  const selectionGrid = document.getElementById("selection-grid");
  const statusBanner = document.getElementById("status-banner");
  const slot1El = document.getElementById("slot-1");
  const slot2El = document.getElementById("slot-2");
  const joinGameBtn = document.getElementById("join-game-btn");

  const masterBoardEl = document.getElementById("master-board");
  const currentCallBallEl = document.getElementById("current-call-ball");
  const recentCallsEl = document.getElementById("recent-calls");
  const playerCardsArea = document.getElementById("player-cards-area");

  const winnerModal = document.getElementById("winner-modal");
  const winnerNameEl = document.getElementById("winner-name");
  const winnerPrizeEl = document.getElementById("winner-prize");
  const winnerCardPreviewEl = document.getElementById("winner-card-preview");
  const nextRoundTimerEl = document.getElementById("next-round-timer");

  function setupRoomSelector() {
    const topBar = document.querySelector(".top-bar");
    let existingSelector = document.getElementById("room-selector-wrap");
    if (existingSelector) existingSelector.remove();

    const wrap = document.createElement("div");
    wrap.id = "room-selector-wrap";
    wrap.className = "room-selector-wrap";
    wrap.innerHTML = '<span class="room-sel-label">ክፍል ይምረጡ:</span>';

    const btnGroup = document.createElement("div");
    btnGroup.className = "room-btn-group";

    ROOMS.forEach(room => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `room-sel-btn ${room.id === currentRoom.id ? 'active' : ''}`;
      btn.textContent = room.name;
      btn.addEventListener("click", () => {
        if (hasJoinedRound) {
          showStatus("በዚህ ዙር ተመዝግበዋል፤ ክፍል መቀየር የሚቻለው አዲሱ ዙር ሲጀምር ነው።");
          return;
        }
        if (currentRoom.id === room.id) return;
        currentRoom = room;
        setupRoomSelector();
        startBuyingPhase();
      });
      btnGroup.appendChild(btn);
    });

    wrap.appendChild(btnGroup);
    topBar.insertAdjacentElement("beforebegin", wrap);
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

  function showStatus(msg) {
    statusBanner.textContent = msg;
    statusBanner.classList.remove("hidden");
  }

  function hideStatus() {
    statusBanner.classList.add("hidden");
  }

  function updateTopStats() {
    document.getElementById("room-name").textContent = currentRoom.stake + " ብር";
    soldEl.textContent = String(soldCount);
    if (playersEl) {
      playersEl.textContent = String(activePlayers);
    }
    timerEl.textContent = String(timeLeft) + "s";
    balanceEl.textContent = balance.toFixed(2) + " ETB";
    stakeEl.textContent = String(currentRoom.stake) + " ETB";
    const totalPool = Math.max(soldCount * currentRoom.stake, currentRoom.stake * 4);
    const rawPrize = Math.floor(totalPool * 0.8);
    const platformFee = Math.floor(rawPrize * 0.2);
    const finalPrize = rawPrize - platformFee;
    prizeEl.textContent = String(finalPrize) + " ETB";
    ballsCountEl.textContent = String(calledBalls.length) + "/75";
  }

  function generateBingoCard(cardNumber) {
    var seed = cardNumber * 9301 + 49297;
    function nextRand() {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    }

    var columns = [];
    for (var col = 0; col < 5; col++) {
      var min = col * 15 + 1;
      var range = [];
      for (var n = 0; n < 15; n++) {
        range.push(min + n);
      }
      for (var i = range.length - 1; i > 0; i--) {
        var j = Math.floor(nextRand() * (i + 1));
        var tmp = range[i];
        range[i] = range[j];
        range[j] = tmp;
      }
      columns.push(range.slice(0, 5));
    }

    var grid = [];
    for (var r = 0; r < 5; r++) {
      var rowArr = [];
      for (var c = 0; c < 5; c++) {
        if (r === 2 && c === 2) {
          rowArr.push(0);
        } else {
          rowArr.push(columns[c][r]);
        }
      }
      grid.push(rowArr);
    }
    return grid;
  }

  function renderSlots() {
    const maxSlots = currentRoom.maxCards;
    slot1El.parentElement.style.gridTemplateColumns = maxSlots === 1 ? "1fr" : "1fr 1fr";
    if (maxSlots === 1) slot2El.style.display = "none";
    else slot2El.style.display = "flex";

    var slotEls = [slot1El, slot2El].slice(0, maxSlots);
    for (var idx = 0; idx < slotEls.length; idx++) {
      var el = slotEls[idx];
      var picked = selectedSlots[idx];
      el.innerHTML = "";
      if (picked) {
        el.classList.remove("empty");
        el.classList.add("filled");
        el.innerHTML =
          '<div class="slot-selected"><strong>ካርድ #' +
          String(picked) +
          "</strong><span>ዝግጁ</span></div>";
      } else {
        el.classList.remove("filled");
        el.classList.add("empty");
        el.innerHTML = "<span>+ SLOT " + String(idx + 1) + " EMPTY</span>";
      }
    }
  }

  function buildSelectionGrid() {
    selectionGrid.innerHTML = "";
    for (var i = 1; i <= 75; i++) {
      (function (numVal) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "grid-num-btn";
        btn.textContent = String(numVal);

        btn.addEventListener("click", function () {
          if (hasJoinedRound) {
            showStatus("በዚህ ዙር አስቀድመው ተመዝግበዋል!");
            return;
          }
          var existsIndex = selectedSlots.indexOf(numVal);
          if (existsIndex !== -1) {
            selectedSlots.splice(existsIndex, 1);
            btn.classList.remove("selected");
            hideStatus();
            renderSlots();
            return;
          }

          if (selectedSlots.length >= currentRoom.maxCards) {
            showStatus(
              "በዚህ ክፍል ውስጥ እስከ " + String(currentRoom.maxCards) + " ካርድ ብቻ መምረጥ ይችላሉ።"
            );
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

  function buildMasterBoard() {
    masterBoardEl.innerHTML = "";
    masterNumbers = [];

    var cellsByRow = [];
    for (var r = 0; r < 15; r++) {
      cellsByRow.push([]);
    }

    for (var col = 0; col < 5; col++) {
      for (var row = 0; row < 15; row++) {
        cellsByRow[row][col] = col * 15 + row + 1;
      }
    }

    for (var rowIdx = 0; rowIdx < 15; rowIdx++) {
      for (var colIdx = 0; colIdx < 5; colIdx++) {
        var cellNum = cellsByRow[rowIdx][colIdx];
        var cell = document.createElement("div");
        cell.className = "master-cell";
        cell.id = "master-num-" + String(cellNum);
        cell.textContent = String(cellNum);
        masterBoardEl.appendChild(cell);
      }
    }
  }

  function renderPlayerCards() {
    playerCardsArea.innerHTML = "";
    if (!hasJoinedRound || playerCards.length === 0) {
      return;
    }

    for (var idx = 0; idx < playerCards.length; idx++) {
      var cardObj = playerCards[idx];
      var box = document.createElement("div");
      box.className = "bingo-card-box";

      var header = document.createElement("div");
      header.className = "bingo-card-title";
      header.innerHTML =
        "<span>የእርስዎ ካርድ #" +
        String(cardObj.cardNumber) +
        "</span><span>B I N G O</span>";
      box.appendChild(header);

      var gridEl = document.createElement("div");
      gridEl.className = "bingo-card-grid";

      for (var r = 0; r < 5; r++) {
        for (var c = 0; c < 5; c++) {
          var val = cardObj.grid[r][c];
          var cell = document.createElement("div");
          cell.className = "card-cell";
          cell.id = "player-card-" + cardObj.cardNumber + "-cell-" + val;

          if (val === 0) {
            cell.classList.add("free", "marked");
            cell.textContent = "FREE";
          } else {
            cell.textContent = String(val);
          }
          gridEl.appendChild(cell);
        }
      }

      box.appendChild(gridEl);
      playerCardsArea.appendChild(box);
    }
  }

  function checkCardWin(grid) {
    function isMarked(r, c) {
      var v = grid[r][c];
      return v === 0 || hasNumber(masterNumbers, v);
    }

    for (var i = 0; i < 5; i++) {
      var rowWin = true;
      var colWin = true;
      for (var j = 0; j < 5; j++) {
        if (!isMarked(i, j)) rowWin = false;
        if (!isMarked(j, i)) colWin = false;
      }
      if (rowWin || colWin) return true;
    }

    var diag1 = true;
    var diag2 = true;
    for (var d = 0; d < 5; d++) {
      if (!isMarked(d, d)) diag1 = false;
      if (!isMarked(d, 4 - d)) diag2 = false;
    }
    return diag1 || diag2;
  }

  function startBuyingPhase() {
    clearInterval(buyingInterval);
    clearInterval(callingInterval);
    clearInterval(nextRoundInterval);

    winnerModal.classList.add("hidden");
    callingView.classList.add("hidden");
    buyingView.classList.remove("hidden");

    timeLeft = BUYING_SECONDS;
    soldCount = Math.floor(Math.random() * 8) + 2;
    activePlayers = soldCount + Math.floor(Math.random() * 5) + 3;
    selectedSlots = [];
    playerCards = [];
    calledBalls = [];
    masterNumbers = [];
    hasJoinedRound = false;
    joinGameBtn.disabled = false;
    joinGameBtn.textContent = "ጨዋታ ይግቡ (JOIN)";
    hideStatus();

    setupRoomSelector();
    buildSelectionGrid();
    renderSlots();
    updateTopStats();

    buyingInterval = setInterval(function () {
      timeLeft--;
      if (Math.random() < 0.35 && soldCount < 45) {
        soldCount++;
        activePlayers++;
      }
      updateTopStats();

      if (timeLeft <= 0) {
        clearInterval(buyingInterval);
        startCallingPhase();
      }
    }, 1000);
  }

  joinGameBtn.addEventListener("click", function () {
    if (hasJoinedRound) {
      return;
    }
    if (selectedSlots.length === 0) {
      showStatus("እባክዎ መጀመሪያ ቢያንስ አንድ ካርድ ይምረጡ።");
      return;
    }

    var totalCost = selectedSlots.length * currentRoom.stake;
    if (balance < totalCost) {
      showStatus("በቂ ባላንስ የለዎትም። የሚያስፈልገው: " + String(totalCost) + " ETB");
      return;
    }

    balance -= totalCost;
    soldCount += selectedSlots.length;
    activePlayers++;
    hasJoinedRound = true;
    joinGameBtn.disabled = true;
    joinGameBtn.textContent = "ተመዝግበዋል ✓";

    playerCards = [];
    for (var i = 0; i < selectedSlots.length; i++) {
      var cNum = selectedSlots[i];
      playerCards.push({
        cardNumber: cNum,
        grid: generateBingoCard(cNum)
      });
    }

    updateTopStats();
    showStatus(
      String(selectedSlots.length) + " ካርድ በስኬት ተመዝግቧል! ቆጠራው ሲያልቅ ጨዋታው ይጀምራል።"
    );
  });

  function updateMasterBoardVisuals() {
    var allCells = masterBoardEl.querySelectorAll(".master-cell");
    for (var i = 0; i < allCells.length; i++) {
      var cCell = allCells[i];
      var numVal = parseInt(cCell.textContent, 10);
      cCell.className = "master-cell";

      if (hasNumber(masterNumbers, numVal)) {
        if (numVal === masterNumbers[masterNumbers.length - 1]) {
          cCell.classList.add("current-green");
        } else {
          cCell.classList.add("previous-yellow");
        }
      }
    }
  }

  function updatePlayerCardVisuals(numVal) {
    if (!hasJoinedRound) return;
    for (var idx = 0; idx < playerCards.length; idx++) {
      var cCard = playerCards[idx];
      var cellEl = document.getElementById("player-card-" + cCard.cardNumber + "-cell-" + numVal);
      if (cellEl) {
        cellEl.classList.add("marked");
      }
    }
  }

  function updateRecentCallsUI() {
    recentCallsEl.innerHTML = "";
    var startIdx = Math.max(0, calledBalls.length - 5);
    var endIdx = Math.max(0, calledBalls.length - 1);
    var recent = calledBalls.slice(startIdx, endIdx).reverse();

    for (var i = 0; i < recent.length; i++) {
      var ball = recent[i];
      var chip = document.createElement("span");
      chip.className = "recent-chip letter-" + ball.letter.toLowerCase();
      chip.textContent = ball.letter + "-" + String(ball.num);
      recentCallsEl.appendChild(chip);
    }
  }

  function startCallingPhase() {
    buyingView.classList.add("hidden");
    callingView.classList.remove("hidden");
    buildMasterBoard();
    renderPlayerCards();

    currentCallBallEl.textContent = "--";
    currentCallBallEl.className = "current-call-ball";
    recentCallsEl.innerHTML = "";

    var pool = [];
    for (var n = 1; n <= 75; n++) {
      pool.push(n);
    }

    for (var i = pool.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var temp = pool[i];
      pool[i] = pool[j];
      pool[j] = temp;
    }

    var callIndex = 0;
    var maxCallsBeforeBotWin = Math.floor(Math.random() * 14) + 28;

    callingInterval = setInterval(function () {
      if (callIndex >= pool.length || callIndex >= maxCallsBeforeBotWin) {
        clearInterval(callingInterval);
        showWinnerModal(null);
        return;
      }

      var num = pool[callIndex];
      var letter = getBingoLetter(num);
      callIndex++;

      calledBalls.push({ letter: letter, num: num });
      masterNumbers.push(num);
      updateTopStats();

      currentCallBallEl.textContent = letter + "-" + String(num);
      currentCallBallEl.className =
        "current-call-ball letter-" + letter.toLowerCase();

      updateMasterBoardVisuals();
      updatePlayerCardVisuals(num);
      updateRecentCallsUI();

      if (hasJoinedRound) {
        for (var cIdx = 0; cIdx < playerCards.length; cIdx++) {
          if (checkCardWin(playerCards[cIdx].grid)) {
            clearInterval(callingInterval);
            showWinnerModal(playerCards[cIdx]);
            return;
          }
        }
      }
    }, CALL_INTERVAL_MS);
  }

  function buildWinnerPreview(winningCard) {
    winnerCardPreviewEl.innerHTML = "";
    if (winningCard) {
      for (var r = 0; r < 5; r++) {
        for (var c = 0; c < 5; c++) {
          var val = winningCard.grid[r][c];
          var box = document.createElement("div");
          box.className = "preview-cell";
          if (val === 0) {
            box.classList.add("matched");
            box.textContent = "FREE";
          } else {
            if (hasNumber(masterNumbers, val)) {
              box.classList.add("matched");
            }
            box.textContent = String(val);
          }
          winnerCardPreviewEl.appendChild(box);
        }
      }
      return;
    }

    var sampleNums = [4, 19, 36, 52, 68, 9, 24, 0, 57, 72];
    for (var idx = 0; idx < sampleNums.length; idx++) {
      var n = sampleNums[idx];
      var sBox = document.createElement("div");
      sBox.className = "preview-cell";
      if (n === 0 || hasNumber(masterNumbers, n) || idx % 2 === 0) {
        sBox.classList.add("matched");
      }
      sBox.textContent = n === 0 ? "FREE" : String(n);
      winnerCardPreviewEl.appendChild(sBox);
    }
  }

  function showWinnerModal(winningCard) {
    updateMasterBoardVisuals();
    var sampleWinners = ["@gashew_tele", "@deresh_bingo", "@selam_winner", "@dawit_et", "@helen_fikat"];
    var chosenWinner =
      sampleWinners[Math.floor(Math.random() * sampleWinners.length)];
    var totalPool = Math.max(soldCount * currentRoom.stake, currentRoom.stake * 4);
    var rawPrize = Math.floor(totalPool * 0.8);
    var platformFee = Math.floor(rawPrize * 0.2);
    var finalPrize = rawPrize - platformFee;

    if (winningCard) {
      balance += finalPrize;
      winnerNameEl.textContent =
        "BINGO! አሸንፈዋል: @Fikat_User (ካርድ #" + String(winningCard.cardNumber) + ")";
    } else {
      winnerNameEl.textContent = chosenWinner + " አሸንፏል!";
    }

    winnerPrizeEl.textContent = String(finalPrize) + " ETB";
    buildWinnerPreview(winningCard);
    updateTopStats();

    winnerModal.classList.remove("hidden");
    nextRoundLeft = NEXT_ROUND_SECONDS;
    nextRoundTimerEl.textContent = String(nextRoundLeft) + "s";

    clearInterval(nextRoundInterval);
    nextRoundInterval = setInterval(function () {
      nextRoundLeft--;
      nextRoundTimerEl.textContent = String(nextRoundLeft) + "s";
      if (nextRoundLeft <= 0) {
        clearInterval(nextRoundInterval);
        startBuyingPhase();
      }
    }, 1000);
  }

  startBuyingPhase();
});