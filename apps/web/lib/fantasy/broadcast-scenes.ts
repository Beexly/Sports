/**
 * Browser-safe Broadcast scene & contract types.
 *
 * Extracted from lib/fantasy/host.ts so client components (GalaxyBroadcast)
 * never transitively pull server or prediction-engine modules into client bundles.
 */

export type Persona = {
  readonly name: string;
  readonly handle: string;
  readonly role: string;
  readonly tagline: string;
  readonly voice: readonly string[];
  readonly values: readonly string[];
  readonly avoids: readonly string[];
  readonly signOn: string;
  readonly signOff: string;
};

export type Scene =
  | "studio"
  | "sideline"
  | "practice"
  | "clubhouse"
  | "draft"
  | "community"
  | "office";

export const SCENES: Record<
  Scene,
  { readonly label: string; readonly setting: string; readonly accent: string }
> = {
  studio: { label: "Studio desk", setting: "the Galaxy Studios desk", accent: "#FF4D2E" },
  sideline: { label: "Sideline", setting: "field level, warmups behind her", accent: "#FF7A5C" },
  practice: { label: "Practice facility", setting: "the practice facility", accent: "#C9D4CE" },
  clubhouse: { label: "Clubhouse", setting: "the clubhouse", accent: "#EDE8E0" },
  draft: { label: "Draft floor", setting: "the draft floor", accent: "#FF4D2E" },
  community: { label: "In the community", setting: "out with the fans", accent: "#C9D4CE" },
  office: { label: "Front office", setting: "the front office", accent: "#9fb3c8" },
};

export type ReporterTag = {
  readonly name: string;
  readonly role: string;
  readonly initial: string;
};

export type Segment = {
  readonly id: string;
  readonly scene: Scene;
  readonly kicker: string;
  readonly script: string;
  readonly broll: string;
  readonly reporter: ReporterTag;
};

export type Broadcast = {
  readonly persona: Persona;
  readonly week: number;
  readonly title: string;
  readonly coldOpen: string;
  readonly segments: readonly Segment[];
  readonly signOff: string;
  readonly disclosure: string;
  readonly plaintext: string;
};
