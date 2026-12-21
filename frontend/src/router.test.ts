import { beforeEach, describe, expect, it } from "vitest";
import { loadPosition, parseHash, readHash, savePosition } from "./router";

describe("routes", () => {
  it("treats anything but the notebook as the home page", () => {
    expect(parseHash("").page).toBe("home");
    expect(parseHash("#features").page).toBe("home");
    expect(parseHash("#/reader").page).toBe("home");
  });

  it("reads the paper, tab and section from the address", () => {
    expect(parseHash("#/read")).toEqual({ page: "read", paperId: undefined, tab: "overview", sectionId: undefined });
    expect(parseHash("#/read/abc/notes/12")).toEqual({ page: "read", paperId: "abc", tab: "notes", sectionId: 12 });
  });

  it("ignores a tab or section it does not know", () => {
    const r = parseHash("#/read/abc/nonsense/-3");
    expect(r.tab).toBe("overview");
    expect(r.sectionId).toBeUndefined();
  });

  it("builds addresses that read back the same", () => {
    const target = { paperId: "a b", tab: "figures" as const, sectionId: 4 };
    expect(parseHash(readHash(target))).toMatchObject({ page: "read", ...target });
    expect(readHash({})).toBe("#/read");
  });
});

describe("remembered position", () => {
  beforeEach(() => localStorage.clear());

  it("round-trips and drops damaged data", () => {
    expect(loadPosition()).toBeNull();
    savePosition({ paperId: "p", tab: "notes", sectionId: 3 });
    expect(loadPosition()).toEqual({ paperId: "p", tab: "notes", sectionId: 3 });
    localStorage.setItem("twcm-position", "{not json");
    expect(loadPosition()).toBeNull();
    localStorage.setItem("twcm-position", JSON.stringify({ paperId: 5 }));
    expect(loadPosition()).toBeNull();
  });
});
