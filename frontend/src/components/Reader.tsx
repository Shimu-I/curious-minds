import { useCallback, useEffect, useRef, useState } from "react";
import type { DragEvent } from "react";
import { api } from "../api";
import type { Library } from "../hooks";
import type {
  Chunk,
  Note,
  Outline,
  Paper,
  Processing,
  ReadingStatus,
  Section,
} from "../types";
import { loadPosition, savePosition } from "../router";
import type { ReadTarget, Route, Tab } from "../router";
import { Icon, Leaf } from "./Icon";

const STATUS_LABEL: Record<ReadingStatus, string> = {
  unread: "Unread",
  reading: "Reading",
  understood: "Understood",
  revisit: "Revisit",
};

export interface NoteActions {
  notes: Note[];
  toggleHighlight: (chunk: Chunk) => void;
  addNote: (chunk: Chunk, text: string) => Promise<boolean>;
  editNote: (id: number, text: string) => Promise<boolean>;
  removeNote: (id: number) => void;
}

interface Props {
  library: Library;
  notify: (message: string) => void;
  route: Route;
  go: (target: ReadTarget, replace?: boolean) => void;
}

export function Reader({ library, notify, route, go }: Props) {
  const { papers, summary } = library;
  const fileIn = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [processing, setProcessing] = useState<Processing | null>(null);
  const [outline, setOutline] = useState<Outline | null>(null);
  const [captions, setCaptions] = useState<Chunk[] | null>(null);
  const [section, setSection] = useState<Section | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [notes, setNotes] = useState<Note[]>([]);

  const paper: Paper | undefined = papers.find((p) => p.id === route.paperId);
  const paperId = paper?.id;
  const tab = route.tab;
  const sectionId = route.sectionId;
  const latest = useRef({ tab, go, notify });
  latest.current = { tab, go, notify };

  // Opening the notebook without a paper in the address resumes where the reader left off.
  useEffect(() => {
    if (!library.loaded || papers.length === 0 || paper) return;
    const saved = loadPosition();
    const resume = saved ? papers.find((p) => p.id === saved.paperId) : undefined;
    if (resume && saved && !route.paperId) {
      go({ paperId: resume.id, tab: saved.tab, sectionId: saved.sectionId }, true);
    } else {
      go({ paperId: (resume ?? papers[0]).id }, true);
    }
  }, [library.loaded, papers, paper, route.paperId, go]);

  // Remember the place so the next visit opens right here.
  useEffect(() => {
    if (paperId) savePosition({ paperId, tab, sectionId });
  }, [paperId, tab, sectionId]);

  // Follow the selected paper until it is split into sections.
  useEffect(() => {
    setProcessing(null);
    setOutline(null);
    setCaptions(null);
    setLoadError(null);
    if (!paperId) return;
    let cancelled = false;
    let timer: number | undefined;

    const check = async () => {
      try {
        const state = await api.processing(paperId);
        if (cancelled) return;
        setProcessing(state);
        if (state.status === "done") {
          const o = await api.outline(paperId);
          if (!cancelled) setOutline(o);
        } else if (state.status === "pending" || state.status === "processing") {
          timer = window.setTimeout(check, 700);
        }
      } catch (err) {
        if (!cancelled) setLoadError(err instanceof Error ? err.message : "Could not load the paper.");
      }
    };
    void check();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [paperId]);

  // The section in the address is the section on screen.
  useEffect(() => {
    setSection(null);
    if (!paperId || !sectionId) return;
    let cancelled = false;
    api
      .section(paperId, sectionId)
      .then((s) => !cancelled && setSection(s))
      .catch((err: unknown) => {
        if (cancelled) return;
        latest.current.notify(err instanceof Error ? err.message : "Could not open that section.");
        latest.current.go({ paperId, tab: latest.current.tab }, true);
      });
    return () => {
      cancelled = true;
    };
  }, [paperId, sectionId]);

  useEffect(() => {
    setNotes([]);
    if (!paperId) return;
    let cancelled = false;
    api
      .notes(paperId)
      .then((r) => !cancelled && setNotes(r.items))
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [paperId]);

  const noteActions: NoteActions = {
    notes,
    toggleHighlight: async (chunk) => {
      if (!paperId) return;
      try {
        const existing = notes.find((n) => n.kind === "highlight" && n.chunk_id === chunk.id);
        if (existing) {
          await api.deleteNote(existing.id);
          setNotes((all) => all.filter((n) => n.id !== existing.id));
        } else {
          const added = await api.addNote(paperId, { kind: "highlight", chunk_id: chunk.id });
          setNotes((all) => [...all, added]);
        }
      } catch (err) {
        notify(err instanceof Error ? err.message : "Could not save that.");
      }
    },
    addNote: async (chunk, text) => {
      if (!paperId) return false;
      try {
        const added = await api.addNote(paperId, { kind: "note", chunk_id: chunk.id, note: text });
        setNotes((all) => [...all, added]);
        return true;
      } catch (err) {
        notify(err instanceof Error ? err.message : "Could not save that.");
        return false;
      }
    },
    editNote: async (id, text) => {
      try {
        const saved = await api.editNote(id, text);
        setNotes((all) => all.map((n) => (n.id === id ? saved : n)));
        return true;
      } catch (err) {
        notify(err instanceof Error ? err.message : "Could not save that.");
        return false;
      }
    },
    removeNote: async (id) => {
      try {
        await api.deleteNote(id);
        setNotes((all) => all.filter((n) => n.id !== id));
      } catch (err) {
        notify(err instanceof Error ? err.message : "Could not remove that.");
      }
    },
  };

  useEffect(() => {
    if (tab !== "figures" || !paperId || captions) return;
    let cancelled = false;
    api
      .captions(paperId)
      .then((r) => !cancelled && setCaptions(r.items))
      .catch((e: unknown) => !cancelled && setLoadError(e instanceof Error ? e.message : "Failed."));
    return () => {
      cancelled = true;
    };
  }, [tab, paperId, captions]);

  const upload = useCallback(
    async (file: File | undefined) => {
      if (!file) return;
      setBusy("Adding your paper…");
      try {
        const added = await api.upload(file);
        await library.refresh();
        go({ paperId: added.id });
        notify("Paper added. Splitting it into sections now.");
      } catch (err) {
        notify(err instanceof Error ? err.message : "Could not add that file.");
      } finally {
        setBusy(null);
        if (fileIn.current) fileIn.current.value = "";
      }
    },
    [library, notify, go],
  );

  const openSection = (id: number) => {
    if (paperId) go({ paperId, tab: "overview", sectionId: id });
  };

  const changeStatus = async (value: ReadingStatus) => {
    if (!paperId) return;
    try {
      await api.setStatus(paperId, value);
      await library.refresh();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Could not save that.");
    }
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    void upload(e.dataTransfer.files[0]);
  };

  const total = summary.papers;
  const pct = total ? Math.round((summary.reading.understood / total) * 100) : 0;

  return (
    <div className="window flat" id="win">
      <div className="win-bar" aria-hidden="true">
        <i />
        <i />
        <i />
      </div>
      <div className="win-body">
        <aside className="side" aria-label="Workspace">
          <div className="side-brand">
            <Leaf className="leaf" />
            <b>TWCM</b>
          </div>
          <ul>
            <li className="on">
              <Icon name="book" />
              Notebook
            </li>
            <li className="soon" title="Coming later">
              <Icon name="graph" />
              Connections
            </li>
            <li className="soon" title="Coming later">
              <Icon name="people" />
              Community
            </li>
            <li className="soon" title="Coming later">
              <Icon name="grid" />
              Dashboard
            </li>
          </ul>
          <div className="progress" aria-live="polite">
            <small>Reading Progress</small>
            <div className="prog-row">
              <strong>{pct}%</strong>
              <span className="donut" style={{ ["--p" as string]: pct }} role="img" aria-label={`${pct} percent of papers understood`} />
            </div>
            <small>Papers marked understood</small>
          </div>
        </aside>

        <section className="doc" aria-label="Paper reader">
          <div className="doc-top">
            <label className="pick">
              <span className="sr">Choose a paper</span>
              <select
                value={paper?.id ?? ""}
                onChange={(e) => go({ paperId: e.target.value })}
                disabled={papers.length === 0}
              >
                {papers.length === 0 && <option value="">No papers yet</option>}
                {papers.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </select>
            </label>
            <button className="add" type="button" onClick={() => fileIn.current?.click()} disabled={busy !== null}>
              <Icon name="plus" /> Add paper
            </button>
            <input
              ref={fileIn}
              type="file"
              accept="application/pdf,.pdf"
              hidden
              onChange={(e) => void upload(e.target.files?.[0])}
              aria-label="Choose a PDF"
            />
          </div>

          <div
            className={`sheet${dragging ? " drag" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            {busy && <p className="state" role="status">{busy}</p>}
            {!busy && !paper && papers.length > 0 && <p className="state" role="status">Opening your paper…</p>}
            {!busy && !paper && papers.length === 0 && library.loaded && (
              <div className="drop">
                <Icon name="doc" />
                <h3>Add your first paper</h3>
                <p>Drop a PDF here or choose one. It stays on this computer and is split into sections you can jump between.</p>
                <button className="btn solid small" type="button" onClick={() => fileIn.current?.click()}>
                  Choose a PDF
                </button>
              </div>
            )}
            {!busy && paper && (
              <PaperView
                paper={paper}
                tab={tab}
                setTab={(t) => go({ paperId: paper.id, tab: t })}
                processing={processing}
                outline={outline}
                captions={captions}
                section={section}
                sectionPending={sectionId !== undefined && !section}
                error={loadError}
                onOpenSection={openSection}
                onBack={() => go({ paperId: paper.id, tab })}
                onStatus={changeStatus}
                noteActions={noteActions}
              />
            )}
          </div>
        </section>

        <aside className="assist" aria-label="Research assistant">
          <h3>
            <Icon name="spark" />
            Research Assistant
          </h3>
          <p className="bubble q">Explain this section in simple terms.</p>
          <p className="bubble a">
            Answers drawn only from your paper arrive in a later update, running on your own computer.
          </p>
          <div className="ask">
            <input type="text" placeholder="Ask a question…" disabled aria-label="Ask a question (coming later)" />
            <button type="button" disabled aria-label="Send">
              <Icon name="send" />
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}

interface ViewProps {
  paper: Paper;
  tab: Tab;
  setTab: (t: Tab) => void;
  processing: Processing | null;
  outline: Outline | null;
  captions: Chunk[] | null;
  section: Section | null;
  sectionPending: boolean;
  error: string | null;
  onOpenSection: (id: number) => void;
  onBack: () => void;
  onStatus: (s: ReadingStatus) => void;
  noteActions: NoteActions;
}

function PaperView(p: ViewProps) {
  const { paper, processing, outline } = p;
  const working = !processing || processing.status === "pending" || processing.status === "processing";
  return (
    <>
      <div className="sheet-head">
        <h3>{paper.title}</h3>
        <label className="status">
          <span className="sr">Reading status</span>
          <select value={paper.reading_status} onChange={(e) => p.onStatus(e.target.value as ReadingStatus)}>
            {(Object.keys(STATUS_LABEL) as ReadingStatus[]).map((s) => (
              <option key={s} value={s}>
                {STATUS_LABEL[s]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="tabs" role="tablist" aria-label="Paper views">
        <button role="tab" aria-selected={p.tab === "overview"} className={p.tab === "overview" ? "on" : ""} onClick={() => p.setTab("overview")}>
          Overview
        </button>
        <button role="tab" disabled title="Coming later">Key Ideas</button>
        <button role="tab" aria-selected={p.tab === "figures"} className={p.tab === "figures" ? "on" : ""} onClick={() => p.setTab("figures")}>
          Figures
        </button>
        <button role="tab" aria-selected={p.tab === "notes"} className={p.tab === "notes" ? "on" : ""} onClick={() => p.setTab("notes")}>
          Notes{p.noteActions.notes.length > 0 ? ` (${p.noteActions.notes.length})` : ""}
        </button>
      </div>

      <div className="sheet-body">
        {p.error && <p className="state err" role="alert">{p.error}</p>}
        {!p.error && working && <p className="state" role="status">Splitting the paper into sections…</p>}
        {!p.error && processing?.status === "failed" && (
          <p className="state err" role="alert">{processing.error ?? "This paper could not be split into sections."}</p>
        )}
        {!p.error && p.sectionPending && <p className="state" role="status">Opening the section…</p>}
        {!p.error && outline && p.tab === "overview" && !p.section && !p.sectionPending && (
          <>
            <p className="meta">
              {paper.page_count} pages, {outline.sections.length} sections
            </p>
            {outline.warnings.length > 0 && (
              <p className="note">Some parts may be incomplete: {outline.warnings.join(", ").replace(/_/g, " ")}.</p>
            )}
            <ol className="outline">
              {outline.sections.map((s) => (
                <li key={s.id} style={{ paddingLeft: `${(Math.min(s.level, 3) - 1) * 14}px` }}>
                  <button type="button" onClick={() => p.onOpenSection(s.id)}>
                    <span className="t">{s.title}</span>
                    <span className="pg">p. {s.page_start}</span>
                  </button>
                </li>
              ))}
            </ol>
          </>
        )}
        {!p.error && p.section && p.tab === "overview" && (
          <div className="section-view">
            <button className="back" type="button" onClick={p.onBack}>
              Back to outline
            </button>
            <h4>{p.section.title}</h4>
            {p.section.chunks.length === 0 && <p className="meta">This section has no passages.</p>}
            {p.section.chunks.map((c) => (
              <Passage key={c.id} chunk={c} paperId={paper.id} actions={p.noteActions} />
            ))}
          </div>
        )}
        {!p.error && outline && p.tab === "notes" && <NotesTab paperId={paper.id} actions={p.noteActions} />}
        {!p.error && outline && p.tab === "figures" && (
          <div className="section-view">
            {p.captions === null && <p className="state" role="status">Loading figures…</p>}
            {p.captions?.length === 0 && <p className="meta">No figure or table captions were found in this paper.</p>}
            {p.captions?.map((c) => <Passage key={c.id} chunk={c} paperId={paper.id} actions={p.noteActions} />)}
          </div>
        )}
      </div>
    </>
  );
}

function NotesTab({ paperId, actions }: { paperId: string; actions: NoteActions }) {
  if (actions.notes.length === 0) {
    return (
      <p className="meta">
        Nothing saved yet. Open a section, then highlight a passage or add a note. Everything stays on this computer.
      </p>
    );
  }
  return (
    <ul className="notes-list">
      {actions.notes.map((n) => (
        <li key={n.id}>
          <blockquote className={n.kind === "highlight" ? "hl" : ""}>{n.quote}</blockquote>
          {n.kind === "note" && <EditableNote note={n} actions={actions} />}
          <div className="note-meta">
            <a href={api.fileUrl(paperId, n.page)} target="_blank" rel="noreferrer">page {n.page}</a>
            <span>{n.kind === "highlight" ? "Highlight" : "Note"}</span>
            <button type="button" onClick={() => actions.removeNote(n.id)}>Remove</button>
          </div>
        </li>
      ))}
    </ul>
  );
}

function EditableNote({ note, actions }: { note: Note; actions: NoteActions }) {
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(note.note);
  if (!editing) {
    return (
      <p className="note-text">
        {note.note}{" "}
        <button className="link" type="button" onClick={() => { setText(note.note); setEditing(true); }}>Edit</button>
      </p>
    );
  }
  return (
    <form
      className="note-form"
      onSubmit={async (e) => {
        e.preventDefault();
        if (await actions.editNote(note.id, text)) setEditing(false);
      }}
    >
      <label className="sr" htmlFor={`edit-${note.id}`}>Note text</label>
      <textarea id={`edit-${note.id}`} value={text} onChange={(e) => setText(e.target.value)} rows={3} maxLength={5000} autoFocus />
      <div>
        <button className="btn solid small" type="submit" disabled={!text.trim()}>Save</button>
        <button className="link" type="button" onClick={() => setEditing(false)}>Cancel</button>
      </div>
    </form>
  );
}

function Passage({ chunk, paperId, actions }: { chunk: Chunk; paperId: string; actions: NoteActions }) {
  const [composing, setComposing] = useState(false);
  const [text, setText] = useState("");
  const mine = actions.notes.filter((n) => n.chunk_id === chunk.id);
  const highlighted = mine.some((n) => n.kind === "highlight");
  const typed = mine.filter((n) => n.kind === "note");
  return (
    <div className={`passage ${chunk.kind}${highlighted ? " hl" : ""}`}>
      <p>
        {chunk.content}{" "}
        <a href={api.fileUrl(paperId, chunk.page)} target="_blank" rel="noreferrer">
          page {chunk.page}
        </a>
      </p>
      <div className="p-actions">
        <button type="button" aria-pressed={highlighted} onClick={() => actions.toggleHighlight(chunk)}>
          {highlighted ? "Remove highlight" : "Highlight"}
        </button>
        <button type="button" onClick={() => setComposing((v) => !v)}>Add note</button>
      </div>
      {typed.map((n) => (
        <div className="own-note" key={n.id}>
          <EditableNote note={n} actions={actions} />
          <button className="link" type="button" onClick={() => actions.removeNote(n.id)}>Remove</button>
        </div>
      ))}
      {composing && (
        <form
          className="note-form"
          onSubmit={async (e) => {
            e.preventDefault();
            if (await actions.addNote(chunk, text)) {
              setText("");
              setComposing(false);
            }
          }}
        >
          <label className="sr" htmlFor={`new-${chunk.id}`}>New note</label>
          <textarea id={`new-${chunk.id}`} value={text} onChange={(e) => setText(e.target.value)} rows={3} maxLength={5000} placeholder="What should you remember about this?" autoFocus />
          <div>
            <button className="btn solid small" type="submit" disabled={!text.trim()}>Save note</button>
            <button className="link" type="button" onClick={() => setComposing(false)}>Cancel</button>
          </div>
        </form>
      )}
    </div>
  );
}
