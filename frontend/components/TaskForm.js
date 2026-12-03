"use client";

import { useState } from "react";

export default function TaskForm({ onCreate }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!title.trim()) return;

    setSaving(true);
    const ok = await onCreate({ title: title.trim(), description: description.trim() });
    setSaving(false);

    if (ok) {
      setTitle("");
      setDescription("");
    }
  }

  return (
    <div className="panel">
      <h3>Add a task</h3>
      <form onSubmit={handleSubmit}>
        <div className="field">
          <input
            type="text"
            placeholder="What needs to be done?"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={200}
            disabled={saving}
          />
        </div>
        <div className="field">
          <textarea
            placeholder="Description (optional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            maxLength={1000}
            disabled={saving}
          />
        </div>
        <button type="submit" className="btn" disabled={saving || !title.trim()}>
          {saving ? "Adding..." : "Add task"}
        </button>
      </form>
    </div>
  );
}
