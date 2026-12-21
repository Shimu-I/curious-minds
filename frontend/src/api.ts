import type {
  ChunkList,
  Note,
  Outline,
  Paper,
  PaperList,
  Processing,
  ReadingStatus,
  Section,
  Summary,
} from "./types";

export class ApiError extends Error {}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("Cannot reach TWCM. Check that the app is still running.");
  }
  if (res.status === 401 && !path.startsWith("/auth/")) {
    window.dispatchEvent(new Event("twcm:signed-out"));
  }
  if (!res.ok) {
    let message = "Something went wrong. Try again.";
    try {
      const body = (await res.json()) as { detail?: { message?: string } | string };
      if (typeof body.detail === "string") message = body.detail;
      else if (body.detail?.message) message = body.detail.message;
    } catch {
      /* keep the default message */
    }
    throw new ApiError(message);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export interface AuthStatus {
  enabled: boolean;
  signed_in: boolean;
}

export const api = {
  authStatus: () => call<AuthStatus>("/auth/status"),
  login: (password: string) =>
    call<AuthStatus>("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    }),
  logout: () => call<unknown>("/auth/logout", { method: "POST" }),
  summary: () => call<Summary>("/summary"),
  papers: () => call<PaperList>("/papers?limit=100"),
  upload(file: File): Promise<Paper> {
    const form = new FormData();
    form.append("file", file);
    return call<Paper>("/papers", { method: "POST", body: form });
  },
  processing: (id: string) => call<Processing>(`/papers/${id}/processing`),
  outline: (id: string) => call<Outline>(`/papers/${id}/outline`),
  section: (id: string, sectionId: number) => call<Section>(`/papers/${id}/sections/${sectionId}`),
  captions: (id: string) => call<ChunkList>(`/papers/${id}/chunks?kind=caption&limit=200`),
  setStatus: (id: string, reading_status: ReadingStatus) =>
    call<Paper>(`/papers/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reading_status }),
    }),
  notes: (id: string) => call<{ items: Note[] }>(`/papers/${id}/notes`),
  addNote: (id: string, body: { kind: "highlight" | "note"; chunk_id: number; note?: string }) =>
    call<Note>(`/papers/${id}/notes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  editNote: (noteId: number, note: string) =>
    call<Note>(`/notes/${noteId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ note }),
    }),
  deleteNote: (noteId: number) => call<void>(`/notes/${noteId}`, { method: "DELETE" }),
  fileUrl: (id: string, page?: number) => `/papers/${id}/file${page ? `#page=${page}` : ""}`,
};
