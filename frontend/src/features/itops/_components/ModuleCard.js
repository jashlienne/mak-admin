import Link from "next/link";

export default function ModuleCard({ href, name, text, mark }) {
  return (
    <Link href={href} className="card module">
      <span className="mark">{mark}</span>
      <h3>{name}</h3>
      <p>{text}</p>
      <span className="open">Open →</span>
    </Link>
  );
}
