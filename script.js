let balance = 0.00;

function deposit() {
    let amount = prompt("የሚያስገቡትን የገንዘብ መጠን ያስገቡ፡");
    if (amount && !isNaN(amount)) {
        balance += parseFloat(amount);
        document.getElementById('balance').innerText = balance.toFixed(2);
        alert(amount + " ETB ተቀማጭ ተደርጓል!");
    }
}

function withdraw() {
    let amount = prompt("የሚያወጡትን የገንዘብ መጠን ያስገቡ፡");
    if (amount && !isNaN(amount)) {
        let withdrawAmount = parseFloat(amount);
        if (withdrawAmount <= balance) {
            balance -= withdrawAmount;
            document.getElementById('balance').innerText = balance.toFixed(2);
            alert(amount + " ETB ወጥቷል!");
        } else {
            alert("በቂ ቀሪ ሂሳብ የለዎትም!");
        }
    }
}