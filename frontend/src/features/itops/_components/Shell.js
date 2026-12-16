import { AppShell } from "@/components/AppShell";

// Kept so every IT page keeps importing the same name; the real frame lives in AppShell.
export default function Shell({ title, subtitle, children }) {
  return <AppShell title={title} subtitle={subtitle}>{children}</AppShell>;
}
