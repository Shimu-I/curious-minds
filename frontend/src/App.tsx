import { useCallback, useEffect, useRef, useState } from "react";
import { Reader } from "./components/Reader";
import {
  Community,
  CtaBar,
  FeatureText,
  Footer,
  Header,
  Hero,
  NotebookPreview,
  Stats,
} from "./components/Sections";
import { Login } from "./components/Login";
import { useAuth, useLibrary, useTheme } from "./hooks";
import { useRoute } from "./router";

export default function App() {
  const [theme, toggleTheme] = useTheme();
  const auth = useAuth();
  const library = useLibrary(auth.ready && !auth.needsLogin);
  const [route, go] = useRoute();
  const [toast, setToast] = useState<string | null>(null);
  const timer = useRef<number | undefined>(undefined);

  const notify = useCallback((message: string) => {
    setToast(message);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setToast(null), 5000);
  }, []);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  // A new page starts at its top; a link inside the home page (#features) scrolls to its section.
  const page = route.page;
  useEffect(() => {
    const id = window.location.hash.slice(1);
    const target = page === "home" && id !== "home" ? document.getElementById(id) : null;
    if (target) target.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [page]);

  useEffect(() => {
    document.documentElement.classList.toggle("page-read", page === "read");
    return () => document.documentElement.classList.remove("page-read");
  }, [page]);

  if (!auth.ready) return <div className="backdrop" aria-hidden="true" />;
  if (auth.needsLogin) {
    return (
      <>
        <div className="backdrop" aria-hidden="true" />
        <Login onLogin={auth.login} />
      </>
    );
  }

  const banner = library.offline && (
    <p className="banner" role="alert">
      TWCM cannot reach its local service. Start it with <code>make run</code>, then reload this page.
    </p>
  );

  return (
    <>
      <div className="backdrop" aria-hidden="true" />
      <Header page={page} theme={theme} toggleTheme={toggleTheme} canSignOut={auth.canSignOut} onSignOut={auth.logout} />
      {page === "read" ? (
        <main className="work" id="notebook">
          {banner}
          <Reader library={library} notify={notify} route={route} go={go} />
        </main>
      ) : (
        <main id="home">
          {banner}
          <Hero />
          <section className="features" id="features">
            <FeatureText />
            <div className="stage">
              <NotebookPreview papers={library.papers} loaded={library.loaded} />
            </div>
          </section>
          <Stats summary={library.summary} />
          <Community />
          <CtaBar />
        </main>
      )}
      <Footer />
      {toast && <div className="toast" role="status">{toast}</div>}
    </>
  );
}
