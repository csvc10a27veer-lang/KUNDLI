"use client";

import { AppShell } from "@/components/AppShell";
import { KundliWorkspace } from "@/components/KundliWorkspace";

export default function GenerateKundliPage() {
  return (
    <AppShell>
      {({ user, orgSettings }) => <KundliWorkspace user={user} orgSettings={orgSettings} />}
    </AppShell>
  );
}
