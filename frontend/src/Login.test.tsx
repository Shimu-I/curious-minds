import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const summary = { papers: 0, sections: 0, passages: 0, notes: 0, reading: { unread: 0, reading: 0, understood: 0, revisit: 0 } };

function server(opts: { enabled: boolean; password?: string }) {
  let signedIn = !opts.enabled;
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      calls.push(url);
      const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
      if (url === "/auth/status") return json({ enabled: opts.enabled, signed_in: signedIn });
      if (url === "/auth/login") {
        const given = JSON.parse(String(init?.body)).password;
        if (given !== opts.password) return json({ detail: { message: "That password is not right." } }, 401);
        signedIn = true;
        return json({ enabled: true, signed_in: true });
      }
      if (url === "/auth/logout") {
        signedIn = false;
        return json({ signed_in: false });
      }
      if (!signedIn) return json({ detail: { code: "login_required", message: "Please sign in." } }, 401);
      if (url.startsWith("/papers?")) return json({ items: [], total: 0 });
      if (url === "/summary") return json(summary);
      return json({}, 404);
    }),
  );
  return { calls, expire: () => (signedIn = false) };
}

afterEach(() => vi.unstubAllGlobals());

describe("sign in", () => {
  it("goes straight to the app when no password is set", async () => {
    server({ enabled: false });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("The World of Curious Minds");
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
  });

  it("asks for the password first and never loads your library before that", async () => {
    const s = server({ enabled: true, password: "secret pass" });
    render(<App />);
    expect(await screen.findByRole("button", { name: "Sign in" })).toBeDisabled();
    expect(s.calls.some((u) => u.startsWith("/papers") || u === "/summary")).toBe(false);
  });

  it("shows an error for a wrong password, then opens the app for the right one", async () => {
    server({ enabled: true, password: "secret pass" });
    const user = userEvent.setup();
    render(<App />);
    await user.type(await screen.findByLabelText("Password"), "wrong one");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("That password is not right.");
    await user.type(screen.getByLabelText("Password"), "secret pass");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Add your first paper")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
  });

  it("returns to the sign-in screen when the session ends", async () => {
    const s = server({ enabled: true, password: "pw pw pw pw" });
    const user = userEvent.setup();
    render(<App />);
    await user.type(await screen.findByLabelText("Password"), "pw pw pw pw");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await screen.findByText("Add your first paper");
    s.expire();
    await user.click(screen.getByRole("button", { name: "Add paper" }));
    window.dispatchEvent(new Event("twcm:signed-out"));
    await waitFor(() => expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument());
  });

  it("signs out from the header", async () => {
    server({ enabled: true, password: "pw pw pw pw" });
    const user = userEvent.setup();
    render(<App />);
    await user.type(await screen.findByLabelText("Password"), "pw pw pw pw");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });
});
