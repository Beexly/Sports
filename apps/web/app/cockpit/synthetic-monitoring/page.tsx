import Link from "next/link";
import { StatusTile } from "@/components/cockpit/status-tile";
import {
  loadSyntheticMonitoringDashboardFromDisk,
  type SyntheticCheck,
  type SyntheticCheckStatus,
  type SyntheticSeverity,
} from "@/lib/synthetic-monitoring/dashboard";

export const dynamic = "force-dynamic";

const STATUS_STYLES: Readonly<Record<SyntheticCheckStatus, string>> = {
  passing: "border-verify/30 bg-verify/40 text-verify",
  warn: "border-caution/30 bg-caution/40 text-caution",
  failing: "border-alert/30 bg-alert/50 text-alert",
  pending: "border-titanium/40 bg-eclipse/70 text-ion-2",
};

const SEVERITY_STYLES: Readonly<Record<SyntheticSeverity, string>> = {
  P1: "text-alert",
  P2: "text-caution",
  P3: "text-ion-1",
};

export default async function CockpitSyntheticMonitoringPage(): Promise<JSX.Element> {
  const dashboard = await loadSyntheticMonitoringDashboardFromDisk();

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-widest text-caution">
              Synthetic Monitoring
            </p>
            <h1 className="mt-1 text-2xl font-bold text-ion-white">Production Verification Runner</h1>
          </div>
          <Link
            href="/cockpit"
            className="rounded-lg border border-titanium/40 px-3 py-1.5 text-xs text-ion-1 hover:bg-carbon/60"
          >
            Back to Jarvis
          </Link>
        </div>
        <p className="max-w-3xl text-sm text-ion-2">
          Continuous checks for public routes, positioning language, data freshness, trust gates,
          draft-only content surfaces, and build integrity.
        </p>
      </header>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Runner" value={dashboard.runnerStatus} />
        <Metric label="Environment" value={dashboard.activeEnvironment} />
        <Metric label="Last run" value={formatDate(dashboard.lastRunIso)} />
        <Metric label="Passing" value={String(dashboard.summary.passing)} />
        <Metric label="Pending" value={String(dashboard.summary.pending)} />
        <Metric label="Warn" value={String(dashboard.summary.warn)} />
        <Metric label="Failing" value={String(dashboard.summary.failing)} />
        <StatusTile
          label="Open issues"
          value={String(dashboard.issues.length)}
          tone={dashboard.issues.length > 0 ? "warn" : "neutral"}
          caption="auto-filed"
          href="/cockpit/integrity"
        />
      </section>

      <section className="grid gap-4">
        {dashboard.categories.map((category) => (
          <div key={category.id} className="rounded-lg border border-titanium/40 bg-obsidian/60">
            <div className="border-b border-titanium/40 px-4 py-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-ion-white">{category.name}</h2>
                <p className="text-[11px] uppercase tracking-wider text-ion-3">
                  {category.checks.length} checks
                </p>
              </div>
              <p className="mt-1 text-xs text-ion-3">{category.description}</p>
            </div>
            <div className="divide-y divide-titanium/30">
              {category.checks.map((check) => (
                <CheckRow key={check.id} check={check} />
              ))}
            </div>
          </div>
        ))}
      </section>

      <section className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="rounded-lg border border-titanium/40 bg-obsidian/60 p-4">
          <h2 className="text-sm font-semibold text-ion-white">Auto-Filed Issues</h2>
          {dashboard.issues.length === 0 ? (
            <p className="mt-3 text-sm text-ion-3">No synthetic monitoring issues filed.</p>
          ) : (
            <div className="mt-3 grid gap-2">
              {dashboard.issues.map((issue) => {
                const issueHref = issue.sourcePath.startsWith("/cockpit")
                  ? issue.sourcePath
                  : "/cockpit/integrity";
                return (
                  <Link
                    key={issue.id}
                    href={issueHref}
                    className="rounded-md border border-titanium/40 bg-eclipse/50 p-3 hover:bg-carbon/60"
                  >
                    <p className={`text-xs font-semibold ${SEVERITY_STYLES[issue.severity]}`}>
                      {issue.severity}
                    </p>
                    <p className="mt-1 text-sm text-ion-1">{issue.title}</p>
                  </Link>
                );
              })}
            </div>
          )}
        </div>

        <div className="rounded-lg border border-titanium/40 bg-obsidian/60 p-4">
          <h2 className="text-sm font-semibold text-ion-white">Configuration</h2>
          <dl className="mt-3 grid gap-2 text-sm">
            <ConfigRow label="Enabled" value={dashboard.config.enabled ? "true" : "false"} />
            <ConfigRow label="Cadence" value={`${dashboard.config.cadenceMinutes} minutes`} />
            <ConfigRow label="Checks" value={String(dashboard.config.checks.length)} />
            <ConfigRow label="Owner channel" value={dashboard.config.ownerChannel} />
            <ConfigRow label="Owner target" value={dashboard.config.ownerTargetMasked} />
          </dl>
        </div>
      </section>

      <section className="rounded-lg border border-titanium/40 bg-obsidian/60 p-4">
        <h2 className="text-sm font-semibold text-ion-white">Manual Actions</h2>
        <p className="mt-2 text-sm text-ion-3">
          The scheduled runner writes durable history. Manual controls stay disabled until a server
          action can append a decision-log entry and run checks with the production environment.
          Pausing will require a decision-log entry before the control becomes active.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {["Run all checks now", "Run failing checks", "Pause runner", "Resume runner"].map((label) => (
            <button
              key={label}
              type="button"
              disabled
              className="rounded-lg border border-titanium/40 px-3 py-2 text-xs text-ion-3"
            >
              {label}
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}

function Metric({ label, value }: { readonly label: string; readonly value: string }): JSX.Element {
  return (
    <div className="rounded-lg border border-titanium/40 bg-obsidian/60 p-4">
      <p className="text-[11px] uppercase tracking-wider text-ion-3">{label}</p>
      <p className="mt-2 truncate text-xl font-semibold text-ion-white">{value}</p>
    </div>
  );
}

function CheckRow({ check }: { readonly check: SyntheticCheck }): JSX.Element {
  return (
    <div className="grid gap-3 px-4 py-3 lg:grid-cols-[110px_1fr_128px_160px] lg:items-center">
      <div>
        <p className="font-mono text-xs font-semibold text-ion-1">{check.id}</p>
        <p className={`mt-1 text-[11px] font-semibold ${SEVERITY_STYLES[check.severity]}`}>
          {check.severity}
        </p>
      </div>
      <div>
        <p className="text-sm font-medium text-ion-white">{check.label}</p>
        <p className="mt-1 text-xs text-ion-3">{check.detail}</p>
      </div>
      <div>
        <span className={`inline-flex rounded-full border px-2 py-1 text-[11px] ${STATUS_STYLES[check.status]}`}>
          {check.status}
        </span>
      </div>
      <div>
        <Sparkline history={check.history} />
        <p className="mt-1 text-[11px] text-ion-3">{formatDate(check.lastRunIso)}</p>
      </div>
    </div>
  );
}

function Sparkline({ history }: { readonly history: readonly SyntheticCheckStatus[] }): JSX.Element {
  return (
    <div className="flex h-4 items-end gap-px" aria-label="Last 24 synthetic check results">
      {history.slice(-96).map((status, index) => (
        <span
          // eslint-disable-next-line react/no-array-index-key
          key={`${status}-${index}`}
          className={`h-3 w-0.5 rounded-sm ${sparkColor(status)}`}
        />
      ))}
    </div>
  );
}

function ConfigRow({ label, value }: { readonly label: string; readonly value: string }): JSX.Element {
  return (
    <div className="flex items-center justify-between gap-3 rounded-md bg-eclipse/40 px-3 py-2">
      <dt className="text-ion-3">{label}</dt>
      <dd className="max-w-[16rem] truncate text-right text-ion-1">{value}</dd>
    </div>
  );
}

function sparkColor(status: SyntheticCheckStatus): string {
  if (status === "passing") return "bg-verify";
  if (status === "warn") return "bg-caution";
  if (status === "failing") return "bg-alert";
  return "bg-titanium/40";
}

function formatDate(value: string | null): string {
  if (!value) return "not active";
  return new Date(value).toLocaleString("en-US");
}
