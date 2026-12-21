import type { ReactNode } from "react";
import type { Paper, Summary } from "../types";
import owl from "../assets/owl.webp";
import type { Theme } from "../hooks";
import { GitHubIcon, Icon, Leaf } from "./Icon";
import type { IconName } from "./Icon";

function StartLink({ className, children }: { className: string; children: ReactNode }) {
  return (
    <a className={className} href="#/read">
      {children}
    </a>
  );
}

export function Header({
  page,
  theme,
  toggleTheme,
  canSignOut,
  onSignOut,
}: {
  page: "home" | "read";
  theme: Theme;
  toggleTheme: () => void;
  canSignOut: boolean;
  onSignOut: () => void;
}) {
  return (
    <header className="top">
      <a className="brand" href="#home" aria-label="TWCM home">
        <Leaf className="leaf" />
        <span>
          <b>TWCM</b>
          <small>The World of Curious Minds</small>
        </span>
      </a>
      <nav className="pills" aria-label="Sections">
        {page === "home" ? (
          <>
            <a href="#home" className="on">Home</a>
            <a href="#features">Features</a>
            <a href="#community">Community</a>
            <a href="#about">About</a>
          </>
        ) : (
          <>
            <a href="#home">Home</a>
            <a href="#/read" className="on" aria-current="page">Notebook</a>
          </>
        )}
      </nav>
      <div className="top-actions">
        <button className="icon-btn" type="button" onClick={toggleTheme} aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}>
          <Icon name="sun" />
        </button>
        {canSignOut && (
          <button className="ghost-btn" type="button" onClick={onSignOut}>
            Sign out
          </button>
        )}
        {page === "home" && (
          <StartLink className="ghost-btn">
            Get Started <Icon name="arrow" />
          </StartLink>
        )}
      </div>
    </header>
  );
}

const FLOATS: { cls: string; icon: IconName; label: [string, string] }[] = [
  { cls: "f1", icon: "doc", label: ["Paper", "Dissection"] },
  { cls: "f2", icon: "spark", label: ["Research", "Assistant"] },
  { cls: "f3", icon: "folder", label: ["Your", "Library"] },
  { cls: "f4", icon: "graph", label: ["Discover", "Connections"] },
];

export function Hero() {
  return (
    <section className="hero">
      <div className="hero-text">
        <span className="spark" aria-hidden="true" />
        <h1>
          The World of <em>Curious Minds</em>
        </h1>
        <p className="tag">Understand. Explore. Learn. Together.</p>
        <p className="lede">
          Turn complex research papers into an interactive learning journey, with clear sections,
          every passage linked to its page, and a library that stays on your computer.
        </p>
        <div className="cta-row">
          <StartLink className="btn solid">
            Start Exploring <Icon name="arrow" />
          </StartLink>
          <a className="btn play" href="/docs">
            <span className="ring"><Icon name="play" /></span>
            See the API
          </a>
        </div>
      </div>
      <div className="hero-art">
        <img className="owl" src={owl} width={1000} height={729} alt="An owl in round glasses reading a glowing book on a floating island" />
        {FLOATS.map((f) => (
          <div key={f.cls} className={`float ${f.cls}`}>
            <Icon name={f.icon} />
            <span>{f.label[0]}<br />{f.label[1]}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

export function FeatureText() {
  const items: { icon: IconName; title: string; note: string }[] = [
    { icon: "book", title: "Paper Dissection", note: "Get a structured breakdown" },
    { icon: "search", title: "Interactive Reading", note: "Every passage links to its page" },
    { icon: "spark", title: "Research Assistant", note: "Paper-grounded answers, coming later" },
  ];
  return (
    <div className="feat-text">
      <p className="kicker">A Smarter Way to</p>
      <h2>Read <em>Research</em></h2>
      <p className="lede">More than a PDF viewer. TWCM turns each paper into an interactive workspace.</p>
      <ul className="feat-list">
        {items.map((i) => (
          <li key={i.title}>
            <span className="ico"><Icon name={i.icon} /></span>
            <div><b>{i.title}</b><small>{i.note}</small></div>
          </li>
        ))}
      </ul>
      <a className="text-link" href="/docs">Explore All Features <Icon name="arrow" /></a>
    </div>
  );
}

export function Stats({ summary }: { summary: Summary }) {
  const fmt = (n: number) => n.toLocaleString("en-US");
  return (
    <section className="stats" aria-label="Your library at a glance">
      <svg className="spark-line" viewBox="0 0 120 60" aria-hidden="true">
        <polyline points="2,56 24,40 40,46 62,24 80,30 100,8 118,14" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <p className="stat-lead">A growing space for curious minds.</p>
      <div className="stat"><Icon name="book" /><strong>{fmt(summary.papers)}</strong><span>Papers in your library</span></div>
      <div className="stat"><Icon name="people" /><strong>{fmt(summary.passages)}</strong><span>Passages linked to pages</span></div>
      <div className="stat"><Icon name="star" /><strong>100%</strong><span>Your Data, Your Control</span></div>
    </section>
  );
}

export function Community() {
  return (
    <section className="community" id="community">
      <div className="comm-text">
        <h2>Learn, Share,<br />Grow <em>Together</em></h2>
        <p className="lede">Soon you will be able to share what you learned and see what others are reading. It is not part of this version yet.</p>
        <span className="btn solid small is-off" aria-disabled="true">Community arrives later</span>
      </div>
      <div className="posts" aria-label="Preview of the community feed">
        <span className="preview-tag">Preview</span>
        <article className="post p1"><span className="av" /><div><b>Reader name</b><small>just now</small><p>Just finished reading a paper on Vision Transformers!</p></div></article>
        <article className="post p2"><span className="av b" /><div><b>Another reader</b><small>a moment ago</small><p>Great breakdown. This really helps me understand the method.</p></div></article>
      </div>
      <p className="curious">Curiosity<br />has no limits.</p>
    </section>
  );
}

export function CtaBar() {
  return (
    <section className="cta" id="about">
      <div className="cta-brand"><Leaf className="leaf big" /><span><b>TWCM</b><small>The World of Curious Minds</small></span></div>
      <div className="cta-copy"><h2>Ready to Explore the World of Research?</h2><p>Start your journey today. It is free, local and built for you.</p></div>
      <StartLink className="btn solid">Get Started Free <Icon name="arrow" /></StartLink>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="foot">
      <nav aria-label="Footer">
        <a href="#about">About</a>
        <a href="/docs">API</a>
        <a href="https://github.com/Shimu-I/curious-minds">Source</a>
      </nav>
      <a className="icon-btn" href="https://github.com/Shimu-I/curious-minds" aria-label="TWCM on GitHub"><GitHubIcon /></a>
    </footer>
  );
}

const STATUS_WORD: Record<string, string> = { unread: "Unread", reading: "Reading", understood: "Understood", revisit: "Revisit" };

/** A small look at the notebook for the home page. The real work happens on its own page. */
export function NotebookPreview({ papers, loaded }: { papers: Paper[]; loaded: boolean }) {
  const shown = papers.slice(0, 4);
  return (
    <div className="window" id="reader">
      <div className="win-bar" aria-hidden="true">
        <i />
        <i />
        <i />
      </div>
      <div className="win-body two">
        <aside className="side" aria-label="Workspace">
          <div className="side-brand">
            <Leaf className="leaf" />
            <b>TWCM</b>
          </div>
          <ul>
            <li className="on"><Icon name="book" />Notebook</li>
            <li className="soon"><Icon name="graph" />Connections</li>
            <li className="soon"><Icon name="people" />Community</li>
          </ul>
        </aside>
        <section className="doc" aria-label="Your notebook">
          <div className="sheet preview">
            <h3>Your notebook</h3>
            {loaded && shown.length === 0 && <p className="meta">No papers yet. Add your first PDF to start reading.</p>}
            {shown.length > 0 && (
              <ul className="recent">
                {shown.map((p) => (
                  <li key={p.id}>
                    <a href={`#/read/${encodeURIComponent(p.id)}`}>
                      <span className="t">{p.title}</span>
                      <span className="s">{STATUS_WORD[p.reading_status] ?? p.reading_status}</span>
                    </a>
                  </li>
                ))}
              </ul>
            )}
            <a className="btn solid small" href="#/read">
              Open notebook <Icon name="arrow" />
            </a>
          </div>
        </section>
      </div>
    </div>
  );
}
