import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { IsometricScene } from "../components/IsometricScene";
import { Navbar } from "../components/Navbar";
import { useAuth } from "../lib/auth";
import { supabase } from "../lib/supabase";

export function LoginPage() {
  const navigate = useNavigate();
  const { setDemoMode, setSession } = useAuth();
  const [isSignUp, setIsSignUp] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleDemo = () => {
    setDemoMode();
    navigate("/app?demo=true");
  };

  const handleGoogle = async () => {
    setError(null);
    if (supabase) {
      const { error: err } = await supabase.auth.signInWithOAuth({
        provider: "google",
        options: { redirectTo: `${window.location.origin}/app` },
      });
      if (err) setError(err.message);
      return;
    }
    const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
    const payload = btoa(JSON.stringify({ sub: "google_user@example.com", email: "google_user@example.com" }));
    setSession(`${header}.${payload}.dev`, "google_user@example.com");
    navigate("/app");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password.trim()) {
      setError("Please enter both email and password.");
      return;
    }
    if (supabase) {
      const res = isSignUp
        ? await supabase.auth.signUp({ email: email.trim(), password })
        : await supabase.auth.signInWithPassword({ email: email.trim(), password });
      if (res.error) {
        setError(res.error.message);
        return;
      }
      const accessToken = res.data.session?.access_token;
      if (accessToken) {
        setSession(accessToken, email.trim());
        navigate("/app");
        return;
      }
      setError("Check your email to confirm your account.");
      return;
    }
    const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
    const payload = btoa(JSON.stringify({ sub: email.trim(), email: email.trim() }));
    setSession(`${header}.${payload}.dev`, email.trim());
    navigate("/app");
  };

  return (
    <div className="flex min-h-[100svh] flex-col bg-gradient-to-b from-[#1B1250] to-[#3B1F8F] text-white">
      <Navbar darkHero />

      <main className="mx-auto grid w-full max-w-7xl flex-1 items-center gap-10 px-6 py-8 md:grid-cols-2">
        {/* Left: Smaller copy of the isometric scene */}
        <div className="hidden md:block">
          <IsometricScene calmed />
        </div>

        {/* Right: 400px centred card */}
        <div className="mx-auto w-full max-w-[400px] rounded-xl bg-white p-8 text-[#16213A] shadow-xl">
          <h1 className="text-2xl font-bold">
            {isSignUp ? "Create account" : "Sign in"}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Access your private document index, or try the sample demo.
          </p>

          {error && (
            <div className="mt-4 rounded-md border border-[#C2362B]/30 bg-[#C2362B]/10 px-3 py-2 text-sm text-[#C2362B]">
              {error}
            </div>
          )}

          <button
            type="button"
            onClick={handleGoogle}
            className="mt-5 flex h-12 w-full items-center justify-center gap-2 rounded-md border border-slate-300 bg-white text-sm font-semibold text-[#16213A] transition hover:bg-slate-50"
          >
            Continue with Google
          </button>

          <div className="my-4 flex items-center gap-3 text-xs text-slate-400">
            <div className="h-px flex-1 bg-slate-200" />
            <span>OR</span>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <form onSubmit={handleSubmit} className="space-y-3">
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email address"
              className="h-12 w-full rounded-md border border-slate-300 px-3.5 text-sm focus:border-[#2F54EB] focus:outline-none"
            />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="h-12 w-full rounded-md border border-slate-300 px-3.5 text-sm focus:border-[#2F54EB] focus:outline-none"
            />
            <button
              type="submit"
              className="h-12 w-full rounded-md bg-[#2F54EB] text-sm font-semibold text-white transition hover:opacity-95"
            >
              {isSignUp ? "Create account" : "Sign in"}
            </button>
          </form>

          <button
            type="button"
            onClick={handleDemo}
            className="mt-3 h-12 w-full rounded-md bg-[#FFA62B] text-sm font-semibold text-[#16213A] transition hover:brightness-105"
          >
            Try the demo
          </button>

          <p className="mt-4 text-center text-xs text-slate-600">
            {isSignUp ? "Already have an account?" : "New here?"}{" "}
            <button
              type="button"
              onClick={() => setIsSignUp((v) => !v)}
              className="font-semibold text-[#2F54EB] hover:underline"
            >
              {isSignUp ? "Sign in" : "Create account"}
            </button>
          </p>
        </div>
      </main>
    </div>
  );
}
