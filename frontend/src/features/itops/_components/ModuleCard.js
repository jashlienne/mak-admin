import Link from "next/link";
import h from "../hub.module.css";

export default function ModuleCard({ href, name, text, mark }) {
  return (
    <Link href={href} className={h.module}>
      <span className={h.mark}>{mark}</span>
      <h3>{name}</h3>
      <p>{text}</p>
      <span className={h.open}>Open →</span>
    </Link>
  );
}
