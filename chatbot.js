
document.getElementById("toggle-btn").addEventListener("click", function () {
  const body = document.getElementById("chat-body");
  body.classList.toggle("hidden");
  this.textContent = body.classList.contains("hidden") ? "+" : "–";
});

function sendMessage() {
  const input = document.getElementById("user-input");
  const message = input.value.trim();
  if (message === "") return;

  const chatBox = document.getElementById("chat-box");

  
  const userMsg = document.createElement("div");
  userMsg.className = "user-message";
  userMsg.textContent = message;
  chatBox.appendChild(userMsg);

  
  const botMsg = document.createElement("div");
  botMsg.className = "bot-message";
  botMsg.textContent = getBotResponse(message);
  chatBox.appendChild(botMsg);

  input.value = "";
  chatBox.scrollTop = chatBox.scrollHeight;
}

function getBotResponse(msg) {
  msg = msg.toLowerCase();
  if (msg.includes("plan") || msg.includes("membership"))
    return "We offer monthly and yearly plans starting from ₹699!";
  else if (msg.includes("trainer"))
    return "Yes! We have certified personal trainers Himanshu Dahele to help you.";
  else if (msg.includes("timing") || msg.includes("open"))
    return "We're open from 6 AM to 10 AM and 5PM to 10PM every day!";
  else if (msg.includes("location"))
    return "We're located at Mahalgi Nagar Sadguru Super Shopee Central Mall.";
  else if (msg.includes("contact"))
    return "You can call us at +91-9876543210.";
  else if (msg.includes("equipments"))
    return "We have all modern equipments from powermax.";
  if (msg.includes("hello") || msg.includes("hii"))
    return "Hello there Time for a change 💪 ";
  else return "Sorry, I didn't understand that. Can you rephrase?";
}
