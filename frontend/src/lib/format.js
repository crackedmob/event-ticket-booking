const priceFormatter = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

export function formatPrice(amount) {
  return priceFormatter.format(amount);
}

export function formatDateTime(iso) {
  return new Date(iso).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Turns FastAPI's `detail` (a string, or a list of validation errors) into one line. */
export function describeError(detail) {
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        const field = item.loc?.filter((part) => part !== "body" && part !== "query").join(".");
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join("; ");
  }
  return "Something went wrong. Please try again.";
}

/** A `datetime-local` input has no time zone; the API needs one, so send UTC. */
export function toIsoFromLocalInput(value) {
  return new Date(value).toISOString();
}

/** The reverse: an ISO time from the API into the value a `datetime-local` input expects. */
export function toLocalInputValue(iso) {
  const date = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}`
  );
}
