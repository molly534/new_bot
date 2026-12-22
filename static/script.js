
const chatMessages = document.getElementById("chat-messages");
const userInput = document.getElementById("user-input");
const chatForm = document.getElementById("chat-form");
const sendButton = document.getElementById("send-button");
const typingIndicator = document.getElementById("typing-indicator");
const clearChatButton = document.getElementById("clear-chat");

const authSection = document.getElementById("auth-section");
const chatSection = document.getElementById("chat-section");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const authMessage = document.getElementById("auth-message");

const welcomeMessage = chatMessages.innerHTML;

let isTyping = false;
let requestId = 0;
let ws;
let accessToken = null;


// Показываем сообщение об авторизации
function showAuthMessage(text) {
    authMessage.textContent = text;
}


// Регистрация
registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const data = {
        username: document.getElementById("register-username").value.trim(),
        email: document.getElementById("register-email").value.trim(),
        password: document.getElementById("register-password").value
    };

    try {
        const response = await fetch("/auth/register", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Ошибка регистрации");
        }

        showAuthMessage("Регистрация успешна! Теперь войдите в аккаунт.");
        registerForm.reset();

    } catch (error) {
        showAuthMessage(error.message);
    }
});


// Вход
loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const username = document.getElementById("login-username").value;
    const password = document.getElementById("login-password").value;

    const formData = new URLSearchParams();
    formData.append("username", username);
    formData.append("password", password);

    try {
        const response = await fetch("/token", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Ошибка входа");
        }

        accessToken = result.access_token;

        showAuthMessage("Вход выполнен успешно!");

        authSection.hidden = true;
        chatSection.hidden = false;

        connectWebSocket();

    } catch (error) {
        showAuthMessage(error.message);
    }
});


// Подключение к чату
function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";

    ws = new WebSocket(
        `${protocol}//${window.location.host}/ws?token=${encodeURIComponent(accessToken)}`
    );

    ws.addEventListener("open", () => {
        sendButton.disabled = false;
    });

    ws.addEventListener("message", (event) => {
        const response = JSON.parse(event.data);

        if (response.id !== requestId) return;

        setTyping(false);
        addMessage(response.text, false);
        userInput.focus();
    });

    ws.addEventListener("close", () => {
        setTyping(false);
        sendButton.disabled = true;
        addMessage("Соединение с сервером прервано.", false);
    });

    ws.addEventListener("error", () => {
        setTyping(false);
        sendButton.disabled = true;
    });
}


// Добавление сообщения
function addMessage(text, isUser) {
    const message = document.createElement("div");

    message.className = `message ${
        isUser ? "user-message" : "bot-message"
    }`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = isUser ? "🙂" : "🤖";

    const messageText = document.createElement("div");
    messageText.className = "message-text";
    messageText.textContent = text;

    message.append(avatar, messageText);
    chatMessages.appendChild(message);

    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// Индикатор печати
function setTyping(value) {
    isTyping = value;

    typingIndicator.style.display = value ? "flex" : "none";

    sendButton.disabled =
        value || !ws || ws.readyState !== WebSocket.OPEN;

    userInput.disabled = value;
}


// Отправка сообщения
function handleSendMessage() {
    const text = userInput.value.trim();

    if (!text || isTyping) return;

    if (!ws || ws.readyState !== WebSocket.OPEN) {
        addMessage("Нет соединения с сервером.", false);
        return;
    }

    addMessage(text, true);

    userInput.value = "";
    requestId += 1;

    setTyping(true);

    ws.send(JSON.stringify({
        id: requestId,
        text: text
    }));
}


// Очистка истории
function clearChatHistory() {
    requestId += 1;

    chatMessages.innerHTML = welcomeMessage;

    setTyping(false);

    userInput.value = "";
    userInput.disabled = false;

    sendButton.disabled =
        !ws || ws.readyState !== WebSocket.OPEN;

    userInput.focus();
}


chatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    handleSendMessage();
});

clearChatButton.addEventListener("click", clearChatHistory);
