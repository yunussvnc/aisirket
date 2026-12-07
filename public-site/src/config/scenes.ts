/**
 * Stage scenes for the home page. Photos are representative Pexels stock
 * (credits in scene-credits.json); they illustrate fictional sector demos,
 * not client work.
 */
export type Transition =
  | "silk"
  | "silk-r"
  | "rise"
  | "pour"
  | "sweep"
  | "iris"
  | "veil"
  | "blinds"
  | "tiles";

export interface Scene {
  /** Photo file stem in /public/scenes, served as `${file}-640.jpg` and `${file}-1280.jpg`. */
  file: string;
  /** How this scene arrives on stage. */
  transition: Transition;
}

export type SectorKey = "kafe" | "restoran" | "otel" | "pilates" | "klinik" | "mimarlik";

/** The showcase: one world per sector, each with its own entrance. `demo` is its live preview under /ornekler. */
export const SHOWCASE: { key: SectorKey; demo: string; scene: Scene }[] = [
  { key: "kafe", demo: "sektor-kafe", scene: { file: "kafe-0", transition: "rise" } },
  { key: "restoran", demo: "sektor-restoran", scene: { file: "restoran-0", transition: "pour" } },
  { key: "otel", demo: "sektor-butik-otel", scene: { file: "butik-otel-1", transition: "blinds" } },
  { key: "pilates", demo: "sektor-pilates", scene: { file: "pilates-1", transition: "iris" } },
  { key: "klinik", demo: "sektor-dis-klinigi", scene: { file: "dis-klinigi-2", transition: "sweep" } },
  { key: "mimarlik", demo: "sektor-mimarlik", scene: { file: "mimarlik-2", transition: "tiles" } },
];

/** Fixed scenes for the other home chapters. */
export const CHAPTER_SCENES = {
  hero: { file: "restoran-1", transition: "silk" },
  services: { file: "butik-otel-0", transition: "veil" },
  os: { file: "mimarlik-0", transition: "silk-r" },
  process: { file: "pilates-0", transition: "iris" },
  contact: { file: "restoran-2", transition: "blinds" },
} as const satisfies Record<string, Scene>;

export const ALL_SCENES: Scene[] = [
  CHAPTER_SCENES.hero,
  ...SHOWCASE.map((s) => s.scene),
  CHAPTER_SCENES.services,
  CHAPTER_SCENES.os,
  CHAPTER_SCENES.process,
  CHAPTER_SCENES.contact,
];
