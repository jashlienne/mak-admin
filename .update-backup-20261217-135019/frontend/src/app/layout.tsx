import type { ReactNode } from "react";
import "./globals.css";

export const metadata = { title: { default: "Mak Admin", template: "%s | Mak Admin" } };

// Runs before first paint so the saved (or system) theme shows without a flash.
const themeScript = `try{var t=localStorage.getItem("theme");document.documentElement.dataset.theme=t||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light")}catch(e){}`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>{children}</body>
    </html>
  );
}