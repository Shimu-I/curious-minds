import { useCallback, useEffect, useRef, useState } from "react";
import { Reader } from "./components/Reader";
import { Community, CtaBar, FeatureText, Footer, Header, Hero, Stats } from "./components/Sections";
import { Login } from "./components/Login";
import { useAuth, useLibrary, useTheme } from "./hooks";

export default function App() {
  const [theme, toggleTheme] = useTheme();
  const auth = useAuth();
  const library = useLibrary(auth.ready && !auth.needsLogin);
  const [toast, setToast] = useState<string | null>(null);
  const [pickerAsks, setPickerAsks] = useState(0);
  const timer = useRef<number | undefined>(undefined);

  const notify = useCallback((message: string) => {
    setToast(message);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setToast(null), 5000);
  }, []);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  const start = useCallback(() => setPickerAsks((n) => n + 1), []);

  if (!auth.ready) return <div className="backdrop" aria-hidden="true" />;
  if (auth.needsLogin) {
    return (
      <>
        <div className="backdrop" aria-hidden="true" />
        <Login onLogin={auth.login} />
      </>
    );
  }

  return (
    <>
      <div className="backdrop" aria-hidden="true" />
      <Header theme={theme} toggleTheme={toggleTheme} onStart={start} canSignOut={auth.canSignOut} onSignOut={auth.logout} />
      <main id="home">
        {library.offline && (
          <p className="banner" role="alert">
            TWCM cannot reach its local service. Start it with <code>make run</code>, then reload this page.
          </p>
        )}
        <Hero onStart={start} />
        <section className="features" id="features">
          <FeatureText />
          <div className="stage" id="reader">
            <Reader library={library} notify={notify} openPicker={pickerAsks} />
          </div>
        </section>
        <Stats summary={library.summary} />
        <Community />
        <CtaBar onStart={start} />
      </main>
      <Footer />
      {toast && <div className="toast" role="status">{toast}</div>}
    </>
  );
}
