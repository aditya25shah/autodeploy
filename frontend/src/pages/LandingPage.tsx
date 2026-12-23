import { Link } from 'react-router-dom';
import {
  ArrowRight,
  GitBranch,
  Github,
  ShieldCheck,
  Container,
  Activity,
  Terminal,
  Zap,
  CheckCircle2,
  Workflow,
  Rocket,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: GitBranch,
    title: 'Webhook-Driven Pipelines',
    description:
      'Connect GitHub repositories and trigger verified CI/CD workflows automatically on every push to your deployment branch.',
  },
  {
    icon: ShieldCheck,
    title: 'HMAC & CI Gate Enforcement',
    description:
      'Every webhook is verified with HMAC-SHA256 signatures. Failed tests or quality checks automatically block deployment.',
  },
  {
    icon: Container,
    title: 'Multi-Stage Docker Builds',
    description:
      'Builds reproducible, minimal production images using multi-stage Dockerfiles with container health checks and Nginx.',
  },
  {
    icon: Activity,
    title: 'Real-Time Stage Tracking',
    description:
      'Inspect all 6 stages from source checkout through automated testing, code quality checks, Docker build, and deployment.',
  },
  {
    icon: Terminal,
    title: 'Structured Execution Logs',
    description:
      'Filter logs by pipeline, stage, severity level, or keyword in a fast terminal-grade inspection interface.',
  },
  {
    icon: Rocket,
    title: 'Automated Deployments',
    description:
      'Trigger Render deploy hooks or custom deployment webhooks only after every preceding CI stage passes.',
  },
];

const WORKFLOW_STEPS = [
  { step: '01', title: 'Connect Repository', detail: 'Link your GitHub account and select a target deployment branch.' },
  { step: '02', title: 'Push Code', detail: 'GitHub fires a signed push webhook directly to your AutoDeploy backend.' },
  { step: '03', title: 'Test & Containerize', detail: 'GitHub Actions installs deps, runs pytest/vitest, lints, and builds Docker images.' },
  { step: '04', title: 'Deploy & Monitor', detail: 'Passing builds trigger deployment and stream status & logs back to the dashboard.' },
];

const STACK = [
  'React',
  'TypeScript',
  'Tailwind CSS',
  'FastAPI',
  'SQLAlchemy',
  'GitHub Actions',
  'Docker',
  'Nginx',
  'SQLite / PostgreSQL',
];

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#0a0a0b] text-zinc-100">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-[#1f1f24] bg-[#0a0a0b]/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md border border-zinc-700 bg-zinc-900">
              <Zap className="h-3.5 w-3.5 text-zinc-100" />
            </div>
            <span className="text-sm font-semibold tracking-tight">AutoDeploy</span>
          </Link>

          <nav className="hidden items-center gap-6 text-xs text-zinc-400 md:flex">
            <a href="#features" className="transition-colors hover:text-zinc-100">
              Features
            </a>
            <a href="#workflow" className="transition-colors hover:text-zinc-100">
              How it works
            </a>
            <a href="#stack" className="transition-colors hover:text-zinc-100">
              Stack
            </a>
          </nav>

          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3.5 py-1.5 text-xs font-medium text-zinc-950 transition-colors hover:bg-white"
              >
                Open Dashboard
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-xs font-medium text-zinc-400 transition-colors hover:text-zinc-100"
                >
                  Sign in
                </Link>
                <Link
                  to="/login?mode=register"
                  className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3.5 py-1.5 text-xs font-medium text-zinc-950 transition-colors hover:bg-white"
                >
                  Get Started
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-6xl px-6 pt-24 pb-20">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-[#242429] bg-[#111113] px-3 py-1 text-[11px] font-medium text-zinc-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            Automated CI/CD Pipeline & Web Deployment Platform
          </div>
          <h1 className="mt-6 text-4xl font-semibold tracking-tight text-zinc-100 sm:text-6xl">
            Ship Code.
            <br />
            <span className="text-zinc-400">Automatically.</span>
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-zinc-400">
            Connect your GitHub repositories, verify webhooks, run automated tests and code quality
            checks on GitHub Actions, build multi-stage Docker images, and deploy with zero manual
            steps.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              to={user ? '/dashboard' : '/login?mode=register'}
              className="inline-flex items-center gap-2 rounded-md bg-zinc-100 px-5 py-2.5 text-sm font-medium text-zinc-950 transition-colors hover:bg-white"
            >
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to={user ? '/settings' : '/login'}
              className="inline-flex items-center gap-2 rounded-md border border-[#2b2b31] bg-[#111113] px-5 py-2.5 text-sm font-medium text-zinc-200 transition-colors hover:border-zinc-600 hover:bg-[#161619]"
            >
              <Github className="h-4 w-4" />
              Connect GitHub
            </Link>
          </div>
        </div>

        {/* Minimal pipeline preview card */}
        <div className="mt-16 overflow-hidden rounded-xl border border-[#242429] bg-[#111113]">
          <div className="flex items-center justify-between border-b border-[#242429] px-5 py-3">
            <div className="flex items-center gap-2 text-xs text-zinc-400">
              <Workflow className="h-3.5 w-3.5" />
              <span className="font-mono text-zinc-200">autodeploy-ci.yml</span>
              <span className="text-zinc-600">·</span>
              <span className="font-mono">main</span>
            </div>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-medium text-emerald-400">
              <CheckCircle2 className="h-3 w-3" />
              6 stages defined
            </span>
          </div>
          <div className="grid grid-cols-2 gap-px bg-[#242429] sm:grid-cols-3 lg:grid-cols-6">
            {[
              'Source Checkout',
              'Dependency Install',
              'Automated Testing',
              'Code Quality',
              'Docker Build',
              'Deployment',
            ].map((stage, i) => (
              <div key={stage} className="bg-[#0e0e10] p-4">
                <div className="font-mono text-[10px] text-zinc-500">0{i + 1}</div>
                <div className="mt-1.5 text-xs font-medium text-zinc-200">{stage}</div>
                <div className="mt-2 h-1 w-full rounded-full bg-zinc-800">
                  <div className="h-1 w-full rounded-full bg-emerald-500/70" />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="border-t border-[#1f1f24] py-20">
        <div className="mx-auto max-w-6xl px-6">
          <div className="max-w-xl">
            <h2 className="text-2xl font-semibold tracking-tight text-zinc-100">
              Built for disciplined delivery
            </h2>
            <p className="mt-2 text-sm text-zinc-400">
              No arbitrary code execution on the API server, no leaked tokens, and strict CI gates
              before every production deployment.
            </p>
          </div>

          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(({ icon: Icon, title, description }) => (
              <div
                key={title}
                className="rounded-lg border border-[#242429] bg-[#111113] p-5 transition-colors hover:border-[#32323a]"
              >
                <div className="flex h-8 w-8 items-center justify-center rounded-md border border-[#2b2b31] bg-[#161619] text-zinc-300">
                  <Icon className="h-4 w-4" />
                </div>
                <h3 className="mt-4 text-sm font-medium text-zinc-100">{title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-400">{description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="workflow" className="border-t border-[#1f1f24] py-20">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-2xl font-semibold tracking-tight text-zinc-100">How it works</h2>
          <div className="mt-10 grid gap-4 md:grid-cols-4">
            {WORKFLOW_STEPS.map(({ step, title, detail }) => (
              <div key={step} className="rounded-lg border border-[#242429] bg-[#111113] p-5">
                <span className="font-mono text-xs text-zinc-500">{step}</span>
                <h3 className="mt-2 text-sm font-medium text-zinc-100">{title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-zinc-400">{detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Stack */}
      <section id="stack" className="border-t border-[#1f1f24] py-16">
        <div className="mx-auto max-w-6xl px-6">
          <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Technology Stack
          </p>
          <div className="mt-5 flex flex-wrap gap-2">
            {STACK.map((item) => (
              <span
                key={item}
                className="rounded-md border border-[#242429] bg-[#111113] px-3 py-1.5 font-mono text-xs text-zinc-300"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#1f1f24] py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 text-xs text-zinc-500 sm:flex-row">
          <div className="flex items-center gap-2">
            <Zap className="h-3.5 w-3.5 text-zinc-400" />
            <span>AutoDeploy CI/CD Platform</span>
          </div>
          <span>Production-ready DevOps automation with FastAPI, React, Docker & GitHub Actions.</span>
        </div>
      </footer>
    </div>
  );
}
