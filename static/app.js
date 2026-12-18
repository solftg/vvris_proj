async function jsonFetch(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({ detail: "Ошибка запроса" }));
    throw new Error(body.detail || "Ошибка запроса");
  }
  return response.status === 204 ? null : response.json();
}

const loginForm = document.querySelector("#login-form");
if (loginForm) {
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(loginForm));
    try {
      await jsonFetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      location.href = "/tickets";
    } catch (error) {
      document.querySelector("#login-error").textContent = error.message;
    }
  });
}

const ticketForm = document.querySelector("#ticket-form");
if (ticketForm) {
  ticketForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(ticketForm));
    await jsonFetch("/api/tickets", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    location.reload();
  });
}

const bulkForm = document.querySelector("#bulk-form");
if (bulkForm) {
  bulkForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const response = await jsonFetch("/api/tickets/bulk", {
      method: "POST",
      body: new FormData(bulkForm),
    });
    document.querySelector("#bulk-result").textContent =
      `Создано: ${response.created}; отклонено: ${response.rejected}`;
  });
}

const statusSelect = document.querySelector("#status-select");
if (statusSelect) {
  statusSelect.addEventListener("change", async () => {
    const ticketId = statusSelect.dataset.ticketId;
    await jsonFetch(`/api/tickets/${ticketId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: statusSelect.value }),
    });
  });
}

const commentForm = document.querySelector("#comment-form");
if (commentForm) {
  commentForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const ticketId = commentForm.dataset.ticketId;
    const data = Object.fromEntries(new FormData(commentForm));
    const comment = await jsonFetch(`/api/tickets/${ticketId}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    document.querySelector("#no-comments")?.remove();
    const article = document.createElement("article");
    const author = document.createElement("strong");
    author.textContent = comment.author_username;
    article.append(author, `: ${comment.content}`);
    document.querySelector("#comments").append(article);
    commentForm.reset();
  });
}

document.querySelector("#logout-button")?.addEventListener("click", async () => {
  await jsonFetch("/api/logout", { method: "POST" });
  location.href = "/login";
});
