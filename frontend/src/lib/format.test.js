import { describeError, formatPrice, toIsoFromLocalInput } from "./format.js";

describe("formatPrice", () => {
  test("shows two decimals with a currency symbol", () => {
    expect(formatPrice(499.5)).toBe("$499.50");
    expect(formatPrice(0)).toBe("$0.00");
    expect(formatPrice(1498.5)).toBe("$1,498.50");
  });
});

describe("describeError", () => {
  test("uses a plain message as it is", () => {
    expect(describeError("Not enough seats available")).toBe("Not enough seats available");
  });

  test("turns validation errors into one readable line", () => {
    const detail = [
      { loc: ["body", "ticket_price"], msg: "Input should be greater than or equal to 0" },
      { loc: ["body", "name"], msg: "Field required" },
    ];

    expect(describeError(detail)).toBe(
      "ticket_price: Input should be greater than or equal to 0; name: Field required",
    );
  });

  test("falls back to a generic message", () => {
    expect(describeError(undefined)).toBe("Something went wrong. Please try again.");
  });
});

describe("toIsoFromLocalInput", () => {
  test("converts a datetime-local value into a UTC ISO string with a time zone", () => {
    const iso = toIsoFromLocalInput("2031-06-01T19:00");

    expect(iso).toMatch(/Z$/);
    expect(new Date(iso).getTime()).toBe(new Date("2031-06-01T19:00").getTime());
  });
});
