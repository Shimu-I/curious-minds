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
  window.location.hash = "#/read";
  localStorage.clear();
});
afterEach(() => vi.unstubAllGlobals());

describe("notebook page", () => {
  it("invites the first upload when the library is empty", async () => {
    route({ "/papers?": { items: [], total: 0 }, "/summary": summary(0) });
    render(<App />);
    expect(await screen.findByText("Add your first paper")).toBeInTheDocument();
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
    window.location.hash = "";
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("down")));
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("make run");
  });

  it("shows real library counts in the stats bar", async () => {
    window.location.hash = "";
    route({ "/papers?": { items: [], total: 0 }, "/summary": summary(4) });
    render(<App />);
    expect(await screen.findByText("40")).toBeInTheDocument();
    expect(screen.getByText("Papers in your library").previousSibling).toHaveTextContent("4");
  });
});

describe("home page", () => {
  beforeEach(() => {
    window.location.hash = "";
  });

  it("is a landing page with a preview, not the reader", async () => {
    route({ "/papers?": { items: [paper], total: 1 }, "/summary": summary(1) });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("The World of Curious Minds");
    expect(await screen.findByRole("link", { name: /Attention Is All You Need/ })).toHaveAttribute("href", "#/read/p1");
    expect(screen.getByRole("link", { name: "Open notebook" })).toHaveAttribute("href", "#/read");
    expect(screen.getByRole("link", { name: "Start Exploring" })).toHaveAttribute("href", "#/read");
    expect(screen.queryByLabelText("Choose a paper")).toBeNull();
  });

  it("opens the notebook as its own page when a link is followed", async () => {
    route({ "/papers?": { items: [], total: 0 }, "/summary": summary(0) });
    render(<App />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("link", { name: "Start Exploring" }));
    expect(await screen.findByText("Add your first paper")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { level: 1 })).toBeNull();
    expect(screen.getByRole("link", { name: "Notebook" })).toHaveAttribute("aria-current", "page");
  });
});

describe("place in the notebook", () => {
  const two = { ...paper, id: "p2", title: "Second Paper" };
  const base = {
    "/papers?": { items: [paper, two], total: 2 },
    "/summary": summary(2),
    "/papers/p1/processing": { status: "done", error: null, warnings: [] },
    "/papers/p2/processing": { status: "done", error: null, warnings: [] },
    "/papers/p1/outline": { status: "done", warnings: [], sections: [{ id: 1, ordinal: 1, level: 1, title: "Intro", page_start: 1, page_end: 2, chunk_count: 1 }] },
    "/papers/p2/outline": { status: "done", warnings: [], sections: [{ id: 7, ordinal: 1, level: 1, title: "Results", page_start: 1, page_end: 2, chunk_count: 1 }] },
    "/papers/p1/sections/1": {
      id: 1, ordinal: 1, level: 1, title: "Intro", page_start: 1, page_end: 2, chunk_count: 1,
      chunks: [{ id: 10, section_id: 1, kind: "paragraph", page: 1, page_end: 1, content: "Intro text." }],
    },
    "/papers/p2/sections/7": {
      id: 7, ordinal: 1, level: 1, title: "Results", page_start: 1, page_end: 2, chunk_count: 1,
      chunks: [{ id: 70, section_id: 7, kind: "paragraph", page: 1, page_end: 1, content: "Results are good." }],
    },
  };

  it("opens the first paper when nothing is remembered and puts it in the address", async () => {
    route(base);
    render(<App />);
    expect(await screen.findByRole("button", { name: /Intro/ })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/read/p1/overview");
  });

  it("opens a section from a link and keeps it in the address", async () => {
    window.location.hash = "#/read/p2/overview/7";
    route(base);
    render(<App />);
    expect(await screen.findByText(/Results are good\./)).toBeInTheDocument();
  });

  it("puts each opened section in the address and returns to the outline", async () => {
    route(base);
    render(<App />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: /Intro/ }));
    expect(window.location.hash).toBe("#/read/p1/overview/1");
    await user.click(await screen.findByRole("button", { name: "Back to outline" }));
    expect(window.location.hash).toBe("#/read/p1/overview");
  });

  it("returns to the remembered paper and section", async () => {
    localStorage.setItem("twcm-position", JSON.stringify({ paperId: "p2", tab: "overview", sectionId: 7 }));
    route(base);
    render(<App />);
    expect(await screen.findByText(/Results are good\./)).toBeInTheDocument();
    expect(window.location.hash).toBe("#/read/p2/overview/7");
  });

  it("falls back to the first paper when the one in the address is gone", async () => {
    window.location.hash = "#/read/missing/overview";
    route(base);
    render(<App />);
    expect(await screen.findByRole("button", { name: /Intro/ })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/read/p1/overview");
  });

  it("goes back to the outline when the section in the address does not exist", async () => {
    window.location.hash = "#/read/p1/overview/99";
    route(base);
    render(<App />);
    expect(await screen.findByRole("button", { name: /Intro/ })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/read/p1/overview");
  });

  it("saves where the reader is", async () => {
    window.location.hash = "#/read/p2/overview/7";
    route(base);
    render(<App />);
    await screen.findByText(/Results are good\./);
    expect(JSON.parse(localStorage.getItem("twcm-position") ?? "null")).toEqual({ paperId: "p2", tab: "overview", sectionId: 7 });
  });
});
