"use client";
import { useState } from "react";
import s from "../it.module.css";

// tabs: [{ key, label, Component }]
export default function Tabs({ tabs }) {
  const [current, setCurrent] = useState(tabs[0].key);
  const Active = tabs.find((t) => t.key === current).Component;
  return (
    <>
      <div className={s.tabs} role="tablist">
        {tabs.map((t) => (
          <button key={t.key} role="tab" aria-selected={current === t.key} className={s.tab}
            onClick={() => setCurrent(t.key)}>{t.label}</button>
        ))}
      </div>
      <Active />
    </>
  );
}
