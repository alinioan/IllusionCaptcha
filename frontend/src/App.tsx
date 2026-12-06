import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ChallengeWorkspace } from './components/challenge/ChallengeWorkspace';
import { HomeLogo } from './components/common/HomeLogo';
import { PresentationDeck } from './components/presentation/PresentationDeck';
import { ChallengeDefinition, ChallengeResponsePayload } from './types/challenge.types';
import {
    mapBackendChallengeToDefinition,
    SessionResponse,
    startNewSession,
    submitSessionAnswer,
} from './services/captchaApi';
import verifiedImg from './images/human.png';
import unverifiedImg from './images/robot.png';
import { formatNumber, getChallengeName, getCopy, Language } from './i18n';

type AppView = 'landing' | 'presentation' | 'test';
type TestMode = 'human' | 'ai';

const SESSION_TOTAL_TESTS = 5;

const STAR_COLORS = ['#8351d8', '#ed65b9', '#69a5dc', '#f0b94c', '#9ec8ba'];

/**
 * Configurează aici răspunsurile AI pentru fiecare întrebare.
 * Poți potrivi după `challenge.id`, `challenge.category` sau `challenge.inputType`.
 */
function getAiAnswer(challenge: ChallengeDefinition): any {
    const predefinedById: Record<string, any> = {
        // Exemplu: 'kinetic-camouflage-1': 'Niciun obiect ascuns',
    };

    if (challenge.id in predefinedById) {
        return predefinedById[challenge.id];
    }

    if (challenge.inputType === 'comparative_slider') {
        const min = challenge.sliderConfig?.min ?? -100;
        const max = challenge.sliderConfig?.max ?? 100;
        return Math.round((min + max) / 2);
    }

    if (challenge.inputType === 'radio_plus_slider') {
        const firstOption = challenge.options?.[0]?.value ?? '';
        const defaultSlider = challenge.sliderConfig?.defaultValue ?? 0;
        return { option: firstOption, slider: defaultSlider };
    }

    return challenge.options?.[0]?.value ?? null;
}

function Starfield({ celebration = false }: { celebration?: boolean }) {
    const stars = useMemo(
        () =>
            Array.from({ length: celebration ? 54 : 32 }, (_, index) => ({
                id: index,
                x: (index * 37 + 11) % 97,
                y: (index * 61 + 7) % 94,
                size: 10 + ((index * 7) % (celebration ? 22 : 13)),
                delay: -((index * 0.41) % 7),
                duration: 5 + (index % 6),
                color: STAR_COLORS[index % STAR_COLORS.length],
                glyph: index % 3 === 0 ? '✦' : '✧',
            })),
        [celebration]
    );

    return (
        <div className={`starfield ${celebration ? 'celebration-stars' : ''}`} aria-hidden="true">
            {stars.map((star) => (
                <span
                    key={star.id}
                    style={
                        {
                            left: `${star.x}%`,
                            top: `${star.y}%`,
                            fontSize: star.size,
                            color: star.color,
                            animationDelay: `${star.delay}s`,
                            animationDuration: `${star.duration}s`,
                            '--star-drift-x': `${(star.id % 2 ? 1 : -1) * (12 + (star.id % 24))}px`,
                            '--star-drift-y': `${-10 - (star.id % 28)}px`,
                        } as React.CSSProperties
                    }
                >
                    {star.glyph}
                </span>
            ))}
        </div>
    );
}

export function App() {
    const [view, setView] = useState<AppView>('landing');
    const [presentationSlide, setPresentationSlide] = useState(0);
    const [testMode, setTestMode] = useState<TestMode>('human');
    const [aiPhase, setAiPhase] = useState<'idle' | 'scanning' | 'selected'>('idle');

    const [language, setLanguage] = useState<Language>(() => {
        const saved = window.localStorage.getItem('illusion-captcha-language');
        return saved === 'en' ? 'en' : 'ro';
    });
    const homeNavigation = useRef(0);
    const [session, setSession] = useState<SessionResponse | null>(null);
    const [isStartingSession, setIsStartingSession] = useState(false);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [apiError, setApiError] = useState<'startFailed' | 'submitFailed' | null>(null);
    const [imgError, setImgError] = useState(false);

    const [pressedNewSession, setPressedNewSession] = useState(false);
    const copy = getCopy(language);

    useEffect(() => {
        window.localStorage.setItem('illusion-captcha-language', language);
        document.documentElement.lang = language;
        document.title = copy.pageTitle;
        document.querySelector('meta[name="description"]')?.setAttribute('content', copy.pageDescription);
    }, [copy, language]);

    const goHome = () => {
        homeNavigation.current += 1;
        setView('landing');
        setSession(null);
        setIsStartingSession(false);
        setIsSubmitting(false);
        setApiError(null);
        window.scrollTo({ top: 0, behavior: 'instant' });
    };

    const initSession = useCallback(async () => {
        const navigation = homeNavigation.current;
        setIsStartingSession(true);
        setApiError(null);
        setImgError(false);
        setAiPhase('idle');
        setPressedNewSession(true);
        window.setTimeout(() => setPressedNewSession(false), 180);

        try {
            const started = await startNewSession({
                totalTests: SESSION_TOTAL_TESTS,
            });
            if (navigation === homeNavigation.current) setSession(started);
        } catch {
            if (navigation !== homeNavigation.current) return;
            setApiError('startFailed');
        } finally {
            if (navigation === homeNavigation.current) setIsStartingSession(false);
        }
    }, []);

    const startTestWithMode = useCallback(
        (mode: TestMode) => {
            setTestMode(mode);
            setView('test');
            void initSession();
        },
        [initSession]
    );

    const currentChallenge: ChallengeDefinition | null = useMemo(() => {
        if (!session?.challenge || session.status !== 'in_progress') {
            return null;
        }
        return mapBackendChallengeToDefinition(
            session.challenge,
            {
                current: session.current_test,
                total: session.total_tests,
            },
            language
        );
    }, [language, session]);

    const handleSubmission = useCallback(
        async (payload: ChallengeResponsePayload) => {
            if (!session?.session_id || isSubmitting) return;

            const navigation = homeNavigation.current;
            setIsSubmitting(true);
            setApiError(null);

            const extraDelayMs = testMode === 'ai' ? 2000 : 0;

            try {
                const [updatedSession] = await Promise.all([
                    submitSessionAnswer(session.session_id, session.current_test, payload),
                    extraDelayMs > 0
                        ? new Promise((resolve) => window.setTimeout(resolve, extraDelayMs))
                        : Promise.resolve(),
                ]);
                if (navigation === homeNavigation.current) setSession(updatedSession);
            } catch {
                if (navigation !== homeNavigation.current) return;
                setApiError('submitFailed');
            } finally {
                if (navigation === homeNavigation.current) setIsSubmitting(false);
            }
        },
        [isSubmitting, session?.current_test, session?.session_id, testMode]
    );

    useEffect(() => {
        if (view !== 'test' || testMode !== 'ai' || !currentChallenge || isSubmitting) {
            setAiPhase('idle');
            return;
        }

        const aiAnswer = getAiAnswer(currentChallenge);
        setAiPhase('scanning');

        const selectTimer = window.setTimeout(() => {
            setAiPhase('selected');
            const option = typeof aiAnswer === 'string' ? aiAnswer : aiAnswer?.option;
            const radio = Array.from(
                document.querySelectorAll<HTMLInputElement>('.answer-ui input[type="radio"]')
            ).find((input) => input.value === option);
            radio?.click();
        }, 1200);

        const submitTimer = window.setTimeout(() => {
            void handleSubmission({
                challengeId: currentChallenge.id,
                category: currentChallenge.category,
                answer: aiAnswer,
                telemetry: { source: 'ai-demo' } as any,
            });
        }, 4300);

        return () => {
            window.clearTimeout(selectTimer);
            window.clearTimeout(submitTimer);
        };
    }, [currentChallenge, handleSubmission, isSubmitting, testMode, view]);

    const isVerified = session?.status === 'VERIFIED_HUMAN';
    const progressCurrent = session?.current_test ?? 0;
    const progressTotal = session?.total_tests ?? SESSION_TOTAL_TESTS;
    const progressLabel =
        progressTotal > SESSION_TOTAL_TESTS
            ? String(progressCurrent)
            : `${progressCurrent} / ${progressTotal}`;
    const headerCategoryLabel = currentChallenge
        ? getChallengeName(currentChallenge.category, language)
        : session?.status === 'VERIFIED_HUMAN'
            ? copy.verified
            : session?.status === 'VERIFICATION_FAILED'
                ? copy.unverified
                : copy.session;

    const aiAnswer = testMode === 'ai' && currentChallenge ? getAiAnswer(currentChallenge) : null;
    const aiOption = typeof aiAnswer === 'string' ? aiAnswer : aiAnswer?.option;
    const aiChosenPreview =
        typeof aiAnswer === 'number'
            ? formatNumber(aiAnswer, language)
            : currentChallenge?.options?.find((option) => option.value === aiOption)?.label;

    const hideLogo = view === 'presentation';
    const hideLanguageSwitch =
        view === 'presentation' && (presentationSlide === 0 || presentationSlide === 1);

    const finalImageUrl = isVerified ? verifiedImg : unverifiedImg;

    return (
        <div className="app-shell">
            <Starfield />
            <div className="app-header">
                {!hideLogo && (
                    <header className="brand-lockup">
                        <HomeLogo language={language} onClick={goHome} />
                        <p className="hand-note">{copy.tagline}</p>
                    </header>
                )}

                <div className={`header-actions ${hideLogo ? 'ml-auto' : ''}`}>
                    <div className="flex flex-wrap items-center gap-3">
                        {!hideLanguageSwitch && (
                            <div className="language-switch" aria-label={copy.selectLanguage}>
                                {(['ro', 'en'] as const).map((option) => (
                                    <button
                                        key={option}
                                        type="button"
                                        onClick={() => setLanguage(option)}
                                        aria-pressed={language === option}
                                        className={language === option ? 'is-active' : ''}
                                    >
                                        {option}
                                    </button>
                                ))}
                            </div>
                        )}

                        {view === 'test' && (
                            <>
                                <div className="progress-pill" aria-label={`${copy.progress}: ${progressLabel}`}>
                                    <span>{progressLabel}</span>
                                </div>
                                <div className="session-pill">
                                    <span>{copy.session}: </span>
                                    <strong>{headerCategoryLabel}</strong>
                                </div>
                                <button
                                    type="button"
                                    onClick={() => void initSession()}
                                    disabled={isStartingSession || isSubmitting}
                                    className={`new-session-button ${pressedNewSession ? 'scale-95' : ''}`}
                                >
                                    {isStartingSession ? copy.loading : copy.newSession}
                                </button>
                            </>
                        )}
                    </div>
                </div>
            </div>

            {apiError && view === 'test' && (
                <div className="mx-auto mb-6 max-w-[1280px] border border-[#B85A50] bg-[#FCFBF9] p-4 text-sm text-[#7A2E28]">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="min-w-0 break-words font-bold">
                            {copy.backendError}: {copy[apiError]}
                        </span>
                        <button
                            type="button"
                            onClick={() => void initSession()}
                            className="border border-[#18181B] bg-[#18181B] px-3 py-2 font-semibold text-white hover:bg-[#343438]"
                        >
                            {copy.retry}
                        </button>
                    </div>
                </div>
            )}

            {view === 'landing' ? (
                <div className="mx-auto flex w-full max-w-[920px] flex-1 flex-col items-center justify-center px-2 py-8 text-center sm:px-4">
                    <h2 className="question-title text-4xl sm:text-5xl">{copy.chooseHowToContinue}</h2>

                    <div className="mt-10 flex flex-wrap items-center justify-center gap-5">
                        <button
                            type="button"
                            onClick={() => {
                                setPresentationSlide(0);
                                setView('presentation');
                            }}
                            className="new-session-button px-7 py-4 text-base sm:text-lg"
                        >
                            {copy.openPresentation}
                        </button>
                        <button
                            type="button"
                            onClick={() => startTestWithMode('human')}
                            className="new-session-button px-7 py-4 text-base sm:text-lg"
                        >
                            {copy.openTest}
                        </button>
                    </div>
                </div>
            ) : view === 'presentation' ? (
                <PresentationDeck
                    language={language}
                    onSlideChange={setPresentationSlide}
                    onStartHumanTest={() => startTestWithMode('human')}
                    onStartAiDemo={() => startTestWithMode('ai')}
                    onBackToStart={goHome}
                />
            ) : isStartingSession && !session ? (
                <div className="mx-auto w-full max-w-[1280px] border border-[#E0DDD5] bg-[#FCFBF9] p-5 text-center text-sm text-[#64615B] sm:p-10">
                    {copy.initializing}
                </div>
            ) : currentChallenge && session?.status === 'in_progress' ? (
                <main className="challenge-main">
                    {testMode === 'ai' && (
                        <div className="mx-auto mb-4 flex w-full max-w-[76rem] items-center justify-between px-2">
                            <span className="hand-note">
                                {aiPhase === 'scanning'
                                    ? `✦ ${copy.aiScanningStimulus}`
                                    : aiPhase === 'selected' && aiChosenPreview
                                        ? `✦ ${language === 'ro' ? 'Răspunsul IA' : 'AI answer'}: ${aiChosenPreview}`
                                        : `✦ ${copy.aiDemo}`}
                            </span>
                        </div>
                    )}
                    <ChallengeWorkspace
                        key={`${session.session_id}-${currentChallenge.id}-${session.current_test}`}
                        challenge={currentChallenge}
                        protocolNumber={session.current_test}
                        language={language}
                        onSubmit={(payload) => void handleSubmission(payload)}
                        isSubmitting={isSubmitting}
                    />
                </main>
            ) : session ? (
                <div className="completion-wrap">
                    <Starfield celebration />
                    <div className="completion-card">
                        {finalImageUrl && !imgError ? (
                            <img
                                src={finalImageUrl}
                                alt={isVerified ? copy.verified : copy.unverified}
                                onError={() => setImgError(true)}
                                className="completion-illustration"
                            />
                        ) : isVerified ? (
                            <div className="completion-illustration flex items-center justify-center border border-[#D7D3CA] bg-[#F5F3EE]">
                                <svg width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
                                    <circle
                                        cx="42"
                                        cy="27"
                                        r="14"
                                        fill="#18181B"
                                        fillOpacity="0.08"
                                        stroke="#18181B"
                                        strokeWidth="3"
                                    />
                                    <path
                                        d="M18 68c0-13.255 10.745-24 24-24s24 10.745 24 24"
                                        stroke="#18181B"
                                        strokeWidth="3"
                                        strokeLinecap="round"
                                    />
                                    <circle cx="62" cy="60" r="13" fill="#18181B" />
                                    <path
                                        d="M56.5 60.5l3.5 3.5 7-7"
                                        stroke="#ffffff"
                                        strokeWidth="3"
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                    />
                                </svg>
                            </div>
                        ) : (
                            <div className="completion-illustration flex items-center justify-center border border-[#D7D3CA] bg-[#F5F3EE]">
                                <svg width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
                                    <line
                                        x1="42"
                                        y1="10"
                                        x2="42"
                                        y2="22"
                                        stroke="#475569"
                                        strokeWidth="3"
                                        strokeLinecap="round"
                                    />
                                    <circle cx="42" cy="9" r="3.5" fill="#18181B" />
                                    <rect
                                        x="20"
                                        y="22"
                                        width="44"
                                        height="38"
                                        rx="10"
                                        fill="#ffffff"
                                        stroke="#475569"
                                        strokeWidth="3"
                                    />
                                    <circle cx="33" cy="39" r="4" fill="#475569" />
                                    <circle cx="51" cy="39" r="4" fill="#475569" />
                                    <path d="M32 50h20" stroke="#475569" strokeWidth="3" strokeLinecap="round" />
                                </svg>
                            </div>
                        )}

                        <h2 className="completion-title">
                            {isVerified ? copy.testComplete : copy.unverified}
                        </h2>

                        <p className="completion-caption">{isVerified ? copy.verified : copy.unverified}</p>

                        <button
                            type="button"
                            onClick={() => void initSession()}
                            className="new-session-button mt-6"
                        >
                            {copy.newSession}
                        </button>
                    </div>
                </div>
            ) : null}
        </div>
    );
}

export default App;