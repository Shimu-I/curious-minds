import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const paper = { id: "p1", title: "A Paper", authors: null, page_count: 3, reading_status: "unread", file_name: "a.pdf" };
const chunk = { id: 5, section_id: 1, kind: "paragraph", page: 2, page_end: 2, content: "Attention is useful." };

function backend() {
  const notes: Record<string, unknown>[] = [];
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      const method = init?.method ?? "GET";
      calls.push(`${method} ${url}`);
      const ok = (body: unknown, status = 200) => new Response(body === undefined ? null : JSON.stringify(body), { status });
      if (url.startsWith("/papers?")) return ok({ items: [paper], total: 1 });
      if (url === "/summary") return ok({ papers: 1, sections: 1, passages: 1, notes: 0, reading: { unread: 1, reading: 0, understood: 0, revisit: 0 } });
      if (url.endsWith("/processing")) return ok({ status: "done", error: null, warnings: [] });
      if (url.endsWith("/outline")) return ok({ status: "done", warnings: [], sections: [{ id: 1, ordinal: 1, level: 1, title: "Intro", page_start: 1, page_end: 2, chunk_count: 1 }] });
      if (url.endsWith("/sections/1")) return ok({ id: 1, ordinal: 1, level: 1, title: "Intro", page_start: 1, page_end: 2, chunk_count: 1, chunks: [chunk] });
      if (url === "/papers/p1/notes" && method === "GET") return ok({ items: notes });
      if (url === "/papers/p1/notes" && method === "POST") {
        const body = JSON.parse(String(init?.body));
        const made = { id: notes.length + 1, chunk_id: body.chunk_id, kind: body.kind, page: 2, quote: chunk.content, note: body.note ?? "" };
        notes.push(made);
        return ok(made, 201);
      }
      if (url.startsWith("/notes/") && method === "DELETE") {
        notes.length = 0;
        return ok(undefined, 204);
      }
      return ok({}, 404);
    }),
  );
  return calls;
}

afterEach(() => vi.unstubAllGlobals());

async function openSection() {
  localStorage.clear();
  window.location.hash = "#/read";
  const user = userEvent.setup();
  render(<App />);
  await user.click(await screen.findByRole("button", { name: /Intro/ }));
  await screen.findByText(/Attention is useful\./);
  return user;
}

describe("highlights and notes", () => {
  it("highlights a passage and removes the highlight again", async () => {
    const calls = backend();
    const user = await openSection();
    await user.click(screen.getByRole("button", { name: "Highlight" }));
    expect(await screen.findByRole("button", { name: "Remove highlight" })).toHaveAttribute("aria-pressed", "true");
    expect(calls).toContain("POST /papers/p1/notes");
    await user.click(screen.getByRole("button", { name: "Remove highlight" }));
    expect(await screen.findByRole("button", { name: "Highlight" })).toBeInTheDocument();
  });

  it("saves a note, shows it under the passage and in the Notes tab", async () => {
    backend();
    const user = await openSection();
    await user.click(screen.getByRole("button", { name: "Add note" }));
    const save = screen.getByRole("button", { name: "Save note" });
    expect(save).toBeDisabled();
    await user.type(screen.getByLabelText("New note"), "Check the scaling claim");
    await user.click(save);
    expect(await screen.findByText(/Check the scaling claim/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Back to outline" }));
    await user.click(screen.getByRole("tab", { name: /Notes \(1\)/ }));
    expect(await screen.findByText("Attention is useful.")).toBeInTheDocument();
    expect(screen.getByText(/Check the scaling claim/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "page 2" })).toHaveAttribute("href", "/papers/p1/file#page=2");
  });

  it("explains an empty Notes tab", async () => {
    backend();
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("tab", { name: "Notes" }));
    expect(await screen.findByText(/Nothing saved yet/)).toBeInTheDocument();
  });
});
