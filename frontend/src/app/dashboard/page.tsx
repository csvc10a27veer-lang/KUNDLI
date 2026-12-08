"use client";

import { AppShell } from "@/components/AppShell";
import { KundliWorkspace } from "@/components/KundliWorkspace";

export default function DashboardPage() {
  return (
    <AppShell>
      {({ user, orgSettings }) => <KundliWorkspace user={user} orgSettings={orgSettings} />}
    </AppShell>
  );
}
