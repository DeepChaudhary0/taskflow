/* ==========================================================================
   TaskFlow Frontend Application Logic
   Vanilla JavaScript — talks to the FastAPI backend via the Fetch API.
   Author: Deep Chaudhary (c) 2026. All Rights Reserved.
   ========================================================================== */

const API_BASE_URL = "http://127.0.0.1:8000";
const TASKS_CACHE_KEY = "taskflow_tasks_cache";

/* --------------------------------------------------------------------------
   State
   -------------------------------------------------------------------------- */
let currentProjects = [];
let currentTasks = [];
let currentSort = "default";
let activeSearch = null; // { title, algo }
let editingTaskId = null;
let deletingTaskId = null;

/* --------------------------------------------------------------------------
   DOM references
   -------------------------------------------------------------------------- */
const el = (id) => document.getElementById(id);

const backendStatusPill = el("backend-status-pill");
const backendStatusText = el("backend-status-text");

const statTotalTasks = el("stat-total-tasks");
const statHighPriority = el("stat-high-priority");
const statMediumPriority = el("stat-medium-priority");
const statLowPriority = el("stat-low-priority");

const addTaskForm = el("add-task-form");
const taskTitleInput = el("task-title");
const taskPriorityInput = el("task-priority");
const taskDueDateInput = el("task-due-date");
const taskProjectInput = el("task-project");
const titleError = el("title-error");
const addTaskBtn = el("add-task-btn");

const quickAddForm = el("quick-add-form");
const quickTaskDesc = el("quick-task-desc");
const quickTaskProject = el("quick-task-project");
const quickError = el("quick-error");
const quickAddBtn = el("quick-add-btn");

const searchForm = el("search-form");
const searchInput = el("search-input");
const searchAlgo = el("search-algo");
const clearSearchBtn = el("clear-search-btn");
const activeFilterBar = el("active-filter-bar");
const activeFilterText = el("active-filter-text");
const resetFilterBtn = el("reset-filter-btn");

const sortSelect = el("sort-select");

const loadingState = el("loading-state");
const taskListEl = el("task-list");
const emptyState = el("empty-state");
const taskCountBadge = el("task-count-badge");

const editModal = el("edit-modal");
const editTaskForm = el("edit-task-form");
const editTaskId = el("edit-task-id");
const editTaskTitle = el("edit-task-title");
const editTaskPriority = el("edit-task-priority");
const editTaskDueDate = el("edit-task-due-date");
const editTaskProject = el("edit-task-project");
const editTitleError = el("edit-title-error");
const closeModalBtn = el("close-modal-btn");
const cancelEditBtn = el("cancel-edit-btn");

const deleteModal = el("delete-modal");
const deleteTaskPreview = el("delete-task-preview");
const closeDeleteModalBtn = el("close-delete-modal-btn");
const cancelDeleteBtn = el("cancel-delete-btn");
const confirmDeleteBtn = el("confirm-delete-btn");

const notificationContainer = el("notification-container");

/* --------------------------------------------------------------------------
   Toast notifications
   -------------------------------------------------------------------------- */
function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;

  const icon = document.createElement("span");
  icon.className = "toast-icon";
  icon.textContent = type === "success" ? "✅" : type === "error" ? "⚠️" : "ℹ️";

  const text = document.createElement("span");
  text.className = "toast-message";
  text.textContent = message;

  toast.appendChild(icon);
  toast.appendChild(text);
  notificationContainer.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateY(-8px) scale(0.98)";
    setTimeout(() => toast.remove(), 200);
  }, 3500);
}

/* --------------------------------------------------------------------------
   Backend connection status
   -------------------------------------------------------------------------- */
async function checkBackendStatus() {
  try {
    const res = await fetch(`${API_BASE_URL}/projects`);
    if (!res.ok) throw new Error("Backend responded with an error");
    backendStatusPill.classList.remove("status-offline");
    backendStatusText.textContent = "Backend: Connected";
    return true;
  } catch (err) {
    backendStatusPill.classList.add("status-offline");
    backendStatusText.textContent = "Backend: Disconnected";
    return false;
  }
}

/* --------------------------------------------------------------------------
   localStorage task-list cache — lets the page render something immediately
   on load instead of a blank list while the real backend fetch is in flight.
   -------------------------------------------------------------------------- */
function cacheTasks(tasks) {
  try {
    localStorage.setItem(TASKS_CACHE_KEY, JSON.stringify(tasks));
  } catch (e) {
    // Private-mode/quota errors are non-fatal — caching is a convenience only.
  }
}

function loadCachedTasks() {
  try {
    const raw = localStorage.getItem(TASKS_CACHE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch (e) {
    return [];
  }
}

/* --------------------------------------------------------------------------
   Fetch helper — surfaces FastAPI's `detail` field on errors
   -------------------------------------------------------------------------- */
async function apiRequest(path, options = {}) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  let body = null;
  const text = await res.text();
  if (text) {
    try {
      body = JSON.parse(text);
    } catch (e) {
      body = null;
    }
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    if (body && body.detail) {
      if (Array.isArray(body.detail)) {
        message = body.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
      } else {
        message = body.detail;
      }
    }
    const error = new Error(message);
    error.status = res.status;
    error.body = body;
    throw error;
  }

  return body;
}

/* --------------------------------------------------------------------------
   Projects
   -------------------------------------------------------------------------- */
async function loadProjects() {
  try {
    const projects = await apiRequest("/projects");
    currentProjects = Array.isArray(projects) ? projects : [];
    populateProjectDropdowns();
  } catch (err) {
    showToast(`Could not load projects: ${err.message}`, "error");
  }
}

function populateProjectDropdowns() {
  const dropdowns = [taskProjectInput, quickTaskProject, editTaskProject];
  dropdowns.forEach((select) => {
    if (!select) return;
    const previousValue = select.value;
    // Remove all but the first ("Default Project") placeholder option.
    while (select.options.length > 1) {
      select.remove(1);
    }
    currentProjects.forEach((project) => {
      const option = document.createElement("option");
      option.value = String(project.id);
      option.textContent = project.name;
      select.appendChild(option);
    });
    // Default placeholder resolves to the first real project so a valid
    // project_id is always submitted even if the user never touches the select.
    if (select.options.length > 0 && currentProjects.length > 0) {
      select.options[0].value = String(currentProjects[0].id);
    }
    if (previousValue && [...select.options].some((o) => o.value === previousValue)) {
      select.value = previousValue;
    }
  });
}

/* --------------------------------------------------------------------------
   Statistics
   -------------------------------------------------------------------------- */
async function loadStats() {
  try {
    const stats = await apiRequest("/projects/stats");
    statTotalTasks.textContent = stats.total_tasks ?? 0;
    statHighPriority.textContent = stats.high_priority ?? 0;
    statMediumPriority.textContent = stats.medium_priority ?? 0;
    statLowPriority.textContent = stats.low_priority ?? 0;
  } catch (err) {
    showToast(`Could not load statistics: ${err.message}`, "error");
  }
}

/* --------------------------------------------------------------------------
   Tasks — load, render
   -------------------------------------------------------------------------- */
async function loadTasks() {
  loadingState.style.display = "flex";
  taskListEl.innerHTML = "";
  emptyState.style.display = "none";

  try {
    let tasks;
    if (activeSearch) {
      const params = new URLSearchParams({
        title: activeSearch.title,
        algo: activeSearch.algo,
      });
      try {
        const result = await apiRequest(`/tasks/search?${params.toString()}`);
        tasks = Array.isArray(result) ? result : [result];
      } catch (err) {
        if (err.status === 404) {
          tasks = [];
        } else {
          throw err;
        }
      }
    } else {
      const params = new URLSearchParams();
      if (currentSort === "priority") params.set("sort", "priority");
      const qs = params.toString();
      tasks = await apiRequest(`/tasks${qs ? `?${qs}` : ""}`);
    }

    currentTasks = Array.isArray(tasks) ? tasks : [];
    renderTasks();
    // Cache the unfiltered task list only — a search result isn't "the task
    // list", it's a filtered view of it, so it shouldn't overwrite the cache.
    if (!activeSearch) cacheTasks(currentTasks);
  } catch (err) {
    showToast(`Could not load tasks: ${err.message}`, "error");
    currentTasks = [];
    renderTasks();
  } finally {
    loadingState.style.display = "none";
  }
}

function projectNameFor(task) {
  if (task.project_name) return task.project_name;
  const project = currentProjects.find((p) => p.id === task.project_id);
  return project ? project.name : "Unassigned";
}

function renderTasks() {
  taskListEl.innerHTML = "";
  taskCountBadge.textContent = `${currentTasks.length} task${currentTasks.length === 1 ? "" : "s"}`;

  if (currentTasks.length === 0) {
    emptyState.style.display = "block";
    return;
  }
  emptyState.style.display = "none";

  currentTasks.forEach((task) => {
    taskListEl.appendChild(buildTaskCard(task));
  });
}

function buildTaskCard(task) {
  const card = document.createElement("div");
  card.className = "task-card";
  card.setAttribute("role", "listitem");

  const mainContent = document.createElement("div");
  mainContent.className = "task-main-content";

  const header = document.createElement("div");
  header.className = "task-card-header";

  const title = document.createElement("span");
  title.className = "task-title";
  title.textContent = task.title;

  const badge = document.createElement("span");
  badge.className = `priority-badge priority-${task.priority}`;
  badge.textContent = task.priority;

  header.appendChild(title);
  header.appendChild(badge);

  const metaRow = document.createElement("div");
  metaRow.className = "task-meta-row";

  const dueItem = document.createElement("span");
  dueItem.className = "task-meta-item";
  const dueIcon = document.createElement("span");
  dueIcon.className = "meta-icon";
  dueIcon.textContent = "📅";
  const dueText = document.createTextNode(` ${task.due_date ? task.due_date : "No due date"}`);
  dueItem.appendChild(dueIcon);
  dueItem.appendChild(dueText);
  metaRow.appendChild(dueItem);

  const projectTag = document.createElement("span");
  projectTag.className = "project-tag";
  projectTag.textContent = projectNameFor(task);
  metaRow.appendChild(projectTag);

  mainContent.appendChild(header);
  mainContent.appendChild(metaRow);

  const actions = document.createElement("div");
  actions.className = "task-actions";

  const editBtn = document.createElement("button");
  editBtn.type = "button";
  editBtn.className = "btn btn-outline btn-sm";
  editBtn.textContent = "Edit";
  editBtn.addEventListener("click", () => openEditModal(task));

  const deleteBtn = document.createElement("button");
  deleteBtn.type = "button";
  deleteBtn.className = "btn btn-danger btn-sm";
  deleteBtn.textContent = "Delete";
  deleteBtn.addEventListener("click", () => openDeleteModal(task));

  actions.appendChild(editBtn);
  actions.appendChild(deleteBtn);

  card.appendChild(mainContent);
  card.appendChild(actions);
  return card;
}

/* --------------------------------------------------------------------------
   Add Task
   -------------------------------------------------------------------------- */
taskTitleInput.addEventListener("input", () => {
  if (taskTitleInput.value.trim()) {
    titleError.style.display = "none";
    taskTitleInput.classList.remove("input-error");
  }
});

addTaskForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  titleError.style.display = "none";
  taskTitleInput.classList.remove("input-error");

  const title = taskTitleInput.value;
  if (!title || !title.trim()) {
    titleError.textContent = "Task title cannot be empty.";
    titleError.style.display = "block";
    taskTitleInput.classList.add("input-error");
    return;
  }

  setButtonLoading(addTaskBtn, true);
  try {
    await apiRequest("/tasks", {
      method: "POST",
      body: JSON.stringify({
        title,
        priority: taskPriorityInput.value,
        due_date: taskDueDateInput.value ? taskDueDateInput.value.trim() : null,
        project_id: Number(taskProjectInput.value),
      }),
    });
    addTaskForm.reset();
    showToast("Task created successfully.", "success");
    await refreshAll();
  } catch (err) {
    if (err.status === 422) {
      titleError.textContent = err.message;
      titleError.style.display = "block";
      taskTitleInput.classList.add("input-error");
    } else {
      showToast(`Could not create task: ${err.message}`, "error");
    }
  } finally {
    setButtonLoading(addTaskBtn, false);
  }
});

/* --------------------------------------------------------------------------
   AI Quick Add
   -------------------------------------------------------------------------- */
quickAddForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  quickError.style.display = "none";

  const description = quickTaskDesc.value;
  if (!description || !description.trim()) {
    quickError.textContent = "Please describe the task.";
    quickError.style.display = "block";
    return;
  }

  setButtonLoading(quickAddBtn, true);
  try {
    await apiRequest("/tasks/quick-add", {
      method: "POST",
      body: JSON.stringify({
        description,
        project_id: Number(quickTaskProject.value),
      }),
    });
    quickAddForm.reset();
    showToast("Task added via AI Quick Add.", "success");
    await refreshAll();
  } catch (err) {
    quickError.textContent = err.message;
    quickError.style.display = "block";
  } finally {
    setButtonLoading(quickAddBtn, false);
  }
});

/* --------------------------------------------------------------------------
   Search
   -------------------------------------------------------------------------- */
searchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const title = searchInput.value.trim();
  if (!title) {
    showToast("Enter a task title to search.", "info");
    return;
  }
  activeSearch = { title, algo: searchAlgo.value };
  activeFilterBar.style.display = "flex";
  activeFilterText.textContent = `Searching for "${title}" (${searchAlgo.value} search)`;
  clearSearchBtn.style.display = "inline-flex";
  await loadTasks();
});

function clearSearch() {
  activeSearch = null;
  searchInput.value = "";
  activeFilterBar.style.display = "none";
  clearSearchBtn.style.display = "none";
  loadTasks();
}

clearSearchBtn.addEventListener("click", clearSearch);
resetFilterBtn.addEventListener("click", clearSearch);

/* --------------------------------------------------------------------------
   Sort
   -------------------------------------------------------------------------- */
sortSelect.addEventListener("change", () => {
  currentSort = sortSelect.value;
  loadTasks();
});

/* --------------------------------------------------------------------------
   Edit modal
   -------------------------------------------------------------------------- */
function openEditModal(task) {
  editingTaskId = task.id;
  editTaskId.value = task.id;
  editTaskTitle.value = task.title;
  editTaskPriority.value = task.priority;
  editTaskDueDate.value = task.due_date || "";
  editTaskProject.value = String(task.project_id);
  editTitleError.style.display = "none";
  editTaskTitle.classList.remove("input-error");
  editModal.classList.add("modal-open");
  editModal.setAttribute("aria-hidden", "false");
}

function closeEditModal() {
  editModal.classList.remove("modal-open");
  editModal.setAttribute("aria-hidden", "true");
  editingTaskId = null;
}

closeModalBtn.addEventListener("click", closeEditModal);
cancelEditBtn.addEventListener("click", closeEditModal);
editModal.addEventListener("click", (event) => {
  if (event.target === editModal) closeEditModal();
});

editTaskTitle.addEventListener("input", () => {
  if (editTaskTitle.value.trim()) {
    editTitleError.style.display = "none";
    editTaskTitle.classList.remove("input-error");
  }
});

editTaskForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  editTitleError.style.display = "none";
  editTaskTitle.classList.remove("input-error");

  const title = editTaskTitle.value;
  if (!title || !title.trim()) {
    editTitleError.textContent = "Task title cannot be empty.";
    editTitleError.style.display = "block";
    editTaskTitle.classList.add("input-error");
    return;
  }

  const saveBtn = el("save-edit-btn");
  setButtonLoading(saveBtn, true);
  try {
    await apiRequest(`/tasks/${editingTaskId}`, {
      method: "PUT",
      body: JSON.stringify({
        title,
        priority: editTaskPriority.value,
        due_date: editTaskDueDate.value ? editTaskDueDate.value.trim() : null,
        project_id: Number(editTaskProject.value),
      }),
    });
    showToast("Task updated.", "success");
    closeEditModal();
    await refreshAll();
  } catch (err) {
    if (err.status === 422) {
      editTitleError.textContent = err.message;
      editTitleError.style.display = "block";
      editTaskTitle.classList.add("input-error");
    } else {
      showToast(`Could not update task: ${err.message}`, "error");
    }
  } finally {
    setButtonLoading(saveBtn, false);
  }
});

/* --------------------------------------------------------------------------
   Delete modal
   -------------------------------------------------------------------------- */
function openDeleteModal(task) {
  deletingTaskId = task.id;
  deleteTaskPreview.textContent = task.title;
  deleteModal.classList.add("modal-open");
  deleteModal.setAttribute("aria-hidden", "false");
}

function closeDeleteModal() {
  deleteModal.classList.remove("modal-open");
  deleteModal.setAttribute("aria-hidden", "true");
  deletingTaskId = null;
}

closeDeleteModalBtn.addEventListener("click", closeDeleteModal);
cancelDeleteBtn.addEventListener("click", closeDeleteModal);
deleteModal.addEventListener("click", (event) => {
  if (event.target === deleteModal) closeDeleteModal();
});

confirmDeleteBtn.addEventListener("click", async () => {
  if (!deletingTaskId) return;
  setButtonLoading(confirmDeleteBtn, true);
  try {
    await apiRequest(`/tasks/${deletingTaskId}`, { method: "DELETE" });
    showToast("Task deleted.", "success");
    closeDeleteModal();
    await refreshAll();
  } catch (err) {
    showToast(`Could not delete task: ${err.message}`, "error");
  } finally {
    setButtonLoading(confirmDeleteBtn, false);
  }
});

/* --------------------------------------------------------------------------
   Utilities
   -------------------------------------------------------------------------- */
function setButtonLoading(button, isLoading) {
  const spinner = button.querySelector(".btn-spinner");
  const text = button.querySelector(".btn-text");
  button.disabled = isLoading;
  if (spinner) spinner.style.display = isLoading ? "inline-block" : "none";
  if (text) text.style.opacity = isLoading ? "0.7" : "1";
}

async function refreshAll() {
  await Promise.all([loadTasks(), loadStats(), loadProjects()]);
}

/* --------------------------------------------------------------------------
   Init
   -------------------------------------------------------------------------- */
(async function init() {
  // Render the cached copy immediately so the page never shows a blank list
  // while the real backend request (below) is still in flight.
  const cached = loadCachedTasks();
  if (cached.length > 0) {
    currentTasks = cached;
    renderTasks();
  }

  await checkBackendStatus();
  await loadProjects();
  await refreshAll();
})();
