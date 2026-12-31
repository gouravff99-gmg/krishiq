import { readFileSync } from "node:fs";
import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ChatWidget } from "../components/ChatWidget";
import { ChatEngine } from "../utils/chat";
import { genderOf, pickVoice, spoken } from "../utils/speech";

const chat = new ChatEngine(JSON.parse(readFileSync("public/chat/model.json", "utf8")), new Int8Array(readFileSync("public/chat/model.bin")), JSON.parse(readFileSync("public/chat/answers.json", "utf8")));
const voice = (name: string, lang: string, localService = true) => ({ name, lang, localService, voiceURI: name, default: false }) as SpeechSynthesisVoice;
const SOUMYA = voice("Soumya", "kn-IN");
const KNM = voice("Android Speech Recognition and Synthesis from Google kn-in-x-knd-local", "kn-IN");
const SAPNA = voice("Microsoft ಸಪ್ನಾ Online (Natural) - Kannada (India)", "kn-IN", false);
const LEKHA = voice("Lekha", "hi_IN");
const ZIRA = voice("Microsoft Zira - English (United States)", "en-US");
const RAVI = voice("Microsoft Ravi - English (India)", "en-IN");

class Utterance {
  text: string; voice: SpeechSynthesisVoice | null = null; lang = ""; rate = 1;
  onstart?: () => void; onend?: () => void; onerror?: (e: { error: string }) => void;
  constructor(text: string) { this.text = text; }
}
let queue: Utterance[];
let voices: SpeechSynthesisVoice[];

beforeEach(() => {
  queue = [];
  voices = [SAPNA, SOUMYA, KNM, LEKHA, ZIRA, RAVI];
  vi.stubGlobal("SpeechSynthesisUtterance", Utterance);
  // like a real browser, cancelling reports the end of the old utterance late, after new ones are queued
  vi.stubGlobal("speechSynthesis", {
    getVoices: () => voices, speak: (u: Utterance) => queue.push(u),
    cancel: () => { const old = queue; queue = []; queueMicrotask(() => old.forEach((u) => u.onerror?.({ error: "interrupted" }))); },
    addEventListener: () => {}, removeEventListener: () => {},
  });
  vi.spyOn(ChatEngine, "load").mockResolvedValue(chat);
  Element.prototype.scrollIntoView = vi.fn();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  localStorage.clear();
});

const open = async () => {
  const user = userEvent.setup();
  render(<ChatWidget />);
  await user.click(screen.getByRole("button", { name: /Ask/ }));
  await screen.findByRole("textbox", { name: "Your question" });
  return user;
};
const start = () => act(() => queue[0].onstart?.());

it("labels a voice male or female only when the catalogue knows it", () => {
  expect([SOUMYA, KNM, LEKHA, ZIRA, RAVI].map((v) => genderOf(v.name))).toEqual(["female", "male", "female", "female", "male"]);
  expect(genderOf("Kannada India")).toBeNull();
});

it("never picks a voice of another language, and prefers the wanted gender, then India", () => {
  expect(pickVoice([ZIRA, RAVI], "kn", "male")).toBeNull();
  expect(pickVoice([voice("Konkani", "kok-IN")], "kn", "male")).toBeNull();
  expect(pickVoice(voices, "kn", "male")).toBe(KNM);
  expect(pickVoice(voices, "hi", "male")).toBe(LEKHA); // no male voice: the one there is
  expect(pickVoice([ZIRA, voice("Microsoft Heera - English (India)", "en-IN")], "en", "female")?.lang).toBe("en-IN");
});

it("never uses a voice that needs the internet", () => {
  expect(pickVoice([SAPNA], "kn", "female")).toBeNull();
  expect(pickVoice([SAPNA, KNM], "kn", "female")).toBe(KNM);
});

it("says abbreviations, brackets and phone numbers the way a person would", () => {
  expect(spoken("Ask your KVK, or call 1800-180-1551.", "en")).toEqual(["Ask your Krishi Vigyan Kendra, or call 1 8 0 0, 1 8 0, 1 5 5 1."]);
  expect(spoken("your Krishi Vigyan Kendra (KVK), or seed (e.g. heat-treated).", "en")).toEqual(["your Krishi Vigyan Kendra, or seed, for example heat-treated."]);
  expect(spoken("ಶಿಲೀಂಧ್ರ (F. sacchari, F. proliferatum ಸೇರಿ). ನಿಮ್ಮ KVK ಕೇಳಿ", "kn")).toEqual(["ಶಿಲೀಂಧ್ರ.", "ನಿಮ್ಮ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ ಕೇಳಿ"]);
  expect(spoken("सूखी पत्ती (अक्सर सामान्य)", "hi")).toEqual(["सूखी पत्ती, अक्सर सामान्य"]);
});

it("splits an answer at sentences and lines, without bullets", () => {
  expect(spoken("Red rot\n• Dig it out. Burn it.\n\n• यह करें। फिर देखें", "en")).toEqual(["Red rot", "Dig it out.", "Burn it.", "यह करें।", "फिर देखें"]);
});

it("is silent until asked, then plays, pauses, resumes at the same sentence and stops", async () => {
  const user = await open();
  await user.type(screen.getByRole("textbox"), "What is red rot?{Enter}");
  expect(queue).toHaveLength(0);
  await user.click(screen.getAllByRole("button", { name: "Speak" })[1]);
  expect(queue[0]).toMatchObject({ text: "Red rot", voice: ZIRA });
  await user.click(screen.getByRole("button", { name: "Getting ready…" })); // impatient second tap changes nothing
  expect(queue[0].text).toBe("Red rot");
  start();
  const second = queue[1].text;
  act(() => { queue[0].onend?.(); queue[1].onstart?.(); });
  await user.click(screen.getByRole("button", { name: "Pause" }));
  expect(queue).toHaveLength(0);
  await user.click(screen.getByRole("button", { name: "Resume" }));
  expect(queue[0].text).toBe(second);
  start();
  await user.click(screen.getByRole("button", { name: "Stop" }));
  expect(queue).toHaveLength(0);
  expect(screen.queryByRole("button", { name: "Pause" })).toBeNull();
});

it("stops one answer when another is played, and ends by itself", async () => {
  const user = await open();
  await user.type(screen.getByRole("textbox"), "What is red rot?{Enter}");
  await user.click(screen.getAllByRole("button", { name: "Speak" })[0]);
  start();
  const welcome = queue;
  await user.click(screen.getByRole("button", { name: "Speak" }));
  expect(queue).not.toBe(welcome);
  expect(queue[0].text).toBe("Red rot");
  start();
  act(() => queue.forEach((u) => u.onend?.()));
  expect(screen.getAllByRole("button", { name: "Speak" })).toHaveLength(2);
});

it("previews each voice, remembers the choice and uses it in every language", async () => {
  const user = await open();
  await user.click(screen.getByRole("button", { name: "ಕನ್ನಡ" }));
  await user.click(screen.getByRole("button", { name: "ಧ್ವನಿ ಸೆಟ್ಟಿಂಗ್" }));
  const panel = screen.getByRole("region", { name: "ಧ್ವನಿ ಸೆಟ್ಟಿಂಗ್" });
  await user.click(within(panel).getAllByRole("button", { name: "ಕೇಳಿ ನೋಡಿ" })[1]);
  expect(queue[0].voice).toBe(KNM);
  expect(within(panel).getByRole("radio", { name: "ಮಹಿಳೆಯ ಧ್ವನಿ" })).toBeChecked(); // a preview does not select
  await user.click(within(panel).getByRole("radio", { name: "ಪುರುಷನ ಧ್ವನಿ" }));
  await user.click(within(panel).getByRole("radio", { name: "ನಿಧಾನ" }));
  await user.click(screen.getByRole("button", { name: "Close assistant" }));
  expect(queue).toHaveLength(0);
  await user.click(screen.getByRole("button", { name: /Ask/ }));
  await user.click(screen.getByRole("button", { name: "ಓದಿ ಹೇಳಿ" }));
  expect(queue[0].voice).toBe(KNM);
  expect(queue[0].rate).toBeLessThan(1);
  expect(localStorage.getItem("krishik-chat-voice")).toBe("male");
  await user.click(screen.getByRole("button", { name: "हिन्दी" }));
  await user.click(screen.getByRole("button", { name: "आवाज़ की सेटिंग" }));
  expect(screen.getByRole("radio", { name: /^पुरुष की आवाज़/ })).toBeDisabled(); // only Lekha speaks Hindi here
  expect(screen.getByRole("radio", { name: "महिला की आवाज़" })).toBeChecked();
});

it("says so when a language has no offline voice, the voice fails, or the browser has no speech", async () => {
  voices = [ZIRA, SAPNA];
  const user = await open();
  await user.click(screen.getByRole("button", { name: "ಕನ್ನಡ" }));
  await user.click(screen.getByRole("button", { name: "ಓದಿ ಹೇಳಿ" }));
  expect(queue).toHaveLength(0); // neither by the English voice nor by the online one
  expect(screen.getByText(chat.phrase("web_speak_missing", "kn"))).toBeInTheDocument();
  voices = [SOUMYA];
  await user.click(screen.getByRole("button", { name: "ಓದಿ ಹೇಳಿ" }));
  act(() => queue[0].onerror?.({ error: "synthesis-failed" }));
  expect(screen.getByText(chat.phrase("speak_failed", "kn"))).toBeInTheDocument();
  vi.stubGlobal("speechSynthesis", undefined);
  await user.click(screen.getByRole("button", { name: "ಓದಿ ಹೇಳಿ" }));
  expect(screen.getByText(chat.phrase("web_speak_unsupported", "kn"))).toBeInTheDocument();
});

it("gives up on a voice that never starts", async () => {
  await open();
  vi.useFakeTimers();
  act(() => screen.getByRole("button", { name: "Speak" }).click());
  act(() => { vi.advanceTimersByTime(11_000); });
  expect(screen.getByText(chat.phrase("speak_failed", "en"))).toBeInTheDocument();
  expect(queue).toHaveLength(0);
});

it("pauses when the page goes to the background", async () => {
  const user = await open();
  await user.click(screen.getByRole("button", { name: "Speak" }));
  start();
  vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
  act(() => { document.dispatchEvent(new Event("visibilitychange")); });
  expect(queue).toHaveLength(0);
  expect(screen.getByRole("button", { name: "Resume" })).toBeInTheDocument();
});
