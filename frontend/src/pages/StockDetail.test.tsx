import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { StockDetail } from "../pages/StockDetail";

global.fetch = vi.fn();

describe("StockDetail", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (global.fetch as any).mockImplementation(() =>
      Promise.resolve({ ok: true, json: () => Promise.resolve({}) })
    );
  });

  it("renders without crashing", () => {
    render(<StockDetail />, {
      wrapper: ({ children }) => <BrowserRouter>{children}</BrowserRouter>,
    });
    expect(screen.getByText("日线")).toBeInTheDocument();
  });
});
