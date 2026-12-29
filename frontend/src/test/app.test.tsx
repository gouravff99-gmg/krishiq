import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ServerStatus } from "../components/ServerStatus";
import { ResultPanel } from "../components/ResultPanel";
import { DiagnosePage } from "../pages/DiagnosePage";
import { api } from "../services/api";
import { checkFile } from "../utils/format";
import { invalid, reliable, uncertain } from "./fixtures";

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
    expect(screen.getByText("95.0%")).toBeInTheDocument();
    expect(screen.getByText("Split a suspect stalk")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Grad-CAM" })).toBeInTheDocument();
  });

  it("never shows a diagnosis for an uncertain result", () => {
    render(<ResultPanel result={uncertain} previewUrl="blob:x" />);
    expect(screen.queryByTestId("predicted-class")).not.toBeInTheDocument();
    expect(screen.getByText("Closest matches (not a diagnosis)")).toBeInTheDocument();
  });

  it("lists quality problems for an invalid image and hides the heatmap section", () => {
    render(<ResultPanel result={invalid} previewUrl="blob:x" />);
    expect(screen.getByText("Image is too blurry.")).toBeInTheDocument();
    expect(screen.queryByText("Where the model looked")).not.toBeInTheDocument();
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
