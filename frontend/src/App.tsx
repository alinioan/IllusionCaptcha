import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { TEST_DEFINITIONS } from './config/testDefinitions';
import { ChallengeWorkspace } from './components/challenge/ChallengeWorkspace';
import { ChallengeDefinition, ChallengeResponsePayload } from './types/challenge.types';
import { evaluateMockResponse, MockEvaluationResult } from './utils/evaluator';
import { AgentBadge, AgentVerdict } from './components/common/AgentBadge';
import { classifyAgentVerdict, VerdictDecision } from './utils/agentClassifier';

interface SubmissionRecord {
    id: string;
    challengeId: string;
    category: string;
    verdictKind: AgentVerdict;
    confidence: number;
    reasons: string[];
    responseTimeMs: number;
    payload: ChallengeResponsePayload;
    evaluation: MockEvaluationResult;
}

function shuffleChallenges(items: ChallengeDefinition[]): ChallengeDefinition[] {
    const copy = [...items];
    for (let i = copy.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
}

export function App() {
    const [currentIndex, setCurrentIndex] = useState(0);
    const [lastSubmission, setLastSubmission] = useState<ChallengeResponsePayload | null>(null);
    const [showAccessibility, setShowAccessibility] = useState(false);
    const [pressedNav, setPressedNav] = useState<'prev' | 'next' | null>(null);
    const [lastEvaluation, setLastEvaluation] = useState<MockEvaluationResult | null>(null);
    const [lastVerdict, setLastVerdict] = useState<VerdictDecision | null>(null);
    const [submissionsHistory, setSubmissionsHistory] = useState<SubmissionRecord[]>([]);

    // Se amestecă automat o singură dată la încărcarea / reîncărcarea aplicației
    const orderedChallenges = useMemo(() => {
        return shuffleChallenges(TEST_DEFINITIONS);
    }, []);

    const totalChallenges = orderedChallenges.length;
    const currentChallenge = orderedChallenges[currentIndex];

    const triggerNavFeedback = (dir: 'prev' | 'next') => {
        setPressedNav(dir);
        window.setTimeout(() => {
            setPressedNav((prev) => (prev === dir ? null : prev));
        }, 150);
    };

    const goToPrev = useCallback(() => {
        if (totalChallenges === 0) return;
        triggerNavFeedback('prev');
        setCurrentIndex((prev) => (prev > 0 ? prev - 1 : totalChallenges - 1));
    }, [totalChallenges]);

    const goToNext = useCallback(() => {
        if (totalChallenges === 0) return;
        triggerNavFeedback('next');
        setCurrentIndex((prev) => (prev < totalChallenges - 1 ? prev + 1 : 0));
    }, [totalChallenges]);

    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            const target = e.target as HTMLElement | null;
            if (
                target &&
                (target.tagName === 'INPUT' ||
                    target.tagName === 'TEXTAREA' ||
                    target.tagName === 'SELECT' ||
                    target.isContentEditable)
            ) {
                return;
            }

            if (e.key === 'ArrowLeft') {
                e.preventDefault();
                goToPrev();
            } else if (e.key === 'ArrowRight') {
                e.preventDefault();
                goToNext();
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [goToPrev, goToNext]);

    const handleSubmission = (payload: ChallengeResponsePayload) => {
        const challengeDef =
            orderedChallenges.find((item) => item.id === payload.challengeId) ?? currentChallenge;
        const mockResult = evaluateMockResponse(payload, challengeDef);

        const decision = classifyAgentVerdict({
            payload,
            evaluation: {
                passed: mockResult.verdict === 'PASS',
                score: mockResult.verdict === 'PASS' ? 1 : mockResult.verdict === 'FAIL' ? 0.15 : 0,
                reason: mockResult.reason,
            },
            recentAnswers: submissionsHistory.map((item) => ({
                challengeId: item.challengeId,
                category: item.category,
                answer: item.payload.answer,
                responseTimeMs: item.responseTimeMs,
            })),
        });

        const responseTimeMs =
            payload.telemetry?.response_time_ms ?? mockResult.responseTimeMs ?? 0;

        const record: SubmissionRecord = {
            id: `${payload.challengeId}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
            challengeId: payload.challengeId,
            category: payload.category,
            verdictKind: decision.verdict,
            confidence: decision.confidence,
            reasons: decision.reasons,
            responseTimeMs,
            payload,
            evaluation: mockResult,
        };

        setLastSubmission(payload);
        setLastEvaluation(mockResult);
        setLastVerdict(decision);
        setSubmissionsHistory((prev) => [record, ...prev]);

        if (currentIndex < totalChallenges - 1) {
            setCurrentIndex((prev) => prev + 1);
        }
    };

    if (!currentChallenge) return null;

    return (
        <div className="min-h-screen bg-[#F4F5FA] px-4 py-8 text-slate-900">
            {/* Top Navbar cu Logo și pilulă de progres */}
            <div className="mx-auto mb-7 flex max-w-6xl flex-wrap items-center justify-between gap-4 px-1">
                <header className="flex items-center">
                    <h1 className="flex items-center gap-3 text-xl font-extrabold tracking-widest text-slate-900">
                        <svg
                            aria-hidden="true"
                            width="30"
                            height="32"
                            viewBox="0 0 30 32"
                            className="shrink-0"
                        >
                            <defs>
                                <linearGradient id="opticOpticGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                                    <stop offset="0%" stopColor="#4f46e5" />
                                    <stop offset="55%" stopColor="#7c3aed" />
                                    <stop offset="100%" stopColor="#0891b2" />
                                </linearGradient>
                            </defs>
                            <path
                                d="M2 1v30 M8 4v24 M14 6v20 M20 7v18 M26 9v14"
                                fill="none"
                                stroke="url(#opticOpticGrad)"
                                strokeWidth="3"
                                strokeLinecap="round"
                            />
                        </svg>
                        <span>ILLUSION CAPTCHA</span>
                    </h1>
                </header>

                {/* Pilulă de navigare cu tentă cromatică discretă */}
                <div className="mr-28 inline-flex items-center gap-3.5 rounded-2xl border border-indigo-200/80 bg-gradient-to-r from-white via-indigo-50/45 to-cyan-50/40 px-3 py-1.5 shadow-[0_2px_10px_-3px_rgba(79,70,229,0.12)]">
                    <button
                        type="button"
                        onClick={goToPrev}
                        aria-label="Iluzia anterioară"
                        className={`flex h-8 w-8 items-center justify-center rounded-xl border text-sm font-bold transition-all ${
                            pressedNav === 'prev'
                                ? 'scale-90 border-indigo-600 bg-indigo-600 text-white shadow-inner'
                                : 'border-slate-200/90 bg-white text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/60 active:scale-95'
                        }`}
                    >
                        &lt;
                    </button>

                    <div className="tabular-nums-ui min-w-[184px] text-center">
                        <span className="text-xs font-semibold text-slate-600">
                            {currentIndex + 1} / {totalChallenges}
                        </span>
                        <span className="mx-2 text-cyan-500">•</span>
                        <span className="text-sm font-bold text-indigo-700">
                            {currentChallenge.category}
                        </span>
                    </div>

                    <button
                        type="button"
                        onClick={goToNext}
                        aria-label="Următoarea iluzie"
                        className={`flex h-8 w-8 items-center justify-center rounded-xl border text-sm font-bold transition-all ${
                            pressedNav === 'next'
                                ? 'scale-90 border-indigo-600 bg-indigo-600 text-white shadow-inner'
                                : 'border-slate-200/90 bg-white text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/60 active:scale-95'
                        }`}
                    >
                        &gt;
                    </button>
                </div>
            </div>

            {/* Spațiul principal Stânga (Întrebări) / Dreapta (Imagini) */}
            <ChallengeWorkspace
                challenge={currentChallenge}
                onSubmit={handleSubmission}
                onOpenAccessibilityFallback={() => setShowAccessibility(true)}
            />

            {/* Afișare evaluare mock și payload trimis pentru ultimul răspuns */}
            {lastEvaluation && (
                <div className="mx-auto mt-6 max-w-6xl rounded-2xl border border-slate-200/90 bg-white p-4 text-xs shadow-[0_6px_24px_-10px_rgba(15,23,42,0.07)]">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2.5">
                            <span className="font-bold text-slate-800">
                                Mock Server Evaluation — {lastEvaluation.category}
                            </span>

                            {lastVerdict && (
                                <AgentBadge
                                    kind={lastVerdict.verdict}
                                    label={`${lastVerdict.verdict === 'human' ? 'Human' : 'AI'} • ${lastVerdict.confidence}%`}
                                />
                            )}
                        </div>

                        <span
                            className={`rounded-xl px-2.5 py-0.5 font-bold ${
                                lastEvaluation.verdict === 'PASS'
                                    ? 'bg-emerald-100 text-emerald-800'
                                    : lastEvaluation.verdict === 'FAIL'
                                        ? 'bg-rose-100 text-rose-800'
                                        : 'bg-amber-100 text-amber-800'
                            }`}
                        >
                            {lastEvaluation.verdict}
                        </span>
                    </div>

                    <p className="mt-2 text-slate-600">{lastEvaluation.reason}</p>

                    {lastVerdict && lastVerdict.reasons.length > 0 && (
                        <p className="mt-1 text-slate-500">
                            Semnale AI/Human: {lastVerdict.reasons.join(' • ')}
                        </p>
                    )}

                    <p className="tabular-nums-ui mt-1 text-slate-400">
                        Time: {lastEvaluation.responseTimeMs} ms | Flag: {lastEvaluation.telemetryFlag}
                    </p>

                    {lastSubmission && (
                        <pre className="mt-3 overflow-x-auto rounded-xl bg-slate-900 p-3 text-emerald-400">
                            {JSON.stringify(lastSubmission, null, 2)}
                        </pre>
                    )}
                </div>
            )}

            {/* Istoric răspunsuri cu badge 2D AI / Human după fiecare răspuns trimis */}
            {submissionsHistory.length > 0 && (
                <div className="mx-auto mt-5 max-w-6xl space-y-2.5">
                    <div className="flex items-center justify-between px-1">
                        <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                            Răspunsuri trimise ({submissionsHistory.length})
                        </span>
                    </div>

                    {submissionsHistory.map((item) => (
                        <div
                            key={item.id}
                            className="rounded-2xl border border-slate-200/90 bg-white px-4 py-3 text-xs shadow-[0_4px_18px_-8px_rgba(15,23,42,0.06)]"
                        >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <div className="flex flex-wrap items-center gap-2.5">
                                    <span className="font-bold text-slate-800">{item.category}</span>
                                    <AgentBadge
                                        kind={item.verdictKind}
                                        label={`${item.verdictKind === 'human' ? 'Human' : 'AI'} • ${item.confidence}%`}
                                    />
                                    <span
                                        className={`rounded-xl px-2 py-0.5 font-bold ${
                                            item.evaluation.verdict === 'PASS'
                                                ? 'bg-emerald-50 text-emerald-700'
                                                : item.evaluation.verdict === 'FAIL'
                                                    ? 'bg-rose-50 text-rose-700'
                                                    : 'bg-amber-50 text-amber-700'
                                        }`}
                                    >
                                        {item.evaluation.verdict}
                                    </span>
                                </div>

                                <span className="tabular-nums-ui font-semibold text-slate-500">
                                    {item.responseTimeMs} ms
                                </span>
                            </div>

                            <p className="mt-1.5 text-slate-600">{item.evaluation.reason}</p>
                            {item.reasons.length > 0 && (
                                <p className="mt-1 text-[11px] text-slate-400">
                                    {item.reasons.join(' • ')}
                                </p>
                            )}
                        </div>
                    ))}
                </div>
            )}

            {/* Modal fallback accesibilitate */}
            {showAccessibility && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
                    <div className="max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
                        <h2 className="text-base font-semibold text-slate-900">
                            Alternative Verification Path
                        </h2>
                        <p className="mt-2 text-sm text-slate-600">
                            If high-contrast patterns or motion stimuli cause discomfort, you can complete an
                            audio or standard verification check instead.
                        </p>
                        <div className="mt-5 flex justify-end">
                            <button
                                type="button"
                                onClick={() => setShowAccessibility(false)}
                                className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-indigo-700"
                            >
                                Close
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default App;