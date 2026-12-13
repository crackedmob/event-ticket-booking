import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { toLocalInputValue } from "../lib/format.js";
import { makeEvent, mockApi } from "../test/mockApi.js";
import AdminPage from "./AdminPage.jsx";

function renderPage() {
  return render(
    <MemoryRouter>
      <AdminPage />
    </MemoryRouter>,
  );
}

function rowFor(name) {
  return screen.getByRole("heading", { name }).closest("tr");
}

async function fillForm({ code, name, venue, category, startsAt, price, seats }) {
  await userEvent.clear(screen.getByLabelText("Event code"));
  await userEvent.type(screen.getByLabelText("Event code"), code);
  await userEvent.clear(screen.getByLabelText("Name"));
  await userEvent.type(screen.getByLabelText("Name"), name);
  await userEvent.clear(screen.getByLabelText("Venue"));
  await userEvent.type(screen.getByLabelText("Venue"), venue);
  await userEvent.selectOptions(screen.getByLabelText("Category"), category);
  fireEvent.change(screen.getByLabelText("Starts at"), { target: { value: startsAt } });
  await userEvent.clear(screen.getByLabelText("Ticket price"));
  await userEvent.type(screen.getByLabelText("Ticket price"), price);
  await userEvent.clear(screen.getByLabelText("Seats available"));
  await userEvent.type(screen.getByLabelText("Seats available"), seats);
}

const NEW_EVENT = {
  code: "JAZZ-1",
  name: "Jazz Night",
  venue: "Blue Hall",
  category: "theatre",
  startsAt: "2031-06-01T19:00",
  price: "250.75",
  seats: "80",
};

test("lists the upcoming events for management", async () => {
  mockApi({
    "GET /api/events/search": {
      body: [makeEvent({ name: "Jazz Night", seats_available: 12, event_code: "JAZZ-1" })],
    },
  });

  renderPage();

  const row = await screen.findByRole("heading", { name: "Jazz Night" }).then(() => rowFor("Jazz Night"));
  expect(within(row).getByText("JAZZ-1")).toBeInTheDocument();
  expect(within(row).getByText("12")).toBeInTheDocument();
});

describe("creating an event", () => {
  test("sends every field, with the start time as an exact UTC instant", async () => {
    const { calls } = mockApi({
      "GET /api/events/search": { body: [] },
      "POST /api/events": { status: 201, body: makeEvent({ name: "Jazz Night" }) },
    });
    renderPage();
    await screen.findByText(/no upcoming events/i);

    await fillForm(NEW_EVENT);
    await userEvent.click(screen.getByRole("button", { name: "Create event" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Event created");
    const post = calls.find((call) => call.method === "POST");
    expect(post.body).toEqual({
      event_code: "JAZZ-1",
      name: "Jazz Night",
      venue: "Blue Hall",
      category: "theatre",
      starts_at: new Date("2031-06-01T19:00").toISOString(),
      ticket_price: 250.75,
      seats_available: 80,
    });
    expect(calls.filter((call) => call.path === "/api/events/search")).toHaveLength(2);
  });

  test("shows the server's message when the event code is taken", async () => {
    mockApi({
      "GET /api/events/search": { body: [] },
      "POST /api/events": { status: 409, body: { detail: "Event code already exists" } },
    });
    renderPage();
    await screen.findByText(/no upcoming events/i);

    await fillForm(NEW_EVENT);
    await userEvent.click(screen.getByRole("button", { name: "Create event" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Event code already exists");
  });
});

describe("editing an event", () => {
  test("fills the form with the event and saves the changes", async () => {
    const event = makeEvent({
      event_code: "OLD-1",
      name: "Old Name",
      venue: "Old Venue",
      category: "sports",
      ticket_price: 50,
      seats_available: 20,
    });
    const { calls } = mockApi({
      "GET /api/events/search": { body: [event] },
      [`PUT /api/events/${event.id}`]: { body: { ...event, name: "New Name" } },
    });
    renderPage();
    await screen.findByRole("heading", { name: "Old Name" });

    await userEvent.click(within(rowFor("Old Name")).getByRole("button", { name: "Edit" }));

    expect(screen.getByLabelText("Event code")).toHaveValue("OLD-1");
    expect(screen.getByLabelText("Category")).toHaveValue("sports");
    expect(screen.getByLabelText("Starts at")).toHaveValue(toLocalInputValue(event.starts_at));
    expect(screen.getByLabelText("Ticket price")).toHaveValue(50);

    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "New Name");
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Event saved");
    const put = calls.find((call) => call.method === "PUT");
    expect(put.body.name).toBe("New Name");
    expect(put.body.event_code).toBe("OLD-1");
    expect(put.body.seats_available).toBe(20);
  });
});

describe("adding seats", () => {
  test("adds the entered number of seats", async () => {
    const event = makeEvent({ name: "Jazz Night", seats_available: 5 });
    const { calls } = mockApi({
      "GET /api/events/search": { body: [event] },
      [`POST /api/events/${event.id}/add-seats`]: { body: { ...event, seats_available: 15 } },
    });
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(rowFor("Jazz Night")).getByRole("button", { name: "Add seats" }));
    await userEvent.type(screen.getByLabelText("Seats to add"), "10");
    await userEvent.click(screen.getByRole("button", { name: "Add" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Added 10 seats to Jazz Night");
    expect(calls.find((call) => call.method === "POST").body).toEqual({ seats: 10 });
  });

  test("refuses anything that is not a whole number of at least one", async () => {
    const event = makeEvent({ name: "Jazz Night" });
    const { calls } = mockApi({ "GET /api/events/search": { body: [event] } });
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });
    await userEvent.click(within(rowFor("Jazz Night")).getByRole("button", { name: "Add seats" }));

    await userEvent.type(screen.getByLabelText("Seats to add"), "0");
    await userEvent.click(screen.getByRole("button", { name: "Add" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("whole number");
    expect(calls.some((call) => call.method === "POST")).toBe(false);
  });
});

describe("deleting an event", () => {
  test("deletes after confirmation and reloads the list", async () => {
    const event = makeEvent({ name: "Jazz Night" });
    const { calls } = mockApi({
      "GET /api/events/search": { body: [event] },
      [`DELETE /api/events/${event.id}`]: { status: 204 },
    });
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(rowFor("Jazz Night")).getByRole("button", { name: "Delete" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Deleted Jazz Night");
    expect(calls.some((call) => call.method === "DELETE")).toBe(true);
    expect(calls.filter((call) => call.path === "/api/events/search")).toHaveLength(2);
  });

  test("does nothing when the admin changes their mind", async () => {
    const event = makeEvent({ name: "Jazz Night" });
    const { calls } = mockApi({ "GET /api/events/search": { body: [event] } });
    vi.spyOn(window, "confirm").mockReturnValue(false);
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(rowFor("Jazz Night")).getByRole("button", { name: "Delete" }));

    expect(calls.some((call) => call.method === "DELETE")).toBe(false);
  });

  test("shows why an event with bookings cannot be deleted", async () => {
    const event = makeEvent({ name: "Jazz Night" });
    mockApi({
      "GET /api/events/search": { body: [event] },
      [`DELETE /api/events/${event.id}`]: {
        status: 409,
        body: { detail: "Event has bookings and cannot be deleted" },
      },
    });
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderPage();
    await screen.findByRole("heading", { name: "Jazz Night" });

    await userEvent.click(within(rowFor("Jazz Night")).getByRole("button", { name: "Delete" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Event has bookings and cannot be deleted",
    );
  });
});
