import { redirect } from "next/navigation";

// Old address: the ticket list now lives at /it/helpdesk like every other IT page.
export default function ItTicketsRoute() {
  redirect("/it/helpdesk");
}
