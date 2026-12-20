export type ReadingStatus = "unread" | "reading" | "understood" | "revisit";

export interface Paper {
  id: string;
  title: string;
  authors: string | null;
  page_count: number;
  reading_status: ReadingStatus;
  file_name: string;
}

export interface PaperList {
  items: Paper[];
  total: number;
}

export type ProcessingStatus = "not_started" | "pending" | "processing" | "done" | "failed";

export interface Processing {
  status: ProcessingStatus;
  error: string | null;
  warnings: string[];
  detected_title: string | null;
  section_count: number;
  chunk_count: number;
}

export interface OutlineItem {
  id: number;
  ordinal: number;
  level: number;
  title: string;
  page_start: number;
  page_end: number;
  chunk_count: number;
}

export interface Outline {
  status: ProcessingStatus;
  warnings: string[];
  sections: OutlineItem[];
}

export type ChunkKind = "paragraph" | "caption" | "reference";

export interface Chunk {
  id: number;
  section_id: number;
  kind: ChunkKind;
  page: number;
  page_end: number;
  content: string;
}

export interface Section extends OutlineItem {
  chunks: Chunk[];
}

export interface ChunkList {
  items: Chunk[];
  total: number;
}

export interface Note {
  id: number;
  chunk_id: number | null;
  kind: "highlight" | "note";
  page: number;
  quote: string;
  note: string;
}

export interface Summary {
  papers: number;
  sections: number;
  passages: number;
  notes: number;
  reading: Record<ReadingStatus, number>;
}

export interface ApiErrorBody {
  detail?: { message?: string } | string;
}
