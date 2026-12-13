import { useEffect, useState } from "react";
import { cancelBooking, getMyBookings } from "../api/endpoints.js";
import { formatDateTime, formatPrice } from "../lib/format.js";

function BookingCard({ booking, onChanged }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { event } = booking;
  const cancelled = booking.status === "cancelled";
  const canCancel = !cancelled && new Date(event.starts_at) > new Date();

  async function handleCancel() {
    if (!window.confirm(`Cancel your booking for ${event.name}?`)) return;
    setError("");
    setBusy(true);
    try {
      onChanged(await cancelBooking(booking.id));
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <article className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold tracking-tight">{event.name}</h3>
          <p className="text-sm text-slate-600">
            {event.venue} · {formatDateTime(event.starts_at)}
          </p>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-medium ${cancelled ? "bg-slate-100 text-slate-600" : "bg-emerald-50 text-emerald-700"}`}
        >
          {cancelled ? "Cancelled" : "Confirmed"}
        </span>
      </div>
      <div className="mt-3 flex items-center justify-between text-sm">
        <p className="text-slate-600">
          {booking.tickets} {booking.tickets === 1 ? "ticket" : "tickets"}
        </p>
        <p className={`text-lg font-semibold ${cancelled ? "text-slate-400 line-through" : ""}`}>
          {formatPrice(booking.total_price)}
        </p>
      </div>
      <p className="mt-1 text-xs text-slate-400">Booked {formatDateTime(booking.booked_at)}</p>
      {error && (
        <p role="alert" className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}
      {canCancel && (
        <button
          type="button"
          onClick={handleCancel}
          disabled={busy}
          className="mt-4 rounded-lg border border-red-200 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-60"
        >
          Cancel booking
        </button>
      )}
    </article>
  );
}

export default function BookingsPage() {
  const [bookings, setBookings] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getMyBookings()
      .then(setBookings)
      .catch((err) => {
        setError(err.message);
        setBookings([]);
      });
  }, []);

  function replace(updated) {
    setBookings((current) => current.map((b) => (b.id === updated.id ? updated : b)));
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">My bookings</h1>
      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}
      {bookings === null && <p className="text-slate-500">Loading bookings…</p>}
      {bookings?.length === 0 && !error && (
        <p className="rounded-2xl bg-white p-8 text-center text-slate-500 ring-1 ring-slate-200">
          You haven't booked anything yet.
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        {bookings?.map((booking) => (
          <BookingCard key={booking.id} booking={booking} onChanged={replace} />
        ))}
      </div>
    </div>
  );
}
