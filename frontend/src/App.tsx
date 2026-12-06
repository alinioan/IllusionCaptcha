import React, {useCallback, useEffect, useMemo, useRef, useState} from 'react';
import {ChallengeWorkspace} from './components/challenge/ChallengeWorkspace';
import {PresentationDeck} from './components/presentation/PresentationDeck';
import {ChallengeDefinition, ChallengeResponsePayload} from './types/challenge.types';
import {
    mapBackendChallengeToDefinition,
    SessionResponse,
    startNewSession,
    submitSessionAnswer,
} from './services/captchaApi';
import verifiedImg from './images/human.png';
import unverifiedImg from './images/robot.png';
import {getCopy, Language} from './i18n';

type AppView = 'landing' | 'presentation' | 'test';
type TestMode = 'human' | 'ai';

const SESSION_TOTAL_TESTS = 5;
const SESSION_MIN_PASSES = 4;

const STAR_COLORS = ['#8351d8', '#ed65b9', '#69a5dc', '#f0b94c', '#9ec8ba'];

/**
 * Configurează aici răspunsurile predefinite ale AI-ului pentru fiecare întrebare.
 * Poți potrivi după `challenge.id`, `challenge.category` sau `challenge.inputType`.
 */
function getPredefinedAiAnswer(challenge: ChallengeDefinition): any {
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
        const firstOption = challenge.options?.[0] ?? '';
        const defaultSlider = challenge.sliderConfig?.defaultValue ?? 0;
        return {option: firstOption, slider: defaultSlider};
    }

    if (Array.isArray(challenge.options) && challenge.options.length > 0) {
        return challenge.options[0];
    }

    return null;
}

function Starfield({celebration = false}: { celebration?: boolean }) {
    const stars = useMemo(() => Array.from({length: celebration ? 54 : 32}, (_, index) => ({
        id: index,
        x: (index * 37 + 11) % 97,
        y: (index * 61 + 7) % 94,
        size: 10 + (index * 7) % (celebration ? 22 : 13),
        delay: -((index * 0.41) % 7),
        duration: 5 + (index % 6),
        color: STAR_COLORS[index % STAR_COLORS.length],
        glyph: index % 3 === 0 ? '✦' : '✧',
    })), [celebration]);

    return (
        <div className={`starfield ${celebration ? 'celebration-stars' : ''}`} aria-hidden="true">
            {stars.map((star) => (
                <span key={star.id} style={{
                    left: `${star.x}%`, top: `${star.y}%`, fontSize: star.size,
                    color: star.color, animationDelay: `${star.delay}s`,
                    animationDuration: `${star.duration}s`,
                    '--star-drift-x': `${(star.id % 2 ? 1 : -1) * (12 + star.id % 24)}px`,
                    '--star-drift-y': `${-10 - star.id % 28}px`,
                } as React.CSSProperties}>{star.glyph}</span>
            ))}
        </div>
    );
}

function ThinkingOverlay({language}: { language: Language }) {
    return (
        <div className="thinking-overlay" role="status" aria-live="polite">
            <div className="thinking-card">
                <div className="brain-sketch" aria-hidden="true">
                    <svg viewBox="0 0 96 76">
                        <path
                            d="M47 64c-8 7-22 2-22-9-11-2-14-17-4-23-4-12 11-21 20-13 6-10 23-5 22 7 12-1 18 13 10 21 7 9 0 21-10 21-3 10-17 13-25 5-6 7-17 6-21 0Z"/>
                        <path
                            d="M48 20v43M34 28c10 2 12 8 14 15M62 31c-8 2-12 7-14 14M33 51c6-5 10-5 15-3M64 51c-7-5-11-4-16 0"/>
                        {[['30', '25'], ['64', '30'], ['31', '53'], ['62', '52'], ['48', '43']].map(([cx, cy], i) =>
                            <circle key={i} cx={cx} cy={cy} r="3"/>)}
                    </svg>
                </div>
                <div>
                    <strong>The Brain is Thinking…</strong>
                    <span>{language === 'ro' ? 'procesăm percepția vizuală' : 'processing visual perception'}</span>
                </div>
            </div>
        </div>
    );
}

export function App() {
    const [view, setView] = useState<AppView>('landing');
    const [presentationSlide, setPresentationSlide] = useState(0);
    const [testMode, setTestMode] = useState<TestMode>('human');
    const [aiPhase, setAiPhase] = useState<'idle' | 'scanning' | 'selected'>('idle');
    const [aiChosenPreview, setAiChosenPreview] = useState<string>('');

    const [language, setLanguage] = useState<Language>(() => {
        const saved = window.localStorage.getItem('illusion-captcha-language');
        return saved === 'en' ? 'en' : 'ro';
    });
    const languageRef = useRef(language);
    const [session, setSession] = useState<SessionResponse | null>(null);
    const [isStartingSession, setIsStartingSession] = useState(false);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [apiError, setApiError] = useState<string | null>(null);
    const [imgError, setImgError] = useState(false);

    const [pressedNewSession, setPressedNewSession] = useState(false);
    const copy = getCopy(language);

    useEffect(() => {
        languageRef.current = language;
        window.localStorage.setItem('illusion-captcha-language', language);
        document.documentElement.lang = language;
        document.title = language === 'ro'
            ? 'Illusion CAPTCHA — Laborator de percepție'
            : 'Illusion CAPTCHA — Perception Laboratory';
    }, [language]);

    const initSession = useCallback(async () => {
        setIsStartingSession(true);
        setApiError(null);
        setImgError(false);
        setAiPhase('idle');
        setAiChosenPreview('');
        setPressedNewSession(true);
        window.setTimeout(() => setPressedNewSession(false), 180);

        try {
            const started = await startNewSession({
                totalTests: SESSION_TOTAL_TESTS,
                minPassesRequired: SESSION_MIN_PASSES,
                language: languageRef.current,
            });
            setSession(started);
        } catch (err) {
            setApiError(
                err instanceof Error
                    ? err.message
                    : languageRef.current === 'ro'
                        ? 'Nu s-a putut inițializa sesiunea.'
                        : 'Could not initialize the session.'
            );
        } finally {
            setIsStartingSession(false);
        }
    }, []);

    const startTestWithMode = useCallback((mode: TestMode) => {
        setTestMode(mode);
        setView('test');
        void initSession();
    }, [initSession]);

    const currentChallenge: ChallengeDefinition | null = useMemo(() => {
        if (!session?.challenge || session.status !== 'in_progress') {
            return null;
        }
        return mapBackendChallengeToDefinition(session.challenge, {
            current: session.current_test,
            total: session.total_tests,
        }, language);
    }, [language, session]);

    const handleSubmission = useCallback(async (payload: ChallengeResponsePayload) => {
        if (!session?.session_id || isSubmitting) return;

        setIsSubmitting(true);
        setApiError(null);

        try {
            const [updatedSession] = await Promise.all([
                submitSessionAnswer(session.session_id, payload, language),
                new Promise((resolve) => window.setTimeout(resolve, 950)),
            ]);
            setSession(updatedSession);
        } catch (err) {
            setApiError(
                err instanceof Error
                    ? err.message
                    : language === 'ro'
                        ? 'Eroare la trimiterea răspunsului.'
                        : 'Could not submit the response.'
            );
        } finally {
            setIsSubmitting(false);
        }
    }, [isSubmitting, language, session?.session_id]);

    // Animația și selecția răspunsului predefinit pentru modul AI
    useEffect(() => {
        if (view !== 'test' || testMode !== 'ai' || !currentChallenge || isSubmitting) {
            setAiPhase('idle');
            return;
        }

        const aiAnswer = getPredefinedAiAnswer(currentChallenge);
        const formattedPreview =
            typeof aiAnswer === 'object' && aiAnswer !== null
                ? JSON.stringify(aiAnswer)
                : String(aiAnswer ?? '');

        setAiPhase('scanning');
        setAiChosenPreview(formattedPreview);

        const selectTimer = window.setTimeout(() => {
            setAiPhase('selected');
            const inputEl = document.querySelector('.answer-ui input, .answer-ui select, .answer-ui textarea') as HTMLElement | null;
            if (inputEl && typeof aiAnswer === 'string') {
                const labels = Array.from(document.querySelectorAll('.answer-ui label'));
                const matchingLabel = labels.find((lbl) => lbl.textContent?.trim() === aiAnswer.trim());
                const radioInput = matchingLabel?.querySelector('input[type="radio"], input[type="checkbox"]') as HTMLInputElement | null;
                if (radioInput && !radioInput.checked) {
                    radioInput.click();
                }
            }
        }, 1200);

        const submitTimer = window.setTimeout(() => {
            void handleSubmission({
                challengeId: currentChallenge.id,
                category: currentChallenge.category,
                answer: aiAnswer,
                telemetry: {source: 'ai-predefined-demo'} as any,
            });
        }, 4300);

        return () => {
            window.clearTimeout(selectTimer);
            window.clearTimeout(submitTimer);
        };
    }, [currentChallenge, handleSubmission, isSubmitting, testMode, view]);

    const isVerified = session?.status === 'VERIFIED_HUMAN';
    const progressCurrent = session
        ? session.status === 'in_progress'
            ? session.current_test
            : session.total_tests
        : 0;
    const progressTotal = session?.total_tests ?? SESSION_TOTAL_TESTS;
    const headerCategoryLabel = view === 'landing'
        ? 'start'
        : view === 'presentation'
            ? (language === 'ro' ? 'prezentare' : 'presentation')
            : currentChallenge
                ? currentChallenge.category
                : session?.status === 'VERIFIED_HUMAN'
                    ? copy.verified
                    : session?.status === 'VERIFICATION_FAILED'
                        ? copy.unverified
                        : copy.session;

    const hideLogo = view === 'presentation';
    const hideLanguageSwitch =
        view === 'presentation' && (presentationSlide === 0 || presentationSlide === 1);

    const finalImageUrl = isVerified ? verifiedImg : unverifiedImg;

    return (
        <div className="app-shell">
            <Starfield/>
            <div className="app-header">
                {!hideLogo && (
                    <header className="brand-lockup">
                        <h1>Illusion CAPTCHA</h1>
                        <span className="brand-sparkle" aria-hidden="true">✦</span>
                        <p className="hand-note">{language === 'ro' ? 'test de percepție umană' : 'human perception test'}</p>
                    </header>
                )}

                <div className={`header-actions ${hideLogo ? 'ml-auto' : ''}`}>
                    <div className="flex flex-wrap items-center gap-3">
                        {!hideLanguageSwitch && (
                            <div className="language-switch"
                                 aria-label={language === 'ro' ? 'Selectează limba' : 'Select language'}>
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
                                <div className="progress-pill"
                                     aria-label={`${copy.progress}: ${progressCurrent} / ${progressTotal}`}>
                                    <span>{progressCurrent} / {progressTotal}</span>
                                </div>
                                <div className="session-pill">
                                    <span>{copy.session}: </span><strong>{headerCategoryLabel}</strong>
                                </div>
                                {testMode === 'ai' && (
                                    <div className="session-pill animate-pulse">
                                        <span>AI: </span>
                                        <strong>
                                            {aiPhase === 'scanning'
                                                ? 'analizează iluzia…'
                                                : aiPhase === 'selected'
                                                    ? `alege: ${aiChosenPreview}`
                                                    : 'activ'}
                                        </strong>
                                    </div>
                                )}
                                <button
                                    type="button"
                                    onClick={() => void initSession()}
                                    disabled={isStartingSession || isSubmitting}
                                    className={`new-session-button ${
                                        pressedNewSession ? 'scale-95' : ''
                                    }`}
                                >
                                    {isStartingSession ? copy.loading : copy.newSession}
                                </button>
                            </>
                        )}
                    </div>
                </div>
            </div>

            {apiError && view === 'test' && (
                <div
                    className="mx-auto mb-6 max-w-[1280px] border border-[#B85A50] bg-[#FCFBF9] p-4 text-sm text-[#7A2E28]">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="font-bold">{copy.backendError}: {apiError}</span>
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
                <div
                    className="mx-auto flex min-h-[calc(100vh-140px)] max-w-[920px] flex-1 flex-col items-center justify-center px-4 text-center">
                    <h2 className="question-title text-4xl sm:text-5xl">
                        {language === 'ro' ? 'Alege cum vrei să continui' : 'Choose how to continue'}
                    </h2>

                    <div className="mt-10 flex flex-wrap items-center justify-center gap-5">
                        <button
                            type="button"
                            onClick={() => {
                                setPresentationSlide(0);
                                setView('presentation');
                            }}
                            className="new-session-button px-7 py-4 text-base sm:text-lg"
                        >
                            mergi la prezentare
                        </button>
                        <button
                            type="button"
                            onClick={() => startTestWithMode('human')}
                            className="new-session-button px-7 py-4 text-base sm:text-lg"
                        >
                            mergi la test
                        </button>
                    </div>
                </div>
            ) : view === 'presentation' ? (
                <PresentationDeck
                    language={language}
                    onSlideChange={setPresentationSlide}
                    onStartHumanTest={() => startTestWithMode('human')}
                    onStartAiDemo={() => startTestWithMode('ai')}
                    onBackToStart={() => setView('landing')}
                />
            ) : isStartingSession && !session ? (
                <div
                    className="mx-auto max-w-[1280px] border border-[#E0DDD5] bg-[#FCFBF9] p-10 text-center text-sm text-[#64615B]">
                    {copy.initializing}
                </div>
            ) : currentChallenge && session?.status === 'in_progress' ? (
                <div className={testMode === 'ai' ? 'relative' : ''}>
                    {testMode === 'ai' && (
                        <div className="mx-auto mb-4 flex max-w-[1440px] items-center justify-between px-2">
                            <span className="hand-note">
                                {aiPhase === 'scanning'
                                    ? '✦ AI scanează stimulul vizual...'
                                    : aiPhase === 'selected'
                                        ? `✦ AI a selectat răspunsul predefinit: ${aiChosenPreview}`
                                        : '✦ Mod demonstrație AI'}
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
                </div>
            ) : session ? (
                <div className="completion-wrap">
                    <Starfield celebration/>
                    <div className="completion-card">
                        {finalImageUrl && !imgError ? (
                            <img
                                src={finalImageUrl}
                                alt={isVerified ? copy.verified : copy.unverified}
                                onError={() => setImgError(true)}
                                className="h-32 w-32 object-contain"
                            />
                        ) : isVerified ? (
                            <div
                                className="flex h-32 w-32 items-center justify-center border border-[#D7D3CA] bg-[#F5F3EE]">
                                <svg width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
                                    <circle cx="42" cy="27" r="14" fill="#18181B" fillOpacity="0.08" stroke="#18181B"
                                            strokeWidth="3"/>
                                    <path d="M18 68c0-13.255 10.745-24 24-24s24 10.745 24 24" stroke="#18181B"
                                          strokeWidth="3" strokeLinecap="round"/>
                                    <circle cx="62" cy="60" r="13" fill="#18181B"/>
                                    <path d="M56.5 60.5l3.5 3.5 7-7" stroke="#ffffff" strokeWidth="3"
                                          strokeLinecap="round" strokeLinejoin="round"/>
                                </svg>
                            </div>
                        ) : (
                            <div
                                className="flex h-32 w-32 items-center justify-center border border-[#D7D3CA] bg-[#F5F3EE]">
                                <svg width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
                                    <line x1="42" y1="10" x2="42" y2="22" stroke="#475569" strokeWidth="3"
                                          strokeLinecap="round"/>
                                    <circle cx="42" cy="9" r="3.5" fill="#18181B"/>
                                    <rect x="20" y="22" width="44" height="38" rx="10" fill="#ffffff" stroke="#475569"
                                          strokeWidth="3"/>
                                    <circle cx="33" cy="39" r="4" fill="#475569"/>
                                    <circle cx="51" cy="39" r="4" fill="#475569"/>
                                    <path d="M32 50h20" stroke="#475569" strokeWidth="3" strokeLinecap="round"/>
                                </svg>
                            </div>
                        )}

                        <h2 className="completion-title">
                            {isVerified ? (language === 'ro' ? 'Test finalizat!' : 'Test complete!') : copy.unverified}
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

            {isSubmitting && <ThinkingOverlay language={language}/>}
        </div>
    );
}

export default App;