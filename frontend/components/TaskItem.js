"use client";

import { useState } from "react";

function formatDate(value) {
  if (!value) return "";
  const d = new Date(value);
  return d.toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default function TaskItem({ task, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description);
  const [busy, setBusy] = useState(false);

  const done = task.status === "completed";

  async function handleSave(e) {
    e.preventDefault();
    if (!title.trim()) return;

    setBusy(true);
    const ok = await onUpdate(task.id, {
      title: title.trim(),
      description: description.trim(),
    });
    setBusy(false);
    if (ok) setEditing(false);
  }

  function handleCancel() {
    setTitle(task.title);
    setDescription(task.description);
    setEditing(false);
  }

  async function handleDelete() {
    if (!confirm("Delete this task?")) return;
    setBusy(true);
    await onDelete(task.id);
    setBusy(false);
  }

  if (editing) {
    return (
      <li className="task">
        <form className="edit-form" onSubmit={handleSave} style={{ width: "100%" }}>
          <div className="field">
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={200}
              disabled={busy}
            />
          </div>
          <div className="field">
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Description (optional)"
              maxLength={1000}
              disabled={busy}
            />
          </div>
          <div className="form-row">
            <button type="submit" className="btn" disabled={busy || !title.trim()}>
              {busy ? "Saving..." : "Save"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleCancel}
              disabled={busy}
            >
              Cancel
            </button>
          </div>
        </form>
      </li>
    );
  }

  return (
    <li className={done ? "task done" : "task"}>
      <input
        type="checkbox"
        checked={done}
        onChange={() => onToggle(task)}
        disabled={busy}
        title={done ? "Mark as pending" : "Mark as completed"}
      />

      <div className="task-body">
        <div className="task-title">{task.title}</div>
        {task.description && <div className="task-desc">{task.description}</div>}
        <div className="task-meta">
          {done ? "Completed" : "Pending"} &middot; added {formatDate(task.created_at)}
        </div>
      </div>

      <div className="task-actions">
        <button className="btn-link" onClick={() => setEditing(true)} disabled={busy}>
          Edit
        </button>
        <button className="btn-link danger" onClick={handleDelete} disabled={busy}>
          Delete
        </button>
      </div>
    </li>
  );
}
