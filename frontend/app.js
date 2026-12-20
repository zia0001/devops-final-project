const form = document.querySelector("#task-form");
const input = document.querySelector("#task-title");
const list = document.querySelector("#tasks");
const message = document.querySelector("#message");

async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || "Request failed: " + response.status);
  }
  return response.status === 204 ? null : response.json();
}

function renderTask(task) {
  const item = document.createElement("li");
  item.className = task.done ? "task done" : "task";
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = task.done;
  checkbox.setAttribute("aria-label", "Mark " + task.title + " as done");
  checkbox.addEventListener("change", async () => {
    try {
      await api("/api/tasks/" + task.id, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ done: checkbox.checked })
      });
      await loadTasks();
    } catch (error) {
      message.textContent = error.message;
      checkbox.checked = task.done;
    }
  });
  const title = document.createElement("span");
  title.textContent = task.title;
  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "remove";
  remove.textContent = "Delete";
  remove.addEventListener("click", async () => {
    try {
      await api("/api/tasks/" + task.id, { method: "DELETE" });
      await loadTasks();
    } catch (error) {
      message.textContent = error.message;
    }
  });
  item.append(checkbox, title, remove);
  return item;
}

async function loadTasks() {
  try {
    const tasks = await api("/api/tasks");
    list.replaceChildren(...tasks.map(renderTask));
    message.textContent = tasks.length ? "" : "No tasks yet. Add one above.";
  } catch (error) {
    message.textContent = error.message;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: input.value })
    });
    input.value = "";
    await loadTasks();
  } catch (error) {
    message.textContent = error.message;
  }
});

loadTasks();
