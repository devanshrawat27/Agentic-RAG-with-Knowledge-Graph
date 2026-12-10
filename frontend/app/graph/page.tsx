"use client";

import { AppShell } from "@/components/app/AppShell";
import { ComingSoon } from "@/components/app/ComingSoon";

export default function GraphPage() {
  return (
    <AppShell>
      <ComingSoon
        title="Knowledge Graph"
        description="An interactive map of the entities and relationships inside your documents. This view is planned for the next phase of the project."
        accent="#a78bfa"
        icon={
          <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="5" r="2.4" />
            <circle cx="5" cy="18" r="2.4" />
            <circle cx="19" cy="18" r="2.4" />
            <path d="M10.4 7 6.6 15.8M13.6 7l3.8 8.8M7.4 18h9.2" />
          </svg>
        }
        points={[
          "Explore entities and relationships across documents",
          "Follow multi-hop paths between vendors, clauses and amendments",
          "Open the source chunk behind every connection",
        ]}
      />
    </AppShell>
  );
}
