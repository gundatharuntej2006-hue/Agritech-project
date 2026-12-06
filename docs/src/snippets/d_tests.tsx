// frontend/src/pages/Simulator.test.tsx -- the simulator sends the right body and shows the result
import { render, screen, fireEvent } from "@testing-library/react";
import { vi, test, expect } from "vitest";
import Simulator from "./Simulator";
import { api } from "../api";

const sel = { state: "Karnataka", district: "Belgaum", crop: "Rice", season: "Kharif", year: 2018 };

test("posts selection with slider values", async () => {
  const spy = vi.spyOn(api, "simulate").mockResolvedValue(
    { y_trend: 2, y_hat: 1.8, a_hat: -0.105, actual: 1.7, confidence: "normal", is_demo: false });
  render(<Simulator sel={sel} />);
  fireEvent.click(screen.getByText("Simulate"));
  expect(spy).toHaveBeenCalledWith({ ...sel, temp_delta_c: 0, rain_delta_pct: 0 });
  expect(await screen.findByText("1.80")).toBeInTheDocument();
});

test("shows low-confidence warning", async () => {
  vi.spyOn(api, "simulate").mockResolvedValue(
    { y_trend: 2, y_hat: 1.5, a_hat: -0.29, actual: 1.7, confidence: "low", is_demo: false });
  render(<Simulator sel={sel} />);
  fireEvent.click(screen.getByText("Simulate"));
  expect(await screen.findByText(/Outside the training range/)).toBeInTheDocument();
});

test("shows API error", async () => {
  vi.spyOn(api, "simulate").mockRejectedValue(new Error("503: training_required"));
  render(<Simulator sel={sel} />);
  fireEvent.click(screen.getByText("Simulate"));
  expect(await screen.findByRole("alert")).toHaveTextContent("503");
});
