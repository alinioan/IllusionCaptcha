import React, { useCallback, useEffect, useState } from 'react';
import { Language } from '../../i18n';

interface PresentationDeckProps {
    language: Language;
    onSlideChange?: (slideIndex: number) => void;
    onStartHumanTest: () => void;
    onStartAiDemo: () => void;
    onBackToStart: () => void;
}

const TOTAL_SLIDES = 3;

const TEAM_MEMBERS = [
    'Alin-Ioan Alexandru',
    'Maria-Mihaela Alexandru',
    'Marius-Cristian Alexandru',
];

export const PresentationDeck: React.FC<PresentationDeckProps> = ({
                                                                      language,
                                                                      onSlideChange,
                                                                      onStartHumanTest,
                                                                      onStartAiDemo,
                                                                      onBackToStart,
                                                                  }) => {
    const [slideIndex, setSlideIndex] = useState(0);

    const updateSlide = useCallback((nextIndex: number) => {
        const clamped = Math.max(0, Math.min(TOTAL_SLIDES - 1, nextIndex));
        setSlideIndex(clamped);
        onSlideChange?.(clamped);
    }, [onSlideChange]);

    const goNext = useCallback(() => {
        updateSlide(slideIndex + 1);
    }, [slideIndex, updateSlide]);

    const goPrev = useCallback(() => {
        updateSlide(slideIndex - 1);
    }, [slideIndex, updateSlide]);

    useEffect(() => {
        const handleKeyDown = (event: KeyboardEvent) => {
            const target = event.target as HTMLElement | null;
            const isTyping =
                target?.tagName === 'INPUT' ||
                target?.tagName === 'TEXTAREA' ||
                target?.isContentEditable;
            if (isTyping) return;

            if (event.key === 'ArrowRight') {
                event.preventDefault();
                goNext();
            } else if (event.key === 'ArrowLeft') {
                event.preventDefault();
                goPrev();
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [goNext, goPrev]);

    return (
        <div className="mx-auto flex min-h-[calc(100vh-110px)] w-full max-w-[1360px] flex-col justify-between px-6 pb-8 pt-2">
            {/* Slide 0: Logo centrat în mijloc cu subtitlu dedesubt */}
            {slideIndex === 0 && (
                <div className="my-auto flex w-full flex-col items-center justify-center text-center">
                    <div
                        className="flex flex-col items-center justify-center"
                        style={{
                            transform: 'scale(1.65)',
                            transformOrigin: 'center center',
                        }}
                    >
                        <div className="brand-lockup" style={{ margin: 0 }}>
                            <h1 className="font-black tracking-tight">Illusion CAPTCHA</h1>
                            <span className="brand-sparkle" aria-hidden="true">✦</span>
                        </div>
                        <p className="hand-note mt-2 text-center">
                            {language === 'ro' ? 'test de percepție umană' : 'human perception test'}
                        </p>
                    </div>
                </div>
            )}

            {/* Slide 1: Introducere */}
            {slideIndex === 1 && (
                <div className="my-auto flex w-full flex-col items-center justify-center py-4 text-center">
                    <h2 className="question-title text-4xl sm:text-5xl">
                        {language === 'ro' ? 'Introducere în proiect' : 'Project Introduction'}
                    </h2>

                    <div className="mt-8 grid w-full max-w-[980px] grid-cols-1 gap-5 text-left">
                        <div className="session-pill flex flex-col items-start rounded-2xl px-7 py-6">
                            <span className="hand-note text-lg sm:text-xl">
                                {language === 'ro' ? 'context / problemă' : 'context / problem'}
                            </span>
                            <p className="mt-2 text-lg leading-relaxed text-[#18181B] sm:text-xl">
                                {language === 'ro'
                                    ? '[Placeholder text introducere — contextul și problema abordată de aplicație]'
                                    : '[Intro text placeholder — context and problem addressed by the app]'}
                            </p>
                        </div>

                        <div className="session-pill flex flex-col items-start rounded-2xl px-7 py-6">
                            <span className="hand-note text-lg sm:text-xl">
                                {language === 'ro' ? 'idee / iluzii vizuale' : 'idea / visual illusions'}
                            </span>
                            <p className="mt-2 text-lg leading-relaxed text-[#18181B] sm:text-xl">
                                {language === 'ro'
                                    ? '[Placeholder text introducere — cum funcționează iluziile vizuale și percepția umană]'
                                    : '[Intro text placeholder — how visual illusions and human perception work]'}
                            </p>
                        </div>

                        <div className="session-pill flex flex-col items-start rounded-2xl px-7 py-6">
                            <span className="hand-note text-lg sm:text-xl">
                                {language === 'ro' ? 'obiectiv' : 'objective'}
                            </span>
                            <p className="mt-2 text-lg leading-relaxed text-[#18181B] sm:text-xl">
                                {language === 'ro'
                                    ? '[Placeholder text introducere — scopul testului și comparația om vs. AI]'
                                    : '[Intro text placeholder — goal of the test and human vs. AI comparison]'}
                            </p>
                        </div>
                    </div>
                </div>
            )}

            {/* Slide 2: Alegere mod testare */}
            {slideIndex === 2 && (
                <div className="my-auto flex w-full flex-col items-center justify-center py-8 text-center">
                    <h2 className="question-title text-4xl sm:text-5xl">
                        {language === 'ro' ? 'Alege modul de testare' : 'Choose testing mode'}
                    </h2>
                    <p className="mt-4 max-w-[760px] text-lg leading-relaxed text-[#55524D] sm:text-xl">
                        {language === 'ro'
                            ? 'Testează percepția ca om sau urmărește o demonstrație cu răspunsuri predefinite ale AI-ului.'
                            : 'Take the perception test as a human or watch a walkthrough with predefined AI answers.'}
                    </p>

                    <div className="mt-10 flex flex-wrap items-center justify-center gap-5">
                        <button
                            type="button"
                            onClick={onStartHumanTest}
                            className="new-session-button px-7 py-4 text-base sm:text-lg"
                        >
                            da testul ca om
                        </button>
                        <button
                            type="button"
                            onClick={onStartAiDemo}
                            className="new-session-button px-7 py-4 text-base sm:text-lg"
                        >
                            vezi cum da ai ul testul
                        </button>
                    </div>
                </div>
            )}

            {/* Bara de jos: înapoi + membri (pe orizontală, până la 3 cuvinte/persoană) în stânga; echipă + săgeți în dreapta */}
            <div className="mt-12 flex w-full flex-wrap items-center justify-between gap-6">
                <div className="flex flex-wrap items-center gap-6">
                    <button
                        type="button"
                        onClick={onBackToStart}
                        className="new-session-button"
                    >
                        {language === 'ro' ? 'înapoi' : 'back'}
                    </button>

                    {slideIndex === 0 && (
                        <div className="flex flex-wrap items-center gap-x-6 gap-y-1 text-sm text-[#18181B]">
                            {TEAM_MEMBERS.map((member, index) => (
                                <span key={index} className="font-medium">
                                    {member}
                                </span>
                            ))}
                        </div>
                    )}
                </div>

                <div className="flex flex-wrap items-center gap-5">
                    {slideIndex === 0 && (
                        <span className="whitespace-nowrap text-base font-extrabold text-[#18181B]">
                            RulouCuScortisoara
                        </span>
                    )}

                    <div className="flex items-center gap-2">
                        <button
                            type="button"
                            onClick={goPrev}
                            disabled={slideIndex === 0}
                            aria-label={language === 'ro' ? 'Slide anterior' : 'Previous slide'}
                            className="new-session-button disabled:opacity-40"
                        >
                            ←
                        </button>
                        <button
                            type="button"
                            onClick={goNext}
                            disabled={slideIndex === TOTAL_SLIDES - 1}
                            aria-label={language === 'ro' ? 'Slide următor' : 'Next slide'}
                            className="new-session-button disabled:opacity-40"
                        >
                            →
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};