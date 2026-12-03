"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import TaskForm from "../../components/TaskForm";
import TaskItem from "../../components/TaskItem";
import { api } from "../../lib/api";
import { clearSession, getToken, getUser } from "../../lib/auth";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "pending", label: "Pending" },
  { key: "completed", label: "Completed" },
];

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  // Send the user back to /login whenever the token is missing or rejected.
  const requireLogin = useCallback(() => {
    clearSession();
    router.replace("/login");
  }, [router]);

  function flash(text) {
    setMessage(text);
    setTimeout(() => setMessage(""), 2500);
  }

  const loadTasks = useCallback(
    async (status) => {
      setLoading(true);
      setError("");
      try {
        const data = await api.listTasks(status);
        setTasks(data.results);
      } catch (err) {
        if (err.status === 401) {
          requireLogin();
          return;
        }
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [requireLogin]
  );

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    setUser(getUser());
    loadTasks(filter);
  }, [filter, loadTasks, router]);

  async function handleCreate(task) {
    try {
      await api.createTask(task);
      flash("Task added.");
      await loadTasks(filter);
      return true;
    } catch (err) {
      if (err.status === 401) return requireLogin();
      setError(err.message);
      return false;
    }
  }

  async function handleUpdate(id, changes) {
    try {
      await api.updateTask(id, changes);
      await loadTasks(filter);
      return true;
    } catch (err) {
      if (err.status === 401) return requireLogin();
      setError(err.message);
      return false;
    }
  }

  function handleToggle(task) {
    return handleUpdate(task.id, {
      status: task.status === "completed" ? "pending" : "completed",
    });
  }

  async function handleDelete(id) {
    try {
      await api.deleteTask(id);
      flash("Task deleted.");
      await loadTasks(filter);
    } catch (err) {
      if (err.status === 401) return requireLogin();
      setError(err.message);
    }
  }

  async function handleLogout() {
    try {
      await api.logout();
    } catch {
      // Even if the call fails we still drop the token on this device.
    }
    clearSession();
    router.replace("/login");
  }

  const pendingCount = tasks.filter((t) => t.status === "pending").length;

  return (
    <>
      <div className="topbar">
        <div className="topbar-inner">
          <h2>My Tasks</h2>
          <div>
            {user && <span className="who">Signed in as {user.username}</span>}
            <button className="btn btn-secondary" onClick={handleLogout}>
              Logout
            </button>
          </div>
        </div>
      </div>

      <div className="container">
        {error && <div className="alert alert-error">{error}</div>}
        {message && <div className="alert alert-success">{message}</div>}

        <TaskForm onCreate={handleCreate} />

        <div className="filters">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              className={filter === f.key ? "active" : ""}
              onClick={() => setFilter(f.key)}
            >
              {f.label}
            </button>
          ))}
        </div>

        {loading ? (
          <p className="loading">Loading tasks...</p>
        ) : tasks.length === 0 ? (
          <div className="empty">
            {filter === "all"
              ? "No tasks yet. Add your first one above."
              : `No ${filter} tasks right now.`}
          </div>
        ) : (
          <>
            <ul className="task-list">
              {tasks.map((task) => (
                <TaskItem
                  key={task.id}
                  task={task}
                  onToggle={handleToggle}
                  onUpdate={handleUpdate}
                  onDelete={handleDelete}
                />
              ))}
            </ul>
            {filter === "all" && (
              <p className="task-meta">
                {tasks.length} task{tasks.length === 1 ? "" : "s"}, {pendingCount} pending
              </p>
            )}
          </>
        )}
      </div>
    </>
  );
}
