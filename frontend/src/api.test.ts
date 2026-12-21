import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "./api";

afterEach(() => vi.restoreAllMocks());

describe("api", () => {
  it("turns an error body into a readable message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: { message: "That file is not a PDF." } }), { status: 415 }),
      ),
    );
    await expect(api.papers()).rejects.toThrow("That file is not a PDF.");
  });

  it("explains when the service cannot be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fail")));
    await expect(api.summary()).rejects.toBeInstanceOf(ApiError);
    await expect(api.summary()).rejects.toThrow(/Cannot reach TWCM/);
  });

  it("announces when the session has ended, but not for a wrong password", async () => {
    const heard = vi.fn();
    window.addEventListener("twcm:signed-out", heard);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("{}", { status: 401 })));
    await expect(api.papers()).rejects.toThrow();
    expect(heard).toHaveBeenCalledTimes(1);
    await expect(api.login("x")).rejects.toThrow();
    expect(heard).toHaveBeenCalledTimes(1);
    window.removeEventListener("twcm:signed-out", heard);
  });

  it("links a passage to its page in the original PDF", () => {
    expect(api.fileUrl("abc", 7)).toBe("/papers/abc/file#page=7");
    expect(api.fileUrl("abc")).toBe("/papers/abc/file");
  });
});
