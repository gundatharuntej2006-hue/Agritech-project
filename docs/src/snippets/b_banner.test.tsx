// frontend/src/components/StatusBanner.test.tsx
import { render, screen } from "@testing-library/react";
import { vi, test, expect } from "vitest";
import StatusBanner from "./StatusBanner";
import { api } from "../api";

test.each(["demo", "training_required", "error"] as const)("banner shown when %s", async st => {
  vi.spyOn(api, "status").mockResolvedValue({ status: st, detail: "", insights: "pending" });
  render(<StatusBanner />);
  expect(await screen.findByRole("alert")).toBeInTheDocument();
});

test("no banner when trained", async () => {
  vi.spyOn(api, "status").mockResolvedValue({ status: "trained", detail: "", insights: "ready" });
  const { container } = render(<StatusBanner />);
  await new Promise(r => setTimeout(r, 0));
  expect(container.querySelector("[role=alert]")).toBeNull();
});
