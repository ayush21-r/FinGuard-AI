"use client";

export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-950 text-white flex items-center justify-center px-6">
        <div className="max-w-lg w-full card p-8 text-center space-y-4">
          <div className="text-4xl">🛑</div>
          <h2 className="text-xl font-semibold text-white">Application error</h2>
          <p className="text-slate-400 text-sm">{error.message || "A fatal error occurred while rendering the app."}</p>
          <button onClick={reset} className="btn-primary px-4 py-2 rounded-lg text-sm font-semibold">
            Reload app
          </button>
        </div>
      </body>
    </html>
  );
}