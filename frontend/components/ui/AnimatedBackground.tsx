"use client";

export function AnimatedBackground() {
  return (
    <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none">
      {/* Base gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-slate-50 via-white to-slate-50" />

      {/* Blob 1 - top left, blue */}
      <div
        className="absolute -top-40 -left-40 w-[700px] h-[700px] rounded-full opacity-30 animate-blob"
        style={{
          background: "radial-gradient(circle, #3b82f6 0%, #6366f1 50%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />

      {/* Blob 2 - top right, purple */}
      <div
        className="absolute -top-20 -right-40 w-[600px] h-[600px] rounded-full opacity-25 animate-blob animation-delay-2000"
        style={{
          background: "radial-gradient(circle, #a855f7 0%, #ec4899 50%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />

      {/* Blob 3 - bottom left, cyan */}
      <div
        className="absolute -bottom-40 -left-20 w-[600px] h-[600px] rounded-full opacity-20 animate-blob animation-delay-4000"
        style={{
          background: "radial-gradient(circle, #06b6d4 0%, #3b82f6 50%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />

      {/* Blob 4 - bottom right, rose */}
      <div
        className="absolute -bottom-20 -right-20 w-[500px] h-[500px] rounded-full opacity-20 animate-blob animation-delay-6000"
        style={{
          background: "radial-gradient(circle, #f43f5e 0%, #a855f7 50%, transparent 70%)",
          filter: "blur(80px)",
        }}
      />

      {/* Blob 5 - center, very subtle */}
      <div
        className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] rounded-full opacity-10 animate-blob animation-delay-3000"
        style={{
          background: "radial-gradient(circle, #6366f1 0%, #a855f7 40%, transparent 70%)",
          filter: "blur(100px)",
        }}
      />

      {/* Subtle noise texture overlay */}
      <div
        className="absolute inset-0 opacity-[0.015]"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`,
          backgroundRepeat: "repeat",
          backgroundSize: "128px 128px",
        }}
      />
    </div>
  );
}
