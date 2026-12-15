"use client";

import { useState } from "react";
import Assets from "./_components/Assets";
import History from "./_components/History";
import Overview from "./_components/Overview";
import People from "./_components/People";
import Tickets from "./_components/Tickets";
import s from "./it.module.css";

const TABS = [
  ["overview", "Overview", Overview],
  ["tickets", "Tickets", Tickets],
  ["assets", "Assets", Assets],
  ["people", "People", People],
  ["history", "History", History],
];

export default function ItOpsDashboard({ initialTab = "overview" }) {
  const [tab, setTab] = useState(initialTab);
  const Current = TABS.find(([key]) => key === tab)?.[2] ?? Overview;

  return (
    <main className={s.page}>
      <h1>IT Operations</h1>
      <p className={s.sub}>Tickets, assets and who holds what.</p>
      <div className={s.tabs} role="tablist">
        {TABS.map(([key, name]) => (
          <button key={key} role="tab" aria-selected={tab === key} className={s.tab} onClick={() => setTab(key)}>
            {name}
          </button>
        ))}
      </div>
      <Current />
    </main>
  );
}
