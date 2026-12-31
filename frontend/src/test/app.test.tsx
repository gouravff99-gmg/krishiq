import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ServerStatus } from "../components/ServerStatus";
import { ResultPanel } from "../components/ResultPanel";
import { DiagnosePage } from "../pages/DiagnosePage";
import { PerformancePage } from "../pages/PerformancePage";
import { api } from "../services/api";
import { checkFile } from "../utils/format";
import { halfArea, paint, sample } from "../utils/heatmap";
import { invalid, modelInfo, reliable, uncertain } from "./fixtures";

afterEach(() => vi.restoreAllMocks());

const jpeg = () => new File([new Uint8Array([0xff, 0xd8, 0xff, 0xe0])], "leaf.jpg", { type: "image/jpeg" });

describe("checkFile", () => {
  it("rejects non-images and oversize files", () => {
    expect(checkFile(new File(["x"], "a.txt", { type: "text/plain" }))).toMatch(/JPEG/);
    expect(checkFile(new File([new Uint8Array(11 * 1024 * 1024)], "a.jpg", { type: "image/jpeg" }))).toMatch(/larger/);
    expect(checkFile(jpeg())).toBeNull();
  });
});

describe("ResultPanel", () => {
  it("shows the diagnosis, confidence and guidance for a reliable result", () => {
    render(<ResultPanel result={reliable} previewUrl="blob:x" />);
    expect(screen.getByTestId("predicted-class")).toHaveTextContent("Red rot");
    expect(screen.getAllByText("95.0%")).toHaveLength(2); // in the result and next to the explanation
    expect(screen.getByText("Split a suspect stalk")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Overlay" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Heatmap" })).not.toBeInTheDocument(); // this answer has the finished picture only
  });

  it("shows on the start page that Karnataka comes first, and which photos are missing", () => {
    render(<DiagnosePage />);
    const priority = screen.getByRole("region", { name: "Karnataka first" });
    expect(priority).toHaveTextContent("Belagavi");
    expect(priority).toHaveTextContent(/Disease named by an expert\s*0/);
    expect(within(priority).getAllByRole("listitem").some((li) => li.textContent?.includes("Smut"))).toBe(true);
    expect(priority).not.toHaveTextContent("Mosaic"); // known from several sources
  });

  it("never presents a condition that a photo cannot confirm as a reliable diagnosis", () => {
    render(<ResultPanel previewUrl="blob:x" result={{ ...reliable, guidance: { ...reliable.guidance!, confirmation: "Cut a suspect cane open." } }} />);
    expect(screen.getByTestId("result-status")).toHaveTextContent("Warning sign");
    expect(screen.getByTestId("predicted-class")).toHaveTextContent("Signs that fit, not confirmed");
    expect(screen.queryByText("Reliable prediction")).not.toBeInTheDocument();
  });

  it("switches between photo, heatmap and overlay, with opacity, legend and a warning", async () => {
    const heatmap = { rows: 2, columns: 2, values: [0, 0, 0, 1] };
    const user = userEvent.setup();
    render(<ResultPanel previewUrl="blob:x" result={{ ...reliable, explanation: { ...reliable.explanation, method: "Grad-CAM", heatmap, warning: "edge of the picture" } }} />);
    expect(screen.queryByTestId("heat")).not.toBeInTheDocument(); // the untouched photo comes first
    await user.click(screen.getByRole("button", { name: "Overlay" }));
    fireEvent.change(screen.getByRole("slider", { name: /opacity/i }), { target: { value: "40" } });
    expect(screen.getByTestId("heat")).toHaveStyle({ opacity: "0.4" });
    expect(screen.getByText("Strongest in this photo")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Heatmap" }));
    expect(screen.queryByRole("slider")).not.toBeInTheDocument();
    expect(screen.getByText("Grad-CAM")).toBeInTheDocument();
    expect(screen.getByText("edge of the picture")).toBeInTheDocument();
    fireEvent.error(document.querySelector("img")!);
    expect(screen.getByRole("alert")).toHaveTextContent("could not be displayed");
  });

  it("draws the grid in the right place and leaves unimportant areas uncoloured", () => {
    const grid = { rows: 8, columns: 8, values: Array.from({ length: 64 }, (_, i) => (i === 8 + 6 ? 1 : 0)) }; // second row, seventh column
    expect(sample(grid, 6.5 / 8, 1.5 / 8)).toBeCloseTo(1);
    expect(sample(grid, 1.5 / 8, 6.5 / 8)).toBe(0);
    const px = paint(grid, 64, true);
    expect(px[(12 * 64 + 52) * 4 + 3]).toBeGreaterThan(240);
    expect(px[(52 * 64 + 12) * 4 + 3]).toBe(0);
    expect(halfArea(grid)).toBeCloseTo(1 / 64);
  });

  it("marks the leading class of an uncertain result as unconfirmed and gives no advice", () => {
    render(<ResultPanel result={uncertain} previewUrl="blob:x" />);
    expect(screen.getByTestId("predicted-class")).toHaveTextContent("Most likely, not confirmed");
    expect(screen.getByText("Leading possibilities (not a diagnosis)")).toBeInTheDocument();
    expect(screen.getByText("Oval spots")).toBeInTheDocument();
    expect(screen.queryByText("What to do next")).not.toBeInTheDocument();
  });

  it("lists quality problems for an invalid image and hides the heatmap section", () => {
    render(<ResultPanel result={invalid} previewUrl="blob:x" />);
    expect(screen.getByText("Image is too blurry.")).toBeInTheDocument();
    expect(screen.queryByText("What influenced the model")).not.toBeInTheDocument();
  });
});

describe("PerformancePage", () => {
  it("shows internal and external results separately, with recall and confusion counts", async () => {
    vi.spyOn(api, "modelInfo").mockResolvedValue(modelInfo);
    render(<PerformancePage />);
    expect(await screen.findByRole("heading", { name: "External test" })).toBeInTheDocument();
    expect(screen.getByText("90.0%")).toBeInTheDocument();
    expect(screen.getByText("61.0%")).toBeInTheDocument();
    expect(screen.getAllByText("75.0%")).toHaveLength(2);
    expect(screen.getAllByRole("cell", { name: "15" })).toHaveLength(2);
    expect(screen.getByText(/trained on 6,837 photos/)).toBeInTheDocument(); // not to be confused with the number of test photos
    expect(screen.getAllByText(/test photos$/)).toHaveLength(2);
  });
});

describe("DiagnosePage upload flow", () => {
  it("uploads, previews, calls the API and renders the server's answer", async () => {
    globalThis.URL.createObjectURL = vi.fn(() => "blob:preview");
    globalThis.URL.revokeObjectURL = vi.fn();
    const predict = vi.spyOn(api, "predict").mockResolvedValue(reliable);
    const user = userEvent.setup();
    render(<DiagnosePage />);

    const analyse = screen.getByRole("button", { name: "Analyse photo" });
    expect(analyse).toBeDisabled();
    await user.upload(screen.getByTestId("file-input"), jpeg());
    expect(screen.getByAltText("Selected sugarcane photo")).toBeInTheDocument();
    await user.click(analyse);
    await waitFor(() => expect(screen.getByTestId("predicted-class")).toHaveTextContent("Red rot"));
    expect(predict).toHaveBeenCalledOnce();

    await user.click(screen.getByRole("button", { name: "Remove" }));
    expect(screen.queryByTestId("predicted-class")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Analyse photo" })).toBeDisabled();
  });

  it.each([
    ["network", undefined, "Server unavailable"],
    ["http", 503, "Model not loaded"],
    ["http", 415, "Invalid image"],
    ["http", 500, "Analysis failed"],
  ] as const)("names the cause of a %s %s failure", async (kind, status, title) => {
    globalThis.URL.createObjectURL = vi.fn(() => "blob:preview");
    globalThis.URL.revokeObjectURL = vi.fn();
    const { ApiError } = await import("../services/api");
    vi.spyOn(api, "predict").mockRejectedValue(new ApiError("details", kind, status));
    const user = userEvent.setup();
    render(<DiagnosePage />);
    await user.upload(screen.getByTestId("file-input"), jpeg());
    await user.click(screen.getByRole("button", { name: "Analyse photo" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(title);
  });

  it("shows a readable error when the server is unreachable", async () => {
    globalThis.URL.createObjectURL = vi.fn(() => "blob:preview");
    globalThis.URL.revokeObjectURL = vi.fn();
    const { ApiError } = await import("../services/api");
    vi.spyOn(api, "predict").mockRejectedValue(new ApiError("Cannot reach the KRISHIK server.", "network"));
    const user = userEvent.setup();
    render(<DiagnosePage />);
    await user.upload(screen.getByTestId("file-input"), jpeg());
    await user.click(screen.getByRole("button", { name: "Analyse photo" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Cannot reach the KRISHIK server.");
  });
});

describe("ServerStatus", () => {
  it("recovers on its own once the backend comes up", async () => {
    vi.useFakeTimers();
    vi.spyOn(api, "health")
      .mockRejectedValueOnce(new Error("down"))
      .mockResolvedValue({ status: "ok", model_loaded: true, detail: null });
    render(<ServerStatus />);
    await act(() => vi.advanceTimersByTimeAsync(0));
    expect(screen.getByRole("status")).toHaveTextContent("Server offline");
    await act(() => vi.advanceTimersByTimeAsync(5_000));
    expect(screen.getByRole("status")).toHaveTextContent("Model ready");
    vi.useRealTimers();
  });
});
