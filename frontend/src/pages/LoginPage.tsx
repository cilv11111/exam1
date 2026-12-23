import { useState } from "react";
import { useNavigate } from "react-router";
import { login, register } from "../api/auth";
import { ApiError } from "../api/http";
import { useAuthStore } from "../stores/auth";

type Tab = "login" | "register";

const ERROR_HINTS: Record<number, string> = {
  401: "用户名或密码错误",
  409: "用户名已被占用",
  400: "请检查输入内容",
};

export default function LoginPage() {
  const [tab, setTab] = useState<Tab>("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const signIn = useAuthStore((s) => s.signIn);
  const navigate = useNavigate();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setError(null);
    if (!username.trim() || !password) {
      setError("请填写用户名和密码");
      return;
    }
    if (tab === "register" && password.length < 6) {
      setError("密码至少 6 位");
      return;
    }
    setBusy(true);
    try {
      const result = tab === "login" ? await login(username, password) : await register(username, password);
      signIn(result);
      navigate("/", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(ERROR_HINTS[err.status] ?? err.message);
      } else {
        setError("网络异常，请稍后重试");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-full items-center justify-center bg-[#0f1115] px-4">
      <div className="w-full max-w-sm rounded-2xl border border-[#23262e] bg-[#161920] p-8 shadow-xl">
        <h1 className="mb-1 text-2xl font-semibold text-white">DeepSeek 聊天</h1>
        <p className="mb-6 text-sm text-neutral-500">登录后开始对话</p>

        <div className="mb-5 grid grid-cols-2 gap-1 rounded-lg bg-[#0f1115] p-1">
          {(["login", "register"] as Tab[]).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => {
                setTab(t);
                setError(null);
              }}
              className={`rounded-md py-2 text-sm transition ${
                tab === t ? "bg-[#23262e] text-white" : "text-neutral-400 hover:text-neutral-200"
              }`}
            >
              {t === "login" ? "登录" : "注册"}
            </button>
          ))}
        </div>

        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs text-neutral-400">用户名</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              className="w-full rounded-lg border border-[#23262e] bg-[#0f1115] px-3 py-2 text-sm text-white outline-none focus:border-[#4f6ef7]"
              placeholder="请输入用户名"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-neutral-400">密码</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={tab === "login" ? "current-password" : "new-password"}
              className="w-full rounded-lg border border-[#23262e] bg-[#0f1115] px-3 py-2 text-sm text-white outline-none focus:border-[#4f6ef7]"
              placeholder={tab === "register" ? "至少 6 位" : "请输入密码"}
            />
          </div>

          {error && (
            <p className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-400">{error}</p>
          )}

          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-lg bg-[#4f6ef7] py-2.5 text-sm font-medium text-white transition hover:bg-[#4563e0] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {busy ? "请稍候…" : tab === "login" ? "登录" : "注册并进入"}
          </button>
        </form>
      </div>
    </div>
  );
}
