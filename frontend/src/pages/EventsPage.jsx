import { useCallback, useEffect, useState } from "react";
import { searchEvents } from "../api/endpoints.js";
import EventCard from "../components/EventCard.jsx";
import SearchFilters from "../components/SearchFilters.jsx";

export default function EventsPage() {
  const [filters, setFilters] = useState({});
  const [events, setEvents] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async (query) => {
    setError("");
    try {
      setEvents(await searchEvents(query));
    } catch (err) {
      setError(err.message);
      setEvents([]);
    }
  }, []);

  useEffect(() => {
    load(filters);
  }, [filters, load]);

  function handleBooked(event, count) {
    setNotice(`Booked ${count} ticket${count === 1 ? "" : "s"} for ${event.name}.`);
    load(filters);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Upcoming events</h1>
        <p className="text-sm text-slate-600">Find an event and book your tickets.</p>
      </div>
      <SearchFilters onSearch={setFilters} />
      {notice && (
        <p role="status" className="rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {notice}
        </p>
      )}
      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}
      {events === null && <p className="text-slate-500">Loading events…</p>}
      {events?.length === 0 && !error && (
        <p className="rounded-2xl bg-white p-8 text-center text-slate-500 ring-1 ring-slate-200">
          No events found. Try different filters.
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {events?.map((event) => (
          <EventCard key={event.id} event={event} onBooked={handleBooked} />
        ))}
      </div>
    </div>
  );
}
