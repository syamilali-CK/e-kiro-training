import type { User } from "../api/types";

interface AppHeaderProps {
  user: User;
  onLogout: () => void;
  loggingOut?: boolean;
}

/** Shown on every protected route (Req 5.7). */
export function AppHeader({ user, onLogout, loggingOut = false }: AppHeaderProps) {
  return (
    <header className="flex items-center justify-between border-b bg-white px-6 py-3">
      <span className="font-semibold">e-Faraid</span>
      <div className="flex items-center gap-4">
        <span data-testid="user-name">{user.name}</span>
        <button
          type="button"
          onClick={onLogout}
          disabled={loggingOut}
          className="rounded border px-3 py-1 text-sm hover:bg-gray-100 disabled:opacity-50"
        >
          Log out
        </button>
      </div>
    </header>
  );
}
