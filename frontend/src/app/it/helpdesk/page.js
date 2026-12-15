import Shell from "@/features/itops/_components/Shell";
import Tickets from "@/features/itops/_components/Tickets";

export default function Helpdesk() {
  return (
    <Shell title="Tickets" subtitle="Software and hardware requests from staff.">
      <Tickets />
    </Shell>
  );
}
