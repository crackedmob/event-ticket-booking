import { useState } from "react";

const CATEGORIES = ["concert", "conference", "sports", "theatre"];
const EMPTY = { name: "", venue: "", category: "", from: "", to: "", min: "", max: "" };

/** Turns the form values into the query the API expects; empty fields are left out. */
export function toQuery(values) {
  const query = {};
  if (values.name.trim()) query.name = values.name.trim();
  if (values.venue.trim()) query.venue = values.venue.trim();
  if (values.category) query.category = values.category;
  if (values.from) query.date_from = `${values.from}T00:00:00`;
  if (values.to) query.date_to = `${values.to}T23:59:59`;
  if (values.min !== "") query.price_min = values.min;
  if (values.max !== "") query.price_max = values.max;
  return query;
}

function Input({ label, id, ...props }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-xs font-medium text-slate-600">
        {label}
      </label>
      <input
        id={id}
        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        {...props}
      />
    </div>
  );
}

export default function SearchFilters({ onSearch }) {
  const [values, setValues] = useState(EMPTY);
  const set = (field) => (e) => setValues({ ...values, [field]: e.target.value });

  function handleSubmit(event) {
    event.preventDefault();
    onSearch(toQuery(values));
  }

  function handleClear() {
    setValues(EMPTY);
    onSearch({});
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="grid gap-3 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 sm:grid-cols-2 lg:grid-cols-4"
    >
      <Input label="Name" id="f-name" value={values.name} onChange={set("name")} />
      <Input label="Venue" id="f-venue" value={values.venue} onChange={set("venue")} />
      <div>
        <label htmlFor="f-category" className="mb-1 block text-xs font-medium text-slate-600">
          Category
        </label>
        <select
          id="f-category"
          value={values.category}
          onChange={set("category")}
          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm capitalize"
        >
          <option value="">All categories</option>
          {CATEGORIES.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </select>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Input label="Min price" id="f-min" type="number" min="0" step="0.01" value={values.min} onChange={set("min")} />
        <Input label="Max price" id="f-max" type="number" min="0" step="0.01" value={values.max} onChange={set("max")} />
      </div>
      <Input label="From" id="f-from" type="date" value={values.from} onChange={set("from")} />
      <Input label="To" id="f-to" type="date" value={values.to} onChange={set("to")} />
      <div className="flex items-end gap-2 sm:col-span-2">
        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Search
        </button>
        <button
          type="button"
          onClick={handleClear}
          className="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100"
        >
          Clear
        </button>
      </div>
    </form>
  );
}
