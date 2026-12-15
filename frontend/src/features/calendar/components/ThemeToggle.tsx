"use client";

import { useEffect, useState } from "react";

type Theme = "light" | "dark";

/** Light / night switch. The saved choice is applied before paint by the script in layout.tsx. */
export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>("light");

  useEffect(() => {
    setTheme(document.documentElement.dataset.theme === "dark" ? "dark" : "light");
  }, []);

  const toggle = () => {
    const next: Theme = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    setTheme(next);
    try {
      localStorage.setItem("theme", next);
    } catch {
      /* storage blocked: the choice just won't be remembered */
    }
  };

  const label = theme === "dark" ? "Switch to light mode" : "Switch to night mode";
  return (
    <button className="icon" onClick={toggle} aria-label={label} title={label}>
      {theme === "dark" ? "☀️" : "🌙"}
    </button>
  );
}