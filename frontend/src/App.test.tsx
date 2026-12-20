import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const summary = (papers: number) => ({
  papers,
  sections: papers * 3,
  passages: papers * 10,
  reading: { unread: papers, reading: 0, understood: 0, revisit: 0 },
});

const paper = {
  id: "p1",
  title: "Attention Is All You Need",
  authors: null,
  page_count: 15,
  reading_status: "unread",
  file_name: "a.pdf",
};

function route(table: Record<string, unknown>) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      const key = Object.keys(table).find((k) => url.startsWith(k));
      if (!key) return new Response("{}", { status: 404 });
      return new Response(JSON.stringify(table[key]), { status: 200 });
    }),
  );
}

beforeEach(() => {
  window.HTMLElement.prototype.scrollIntoView = vi.fn();
});
afterEach(() => vi.unstubAllGlobals());

describe("home page", () => {
  it("invites the first upload when the library is empty", async () => {
    route({ "/papers?": { items: [], total: 0 }, "/summary": summary(0) });
    render(<App />);
    expect(await screen.findByText("Add your first paper")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("The World of Curious Minds");
  });

  it("shows the real outline of the selected paper and opens a section", async () => {
    route({
      "/papers?": { items: [paper], total: 1 },
      "/summary": summary(1),
      "/papers/p1/processing": { status: "done", error: null, warnings: [], section_count: 2, chunk_count: 3 },
      "/papers/p1/outline": {
        status: "done",
        warnings: [],
        sections: [
          { id: 1, ordinal: 1, level: 1, title: "Introduction", page_start: 1, page_end: 2, chunk_count: 1 },
          { id: 2, ordinal: 2, level: 1, title: "Method", page_start: 3, page_end: 4, chunk_count: 1 },
        ],
      },
      "/papers/p1/sections/2": {
        id: 2, ordinal: 2, level: 1, title: "Method", page_start: 3, page_end: 4, chunk_count: 1,
        chunks: [{ id: 9, section_id: 2, kind: "paragraph", page: 3, page_end: 3, content: "We use attention." }],
      },
    });
    render(<App />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /Method/ }));
    expect(await screen.findByText(/We use attention\./)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "page 3" })).toHaveAttribute("href", "/papers/p1/file#page=3");
    await user.click(screen.getByRole("button", { name: "Back to outline" }));
    expect(await screen.findByRole("button", { name: /Introduction/ })).toBeInTheDocument();
  });

  it("never renders paper text as HTML", async () => {
    route({
      "/papers?": { items: [{ ...paper, title: "<img src=x onerror=alert(1)>" }], total: 1 },
      "/summary": summary(1),
      "/papers/p1/processing": { status: "pending", error: null, warnings: [] },
    });
    const { container } = render(<App />);
    await waitFor(() => expect(screen.getByText("Splitting the paper into sections…")).toBeInTheDocument());
    expect(container.querySelector("img[src='x']")).toBeNull();
  });

  it("says so when the local service is not running", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("down")));
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("make run");
  });

  it("shows real library counts in the stats bar", async () => {
    route({ "/papers?": { items: [], total: 0 }, "/summary": summary(4) });
    render(<App />);
    expect(await screen.findByText("40")).toBeInTheDocument();
    expect(screen.getByText("Papers in your library").previousSibling).toHaveTextContent("4");
  });
});
