export function AmbientBackground() {
  return (
    <div
      className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
      aria-hidden="true"
    >
      <div className="bg-grid-pattern absolute inset-0 opacity-45 [mask-image:radial-gradient(ellipse_at_center,black_25%,transparent_78%)]" />
      <div className="animate-drift-slow absolute -top-32 left-[-8%] h-[420px] w-[420px] rounded-full bg-violet-600/20 blur-[120px]" />
      <div className="animate-drift-alt absolute top-[18%] right-[-10%] h-[460px] w-[460px] rounded-full bg-blue-600/18 blur-[130px]" />
      <div className="animate-drift-slow absolute bottom-[-140px] left-[28%] h-[380px] w-[380px] rounded-full bg-teal-400/14 blur-[120px]" />
    </div>
  );
}
