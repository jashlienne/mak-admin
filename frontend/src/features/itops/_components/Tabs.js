"use client";
import { useState } from "react";

// tabs: [{ key, label, Component }]
export default function Tabs({ tabs }) {
  const [current, setCurrent] = useState(tabs[0].key);
  const Active = tabs.find((t) => t.key === current).Component;
  return (
    <>
      <div style={{ marginBottom: 16 }}><div className="segmented" role="tablist">
        {tabs.map((t) => (
          <button key={t.key} role="tab" aria-selected={current === t.key} onClick={() => setCurrent(t.key)}>
            {t.label}
          </button>
        ))}
      </div></div>
      <Active />
    </>
  );
}
