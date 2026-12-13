import { render, screen } from "@testing-library/react";
import App from "./App.jsx";

test("the app renders its title", () => {
  render(<App />);
  expect(screen.getByRole("heading", { name: /event ticket booking/i })).toBeInTheDocument();
});
