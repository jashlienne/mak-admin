import Link from "next/link";
import h from "../hub.module.css";
import s from "../it.module.css";

// Page frame: optional back link, title, subtitle.
export default function Shell({ title, subtitle, back = true, children }) {
  return (
    <main className={s.page}>
      {back && <Link href="/it" className={h.back}>← Dashboard</Link>}
      <h1>{title}</h1>
      {subtitle && <p className={s.sub}>{subtitle}</p>}
      {children}
    </main>
  );
}
