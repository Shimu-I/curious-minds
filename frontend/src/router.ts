import { useCallback, useEffect, useState } from "react";

export type Tab = "overview" | "figures" | "notes";
const TABS: Tab[] = ["overview", "figures", "notes"];

export interface Route {
  page: "home" | "read";
  paperId?: string;
  tab: Tab;
  sectionId?: number;
}

export interface ReadTarget {
  paperId?: string;
  tab?: Tab;
  sectionId?: number;
}

const READ = "#/read";

/** Turns a URL hash into a route. Anything that is not the notebook is the home page. */
export function parseHash(hash: string): Route {
  if (hash !== READ && !hash.startsWith(`${READ}/`)) return { page: "home", tab: "overview" };
  const [paperId, tabPart, sectionPart] = hash.slice(READ.length).split("/").filter(Boolean);
  const tab = TABS.find((t) => t === tabPart) ?? "overview";
  const n = Number(sectionPart);
  return {
    page: "read",
    paperId: paperId ? decodeURIComponent(paperId) : undefined,
    tab,
    sectionId: Number.isInteger(n) && n > 0 ? n : undefined,
  };
}

export function readHash(target: ReadTarget = {}): string {
  if (!target.paperId) return READ;
  let hash = `${READ}/${encodeURIComponent(target.paperId)}/${target.tab ?? "overview"}`;
  if (target.sectionId) hash += `/${target.sectionId}`;
  return hash;
}

export function useRoute(): [Route, (target: ReadTarget, replace?: boolean) => void] {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash));

  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  const go = useCallback((target: ReadTarget, replace = false) => {
    const hash = readHash(target);
    if (hash === window.location.hash) return;
    if (replace) {
      window.history.replaceState(null, "", hash);
      setRoute(parseHash(hash));
    } else {
      window.location.hash = hash; // adds a history entry, so the back button works
    }
  }, []);

  return [route, go];
}

const KEY = "twcm-position";

export interface Position {
  paperId: string;
  tab: Tab;
  sectionId?: number;
}

export function loadPosition(): Position | null {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? "null") as Partial<Position> | null;
    if (!raw || typeof raw.paperId !== "string") return null;
    const tab = TABS.find((t) => t === raw.tab) ?? "overview";
    const sectionId = Number.isInteger(raw.sectionId) && (raw.sectionId as number) > 0 ? raw.sectionId : undefined;
    return { paperId: raw.paperId, tab, sectionId };
  } catch {
    return null;
  }
}

export function savePosition(position: Position): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(position));
  } catch {
    /* storage can be blocked; the place is then simply not remembered */
  }
}
