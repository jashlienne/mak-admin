"use client";
import Assets from "@/features/itops/_components/Assets";
import History from "@/features/itops/_components/History";
import People from "@/features/itops/_components/People";
import Shell from "@/features/itops/_components/Shell";
import Tabs from "@/features/itops/_components/Tabs";

const TABS = [
  { key: "assets", label: "Assets", Component: Assets },
  { key: "people", label: "People", Component: People },
  { key: "history", label: "History", Component: History },
];

export default function AssetManagement() {
  return (
    <Shell title="Assets" subtitle="Issue, return, replace and offboard.">
      <Tabs tabs={TABS} />
    </Shell>
  );
}
