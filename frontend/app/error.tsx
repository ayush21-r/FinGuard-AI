"use client";

export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="min-h-[70vh] flex items-center justify-center px-6">
      <div className="max-w-lg w-full card p-8 text-center space-y-4">
        <div className="text-4xl">⚠️</div>
        <h2 className="text-xl font-semibold text-white">Something went wrong</h2>
        <p className="text-slate-400 text-sm">{error.message || "The page hit an unexpected issue."}</p>
        <button onClick={reset} className="btn-primary px-4 py-2 rounded-lg text-sm font-semibold">
          Try again
        </button>
      </div>
    </div>
  );
}