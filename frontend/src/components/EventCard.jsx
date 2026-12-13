import { useState } from "react";
import { bookEvent } from "../api/endpoints.js";
import { formatDateTime, formatPrice } from "../lib/format.js";

const CATEGORY_STYLES = {
  concert: "bg-fuchsia-50 text-fuchsia-700",
  conference: "bg-sky-50 text-sky-700",
  sports: "bg-emerald-50 text-emerald-700",
  theatre: "bg-amber-50 text-amber-800",
};

function BookingForm({ event, onBooked, onClose }) {
  const [tickets, setTickets] = useState("1");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const count = Number(tickets);
  const total = Number.isInteger(count) && count > 0 ? count * event.ticket_price : 0;

  async function handleConfirm() {
    setError("");
    if (!Number.isInteger(count) || count < 1 || count > event.seats_available) {
      setError(`Enter a whole number between 1 and ${event.seats_available}.`);
      return;
    }
    setBusy(true);
    try {
      await bookEvent(event.id, count);
      onBooked(count);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="mt-4 space-y-3 rounded-xl bg-slate-50 p-4">
      <div className="flex items-end gap-3">
        <div>
          <label htmlFor={`tickets-${event.id}`} className="mb-1 block text-sm font-medium text-slate-700">
            Tickets
          </label>
          <input
            id={`tickets-${event.id}`}
            type="number"
            min="1"
            max={event.seats_available}
            value={tickets}
            onChange={(e) => setTickets(e.target.value)}
            className="w-24 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <p className="pb-2 text-sm font-medium text-slate-700">Total: {formatPrice(total)}</p>
      </div>
      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}
      <div className="flex gap-2">
        <button
          type="button"
          onClick={handleConfirm}
          disabled={busy}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          Confirm booking
        </button>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100"
        >
          Close
        </button>
      </div>
    </div>
  );
}

export default function EventCard({ event, onBooked }) {
  const [booking, setBooking] = useState(false);
  const soldOut = event.seats_available === 0;

  return (
    <article className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold tracking-tight">{event.name}</h3>
          <p className="text-sm text-slate-600">{event.venue}</p>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-medium capitalize ${CATEGORY_STYLES[event.category] ?? "bg-slate-100 text-slate-700"}`}
        >
          {event.category}
        </span>
      </div>
      <p className="mt-3 text-sm text-slate-600">{formatDateTime(event.starts_at)}</p>
      <div className="mt-3 flex items-center justify-between">
        <p className="text-lg font-semibold">{formatPrice(event.ticket_price)}</p>
        <p className={`text-sm ${soldOut ? "font-medium text-red-600" : "text-slate-500"}`}>
          {soldOut ? "Sold out" : `${event.seats_available} seats left`}
        </p>
      </div>
      {booking ? (
        <BookingForm
          event={event}
          onClose={() => setBooking(false)}
          onBooked={(count) => {
            setBooking(false);
            onBooked(event, count);
          }}
        />
      ) : (
        <button
          type="button"
          disabled={soldOut}
          onClick={() => setBooking(true)}
          className="mt-4 w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
        >
          {soldOut ? "Unavailable" : "Book tickets"}
        </button>
      )}
    </article>
  );
}
