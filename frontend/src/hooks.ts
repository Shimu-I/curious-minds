import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import type { Paper, Summary } from "./types";

export type Theme = "dark" | "light";

export function useTheme(): [Theme, () => void] {
  const [theme, setTheme] = useState<Theme>(() =>
    document.documentElement.dataset.theme === "light" ? "light" : "dark",
  );
  const toggle = useCallback(() => {
    setTheme((current) => {
      const next: Theme = current === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      try {
        localStorage.setItem("twcm-theme", next);
      } catch {
        /* storage can be blocked; the choice then lasts for this visit only */
      }
      return next;
    });
  }, []);
  return [theme, toggle];
}

const EMPTY: Summary = {
  papers: 0,
  sections: 0,
  passages: 0,
  notes: 0,
  reading: { unread: 0, reading: 0, understood: 0, revisit: 0 },
};

export interface Library {
  papers: Paper[];
  summary: Summary;
  loaded: boolean;
  offline: boolean;
  refresh: () => Promise<void>;
}

export function useLibrary(): Library {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [summary, setSummary] = useState<Summary>(EMPTY);
  const [loaded, setLoaded] = useState(false);
  const [offline, setOffline] = useState(false);
  const alive = useRef(true);

  const refresh = useCallback(async () => {
    try {
      const [list, sum] = await Promise.all([api.papers(), api.summary()]);
      if (!alive.current) return;
      setPapers(list.items);
      setSummary(sum);
      setOffline(false);
    } catch {
      if (alive.current) setOffline(true);
    } finally {
      if (alive.current) setLoaded(true);
    }
  }, []);

  useEffect(() => {
    alive.current = true;
    void refresh();
    return () => {
      alive.current = false;
    };
  }, [refresh]);

  return { papers, summary, loaded, offline, refresh };
}
