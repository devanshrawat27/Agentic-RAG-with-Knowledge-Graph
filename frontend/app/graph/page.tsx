"use client";

import { AppShell } from "@/components/app/AppShell";
import { ComingSoon } from "@/components/app/ComingSoon";

export default function GraphPage() {
  return (
    <AppShell>
      <ComingSoon
        title="Knowledge Graph"
        description="The interactive graph of entities and relationships across your documents is being built. For now answers come from a single document with cited sources."
        accent="#a78bfa"
        icon={
          <svg
            viewBox="0 0 24 24"
            fill="none"
            className="h-9 w-9"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <circle cx="6" cy="6" r="2.5" />
            <circle cx="18" cy="6" r="2.5" />
            <circle cx="6" cy="18" r="2.5" />
            <circle cx="18" cy="18" r="2.5" />
            <path d="M8.5 7.5l7 7M16.5 7.5l-7 7" />
          </svg>
        }
        points={[
          "Entity and relationship extraction from contracts and policies",
          "Multi-hop connections across documents",
          "Click through any claim back to the graph it came from",
        ]}
      />
    </AppShell>
  );
}
