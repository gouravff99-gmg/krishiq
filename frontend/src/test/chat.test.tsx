import { readFileSync } from "node:fs";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { ChatWidget } from "../components/ChatWidget";
import { ChatEngine, LANGS, lastScan } from "../utils/chat";

const chat = new ChatEngine(JSON.parse(readFileSync("public/chat/model.json", "utf8")), new Int8Array(readFileSync("public/chat/model.bin")), JSON.parse(readFileSync("public/chat/answers.json", "utf8")));
const questions: { text: string; ask: string; topic: string }[] = JSON.parse(readFileSync("../android-app/app/src/test/resources/chat.json", "utf8"));

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
  lastScan.current = null;
});

it("understands every test question exactly like the Python version", () => {
  for (const q of questions) {
    const got = chat.understand(q.text);
    expect(`${got.ask}/${got.topic ?? "none"}`, q.text).toBe(`${q.ask}/${q.topic}`);
  }
});

it("never names a chemical or an amount, and gives no advice from an uncertain photo", () => {
  const forbidden = /carbendazim|mancozeb|propiconazole|hexaconazole|chlorpyri|imidacloprid|coragen|bavistin|\d ?(ml|gm?|kg|litre|मिली|ग्राम|ಮಿಲಿ|ಗ್ರಾಂ)(?![\p{L}])/iu;
  for (const { id } of LANGS)
    for (const q of questions) {
      const r = chat.reply(q.text, id, null, { status: "reliable", disease: "red_rot", percent: 91 });
      expect(r.text).not.toMatch(forbidden);
      expect(r.text).not.toContain("{");
    }
  const unsure = { status: "uncertain", disease: "smut", percent: 40 } as const;
  expect(chat.reply("explain my last photo", "en", null, unsure).topic).toBeNull();
  expect(chat.reply("what should i do", "en", null, unsure).choose).toBe(true);
});

it("opens, answers in three languages, keeps the disease and explains a missing microphone", async () => {
  vi.spyOn(ChatEngine, "load").mockResolvedValue(chat);
  Element.prototype.scrollIntoView = vi.fn(() => Promise.resolve()) as never; // as in current Chrome; once blanked the whole site
  const user = userEvent.setup();
  render(<ChatWidget />);
  await user.click(screen.getByRole("button", { name: /Ask/ }));
  const box = await screen.findByRole("textbox", { name: "Your question" });
  const ask = async (q: string) => { await user.type(box, `${q}{Enter}`); };
  await ask("What is red rot?");
  expect(screen.getByText(/Reddish lesions/)).toBeInTheDocument();
  await ask("what should i do");
  expect(screen.getByText(/Split a suspect stalk/)).toBeInTheDocument();
  await ask("ತುಕ್ಕು ರೋಗಕ್ಕೆ ಯಾವ ಔಷಧಿ");
  expect(screen.getByText(/ನಾನು ಔಷಧಿ ಅಥವಾ ಪ್ರಮಾಣ ಹೇಳುವುದಿಲ್ಲ/)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "हिन्दी" }));
  expect(screen.getByText(/^नमस्ते!/)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Ask by voice" })); // jsdom has no speech recognition, like Firefox
  expect(screen.getByText(/Chrome/)).toBeInTheDocument();
});
