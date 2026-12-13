import { useCallback, useEffect, useState } from "react";
import * as api from "../api/endpoints.js";
import { formatDateTime, formatPrice, toIsoFromLocalInput, toLocalInputValue } from "../lib/format.js";

const CATEGORIES = ["concert", "conference", "sports", "theatre"];
const EMPTY_FORM = {
  event_code: "",
  name: "",
  venue: "",
  category: "concert",
  starts_at: "",
  ticket_price: "",
  seats_available: "",
};

function Field({ label, id, children }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-xs font-medium text-slate-600">
        {label}
      </label>
      {children}
    </div>
  );
}

const inputClass = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm";

function EventForm({ editing, onSaved, onCancel, onMessage }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setError("");
    setForm(
      editing
        ? {
            event_code: editing.event_code,
            name: editing.name,
            venue: editing.venue,
            category: editing.category,
            starts_at: toLocalInputValue(editing.starts_at),
            ticket_price: String(editing.ticket_price),
            seats_available: String(editing.seats_available),
          }
        : EMPTY_FORM,
    );
  }, [editing]);

  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    if (!form.starts_at) {
      setError("Choose when the event starts.");
      return;
    }
    const details = {
      event_code: form.event_code,
      name: form.name,
      venue: form.venue,
      category: form.category,
      starts_at: toIsoFromLocalInput(form.starts_at),
      ticket_price: Number(form.ticket_price),
      seats_available: Number(form.seats_available),
    };
    setBusy(true);
    try {
      if (editing) await api.updateEvent(editing.id, details);
      else await api.createEvent(details);
      onMessage(editing ? "Event saved." : "Event created.");
      setForm(EMPTY_FORM);
      onSaved();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="grid gap-3 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:grid-cols-2 lg:grid-cols-4"
    >
      <h2 className="text-lg font-semibold sm:col-span-2 lg:col-span-4">
        {editing ? "Edit event" : "New event"}
      </h2>
      <Field label="Event code" id="a-code">
        <input id="a-code" required className={inputClass} value={form.event_code} onChange={set("event_code")} />
      </Field>
      <Field label="Name" id="a-name">
        <input id="a-name" required className={inputClass} value={form.name} onChange={set("name")} />
      </Field>
      <Field label="Venue" id="a-venue">
        <input id="a-venue" required className={inputClass} value={form.venue} onChange={set("venue")} />
      </Field>
      <Field label="Category" id="a-category">
        <select id="a-category" className={`${inputClass} capitalize`} value={form.category} onChange={set("category")}>
          {CATEGORIES.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Starts at" id="a-starts">
        <input id="a-starts" type="datetime-local" className={inputClass} value={form.starts_at} onChange={set("starts_at")} />
      </Field>
      <Field label="Ticket price" id="a-price">
        <input id="a-price" type="number" min="0" step="0.01" required className={inputClass} value={form.ticket_price} onChange={set("ticket_price")} />
      </Field>
      <Field label="Seats available" id="a-seats">
        <input id="a-seats" type="number" min="0" step="1" required className={inputClass} value={form.seats_available} onChange={set("seats_available")} />
      </Field>
      <div className="flex items-end gap-2">
        <button
          type="submit"
          disabled={busy}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          {editing ? "Save changes" : "Create event"}
        </button>
        {editing && (
          <button type="button" onClick={onCancel} className="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100">
            Stop editing
          </button>
        )}
      </div>
      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 sm:col-span-2 lg:col-span-4">
          {error}
        </p>
      )}
    </form>
  );
}

function AddSeatsForm({ event, onDone, onError, onClose }) {
  const [value, setValue] = useState("");

  async function handleAdd(e) {
    e.preventDefault();
    const seats = Number(value);
    if (!Number.isInteger(seats) || seats < 1) {
      onError("Seats to add must be a whole number of at least 1.");
      return;
    }
    try {
      await api.addSeats(event.id, seats);
      onDone(`Added ${seats} seat${seats === 1 ? "" : "s"} to ${event.name}.`);
    } catch (err) {
      onError(err.message);
    }
  }

  return (
    <form onSubmit={handleAdd} className="flex items-end gap-2">
      <div>
        <label htmlFor={`seats-${event.id}`} className="mb-1 block text-xs font-medium text-slate-600">
          Seats to add
        </label>
        <input id={`seats-${event.id}`} type="number" className="w-24 rounded-lg border border-slate-300 px-3 py-2 text-sm" value={value} onChange={(e) => setValue(e.target.value)} />
      </div>
      <button type="submit" className="rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white">
        Add
      </button>
      <button type="button" onClick={onClose} className="rounded-lg px-3 py-2 text-sm text-slate-600 hover:bg-slate-100">
        Close
      </button>
    </form>
  );
}

export default function AdminPage() {
  const [events, setEvents] = useState(null);
  const [editing, setEditing] = useState(null);
  const [addingFor, setAddingFor] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setEvents(await api.searchEvents());
    } catch (err) {
      setError(err.message);
      setEvents([]);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  function say(message) {
    setError("");
    setNotice(message);
  }

  async function handleDelete(event) {
    if (!window.confirm(`Delete ${event.name}? This cannot be undone.`)) return;
    try {
      await api.deleteEvent(event.id);
      say(`Deleted ${event.name}.`);
      load();
    } catch (err) {
      setNotice("");
      setError(err.message);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Manage events</h1>
        <p className="text-sm text-slate-600">Create, edit and remove upcoming events.</p>
      </div>
      <EventForm
        editing={editing}
        onCancel={() => setEditing(null)}
        onMessage={say}
        onSaved={() => {
          setEditing(null);
          load();
        }}
      />
      {notice && (
        <p role="status" className="rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {notice}
        </p>
      )}
      {error && !editing && (
        <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}
      {events === null && <p className="text-slate-500">Loading events…</p>}
      {events?.length === 0 && (
        <p className="rounded-2xl bg-white p-8 text-center text-slate-500 ring-1 ring-slate-200">
          No upcoming events yet.
        </p>
      )}
      {events?.length > 0 && (
        <div className="overflow-x-auto rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Starts</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">Seats</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {events.map((event) => (
                <tr key={event.id}>
                  <td className="px-4 py-3">
                    <h3 className="font-medium">{event.name}</h3>
                    <p className="text-slate-500">{event.venue}</p>
                  </td>
                  <td className="px-4 py-3">{event.event_code}</td>
                  <td className="px-4 py-3">{formatDateTime(event.starts_at)}</td>
                  <td className="px-4 py-3">{formatPrice(event.ticket_price)}</td>
                  <td className="px-4 py-3">{event.seats_available}</td>
                  <td className="px-4 py-3">
                    {addingFor === event.id ? (
                      <AddSeatsForm
                        event={event}
                        onClose={() => setAddingFor(null)}
                        onError={(message) => {
                          setNotice("");
                          setError(message);
                        }}
                        onDone={(message) => {
                          setAddingFor(null);
                          say(message);
                          load();
                        }}
                      />
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        <button type="button" onClick={() => { setEditing(event); window.scrollTo?.(0, 0); }} className="rounded-lg px-3 py-1.5 text-indigo-700 hover:bg-indigo-50">
                          Edit
                        </button>
                        <button type="button" onClick={() => setAddingFor(event.id)} className="rounded-lg px-3 py-1.5 text-indigo-700 hover:bg-indigo-50">
                          Add seats
                        </button>
                        <button type="button" onClick={() => handleDelete(event)} className="rounded-lg px-3 py-1.5 text-red-700 hover:bg-red-50">
                          Delete
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
