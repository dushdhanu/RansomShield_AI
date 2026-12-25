import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  Check,
  Copy,
  UserPlus,
  Users,
  UserX,
  X,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  createUser,
  deactivateUser,
  extractApiError,
  fetchUsers,
  type User,
  type UserRole,
} from "../lib/api";

interface CreatedCredentials {
  email: string;
  role: UserRole;
  temporaryPassword: string;
}

export default function AdminPage() {
  const { user: currentUser } = useAuth();

  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole>("employee");
  const [tempPassword, setTempPassword] = useState("");
  const [creating, setCreating] = useState(false);
  const [deactivatingId, setDeactivatingId] = useState<number | null>(null);

  const [createdCreds, setCreatedCreds] = useState<CreatedCredentials | null>(
    null
  );
  const [copied, setCopied] = useState(false);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await fetchUsers();
      setUsers(list);
    } catch (err) {
      setError(extractApiError(err, "Failed to load organisation users."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function handleCreateUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const result = await createUser({
        full_name: fullName,
        email,
        role,
        temporary_password: tempPassword.trim() || undefined,
      });
      setUsers((prev) => [...prev, result.user]);
      setCreatedCreds({
        email: result.user.email,
        role: result.user.role,
        temporaryPassword: result.temporary_password,
      });
      setCopied(false);
      setFullName("");
      setEmail("");
      setRole("employee");
      setTempPassword("");
    } catch (err) {
      setError(extractApiError(err, "Could not create user."));
    } finally {
      setCreating(false);
    }
  }

  async function handleDeactivate(targetUser: User) {
    setError(null);
    setDeactivatingId(targetUser.id);
    try {
      const updated = await deactivateUser(targetUser.id);
      setUsers((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
    } catch (err) {
      setError(extractApiError(err, "Could not deactivate user."));
    } finally {
      setDeactivatingId(null);
    }
  }

  async function handleCopyPassword() {
    if (!createdCreds) return;
    try {
      await navigator.clipboard.writeText(createdCreds.temporaryPassword);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-rose-500/15 p-2.5 text-rose-400">
          <Users className="h-6 w-6" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            User Management
          </h1>
          <p className="text-sm text-slate-400">
            Create users with temporary passwords, review roles, and deactivate
            accounts in your organisation.
          </p>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {createdCreds && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-1">
              <p className="text-sm font-semibold text-emerald-300">
                User created — copy temporary password now
              </p>
              <p className="text-xs text-slate-300">
                Share these credentials securely with{" "}
                <span className="font-mono text-white">
                  {createdCreds.email}
                </span>{" "}
                ({createdCreds.role}). Emails are not sent automatically, and
                this password will not be shown again.
              </p>
              <div className="mt-2 flex items-center gap-2">
                <code className="rounded-lg border border-emerald-500/30 bg-slate-950 px-3 py-1.5 text-xs font-mono text-emerald-200">
                  {createdCreds.temporaryPassword}
                </code>
                <button
                  type="button"
                  onClick={handleCopyPassword}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/25 transition-colors"
                >
                  {copied ? (
                    <>
                      <Check className="h-3.5 w-3.5" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" />
                      Copy
                    </>
                  )}
                </button>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setCreatedCreds(null)}
              aria-label="Dismiss credentials banner"
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
        <h2 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
          <UserPlus className="h-4 w-4 text-emerald-400" />
          Add Organisation User
        </h2>

        <form
          onSubmit={handleCreateUser}
          className="grid gap-4 sm:grid-cols-2"
        >
          <div>
            <label
              htmlFor="newFullName"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Full Name
            </label>
            <input
              id="newFullName"
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Kasun Silva"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="newEmail"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Email
            </label>
            <input
              id="newEmail"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="kasun@demo-org.local"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="newRole"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Role
            </label>
            <select
              id="newRole"
              value={role}
              onChange={(e) => setRole(e.target.value as UserRole)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-emerald-500 focus:outline-none"
            >
              <option value="employee">employee</option>
              <option value="security_officer">security_officer</option>
              <option value="admin">admin</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="newTempPassword"
              className="block text-xs font-medium text-slate-300 mb-1.5"
            >
              Temporary Password (optional — auto-generated if blank)
            </label>
            <input
              id="newTempPassword"
              type="text"
              minLength={8}
              value={tempPassword}
              onChange={(e) => setTempPassword(e.target.value)}
              placeholder="Leave blank to auto-generate"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={creating}
              className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition-colors"
            >
              <UserPlus className="h-4 w-4" />
              {creating ? "Creating..." : "Create User"}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="text-base font-semibold text-white">
            Organisation Users
          </h2>
          <span className="text-xs text-slate-400">
            {users.length} {users.length === 1 ? "user" : "users"}
          </span>
        </div>

        {loading ? (
          <div className="p-6 text-sm text-slate-400">Loading users...</div>
        ) : users.length === 0 ? (
          <div className="p-6 text-sm text-slate-400">No users found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 bg-slate-950/60 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-6 py-3 font-medium">Name</th>
                  <th className="px-6 py-3 font-medium">Email</th>
                  <th className="px-6 py-3 font-medium">Role</th>
                  <th className="px-6 py-3 font-medium">Status</th>
                  <th className="px-6 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {users.map((item) => {
                  const isSelf = currentUser?.id === item.id;
                  const canDeactivate = item.is_active && !isSelf;

                  return (
                    <tr key={item.id} className="hover:bg-slate-800/30">
                      <td className="px-6 py-3 font-medium text-white">
                        {item.full_name}
                        {isSelf && (
                          <span className="ml-2 text-xs text-slate-400">
                            (you)
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-3 text-slate-300">{item.email}</td>
                      <td className="px-6 py-3">
                        <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-mono text-slate-200">
                          {item.role}
                        </span>
                      </td>
                      <td className="px-6 py-3">
                        {item.is_active ? (
                          <span className="inline-flex items-center rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
                            Active
                          </span>
                        ) : (
                          <span className="inline-flex items-center rounded-full bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-400">
                            Deactivated
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-3 text-right">
                        <button
                          type="button"
                          disabled={!canDeactivate || deactivatingId === item.id}
                          onClick={() => handleDeactivate(item)}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/15 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                        >
                          <UserX className="h-3.5 w-3.5" />
                          {deactivatingId === item.id
                            ? "Deactivating..."
                            : "Deactivate"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
