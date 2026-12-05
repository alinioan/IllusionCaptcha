import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ChallengeWorkspace } from './components/challenge/ChallengeWorkspace';
import { ChallengeDefinition, ChallengeResponsePayload } from './types/challenge.types';
import {
    mapBackendChallengeToDefinition,
    SessionResponse,
    startNewSession,
    submitSessionAnswer,
} from './services/captchaApi';
import verifiedImg from './images/human.png';
import unverifiedImg from './images/robot.png';

const SESSION_TOTAL_TESTS = 5;
const SESSION_MIN_PASSES = 4;

export function App() {
    const [session, setSession] = useState<SessionResponse | null>(null);
    const [isStartingSession, setIsStartingSession] = useState(true);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [apiError, setApiError] = useState<string | null>(null);
    const [imgError, setImgError] = useState(false);

    const [showAccessibility, setShowAccessibility] = useState(false);
    const [pressedNewSession, setPressedNewSession] = useState(false);

    const initSession = useCallback(async () => {
        setIsStartingSession(true);
        setApiError(null);
        setImgError(false);
        setPressedNewSession(true);
        window.setTimeout(() => setPressedNewSession(false), 180);

        try {
            const started = await startNewSession({
                totalTests: SESSION_TOTAL_TESTS,
                minPassesRequired: SESSION_MIN_PASSES,
            });
            setSession(started);
        } catch (err) {
            setApiError(
                err instanceof Error ? err.message : 'Nu s-a putut inițializa sesiunea.'
            );
        } finally {
            setIsStartingSession(false);
        }
    }, []);

    useEffect(() => {
        void initSession();
    }, [initSession]);

    const currentChallenge: ChallengeDefinition | null = useMemo(() => {
        if (!session?.challenge || session.status !== 'in_progress') {
            return null;
        }
        return mapBackendChallengeToDefinition(session.challenge, {
            current: session.current_test,
            total: session.total_tests,
        });
    }, [session]);

    const handleSubmission = async (payload: ChallengeResponsePayload) => {
        if (!session?.session_id || isSubmitting) return;

        setIsSubmitting(true);
        setApiError(null);

        try {
            const updatedSession = await submitSessionAnswer(session.session_id, payload);
            setSession(updatedSession);
        } catch (err) {
            setApiError(
                err instanceof Error ? err.message : 'Eroare la trimiterea răspunsului.'
            );
        } finally {
            setIsSubmitting(false);
        }
    };

    const isVerified = session?.status === 'VERIFIED_HUMAN';
    const progressCurrent = session
        ? session.status === 'in_progress'
            ? session.current_test
            : session.total_tests
        : 0;
    const progressTotal = session?.total_tests ?? SESSION_TOTAL_TESTS;
    const headerCategoryLabel = currentChallenge
        ? currentChallenge.category
        : session?.status === 'VERIFIED_HUMAN'
            ? 'Verified'
            : session?.status === 'VERIFICATION_FAILED'
                ? 'Neverificat'
                : 'Sesiune';

    const finalImageUrl = isVerified ? verifiedImg : unverifiedImg;

    return (
        <div className="min-h-screen bg-[#F4F5FA] px-4 py-8 text-slate-900">
            {/* Top Navbar cu Logo, progres sesiune și buton pentru sesiune nouă */}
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

                {/* Pilulă de sesiune + buton de generare a unei sesiuni noi */}
                <div className="mr-28 inline-flex items-center gap-3 rounded-2xl border border-indigo-200/80 bg-gradient-to-r from-white via-indigo-50/45 to-cyan-50/40 px-3.5 py-1.5 shadow-[0_2px_10px_-3px_rgba(79,70,229,0.12)]">
                    <div className="tabular-nums-ui min-w-[184px] text-center">
                        <span className="text-xs font-semibold text-slate-600">
                            {progressCurrent} / {progressTotal}
                        </span>
                        <span className="mx-2 text-cyan-500">•</span>
                        <span className="text-sm font-bold text-indigo-700">
                            {headerCategoryLabel}
                        </span>
                    </div>

                    <button
                        type="button"
                        onClick={() => void initSession()}
                        disabled={isStartingSession || isSubmitting}
                        className={`rounded-xl bg-indigo-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-[0_2px_8px_-2px_rgba(79,70,229,0.35)] transition-all hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60 active:bg-indigo-800 ${
                            pressedNewSession ? 'scale-95' : ''
                        }`}
                    >
                        {isStartingSession ? 'Se încarcă...' : 'Sesiune nouă'}
                    </button>
                </div>
            </div>

            {/* Mesaj de eroare API */}
            {apiError && (
                <div className="mx-auto mb-6 max-w-6xl rounded-2xl border border-rose-200 bg-white p-4 text-xs text-rose-800 shadow-[0_4px_18px_-8px_rgba(15,23,42,0.06)]">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="font-bold">Eroare conexiune backend: {apiError}</span>
                        <button
                            type="button"
                            onClick={() => void initSession()}
                            className="rounded-xl bg-indigo-600 px-3 py-1.5 font-bold text-white hover:bg-indigo-700"
                        >
                            Reîncearcă sesiunea
                        </button>
                    </div>
                </div>
            )}

            {/* Spațiul principal: provocarea activă sau doar Verified / Neverificat + poză */}
            {isStartingSession && !session ? (
                <div className="mx-auto max-w-6xl rounded-2xl border border-slate-200/90 bg-white p-8 text-center text-sm font-medium text-slate-600 shadow-[0_6px_24px_-10px_rgba(15,23,42,0.07)]">
                    Se inițializează sesiunea pe server...
                </div>
            ) : currentChallenge && session?.status === 'in_progress' ? (
                <ChallengeWorkspace
                    key={`${session.session_id}-${currentChallenge.id}-${session.current_test}`}
                    challenge={currentChallenge}
                    onSubmit={(payload) => void handleSubmission(payload)}
                    onOpenAccessibilityFallback={() => setShowAccessibility(true)}
                />
            ) : session ? (
                <div className="mx-auto flex max-w-xl flex-col items-center justify-center rounded-2xl border border-slate-200/90 bg-white p-10 text-center shadow-[0_6px_24px_-10px_rgba(15,23,42,0.07)]">
                    {finalImageUrl && !imgError ? (
                        <img
                            src={finalImageUrl}
                            alt={isVerified ? 'Verified' : 'Neverificat'}
                            onError={() => setImgError(true)}
                            className="h-32 w-32 object-contain"
                        />
                    ) : isVerified ? (
                        <div className="flex h-32 w-32 items-center justify-center rounded-2xl bg-indigo-50/80 border border-indigo-100">
                            <svg width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
                                <circle cx="42" cy="27" r="14" fill="#4f46e5" fillOpacity="0.16" stroke="#4f46e5" strokeWidth="3" />
                                <path d="M18 68c0-13.255 10.745-24 24-24s24 10.745 24 24" stroke="#4f46e5" strokeWidth="3" strokeLinecap="round" />
                                <circle cx="62" cy="60" r="13" fill="#0891b2" />
                                <path d="M56.5 60.5l3.5 3.5 7-7" stroke="#ffffff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
                            </svg>
                        </div>
                    ) : (
                        <div className="flex h-32 w-32 items-center justify-center rounded-2xl bg-slate-100 border border-slate-200">
                            <svg width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
                                <line x1="42" y1="10" x2="42" y2="22" stroke="#475569" strokeWidth="3" strokeLinecap="round" />
                                <circle cx="42" cy="9" r="3.5" fill="#0891b2" />
                                <rect x="20" y="22" width="44" height="38" rx="10" fill="#ffffff" stroke="#475569" strokeWidth="3" />
                                <circle cx="33" cy="39" r="4" fill="#475569" />
                                <circle cx="51" cy="39" r="4" fill="#475569" />
                                <path d="M32 50h20" stroke="#475569" strokeWidth="3" strokeLinecap="round" />
                            </svg>
                        </div>
                    )}

                    <h2
                        className={`mt-5 text-2xl font-extrabold tracking-tight ${
                            isVerified ? 'text-indigo-700' : 'text-slate-800'
                        }`}
                    >
                        {isVerified ? 'Verified' : 'Neverificat'}
                    </h2>

                    <button
                        type="button"
                        onClick={() => void initSession()}
                        className="mt-6 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-bold text-white shadow-[0_2px_8px_-2px_rgba(79,70,229,0.35)] transition-colors hover:bg-indigo-700 active:bg-indigo-800"
                    >
                        Sesiune nouă
                    </button>
                </div>
            ) : null}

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