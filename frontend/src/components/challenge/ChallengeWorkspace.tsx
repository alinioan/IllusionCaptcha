import React, { useEffect, useState } from 'react';
import { ChallengeDefinition, ChallengeResponsePayload } from '../../types/challenge.types';
import { InputRenderer } from '../inputs/InputRenderer';
import { StimulusRenderer } from '../media/StimulusRenderer';
import { ProtectedMedia } from '../common/ProtectedMedia';
import { useTelemetry } from '../../hooks/useTelemetry';
import { getChallengeName, getCopy, Language } from '../../i18n';

interface ChallengeWorkspaceProps {
    challenge: ChallengeDefinition;
    protocolNumber: number;
    language: Language;
    onSubmit: (payload: ChallengeResponsePayload) => void;
    isSubmitting?: boolean;
    aiPreviewAnswer?: any;
}

function resolveOptionValue(challenge: ChallengeDefinition, raw: any): string {
    if (!raw || typeof raw !== 'string') return '';
    const trimmed = raw.trim().toLowerCase();
    const opts = challenge.options ?? [];

    const exact = opts.find(
        (o) => o.value.toLowerCase() === trimmed || o.label.toLowerCase() === trimmed
    );
    if (exact) return exact.value;

    const endsWithToken = opts.find((o) => {
        const labelTokens = o.label.trim().toLowerCase().split(/\s+/);
        const valTokens = o.value.trim().toLowerCase().split(/[_\s-]+/);
        return (
            labelTokens[labelTokens.length - 1] === trimmed ||
            valTokens[valTokens.length - 1] === trimmed ||
            o.label.toLowerCase().includes(trimmed)
        );
    });
    if (endsWithToken) return endsWithToken.value;

    return raw;
}

function normalizeAiAnswerForWorkspace(challenge: ChallengeDefinition, rawAnswer: any): any {
    if (rawAnswer === undefined || rawAnswer === null) return undefined;

    if (challenge.inputType === 'multi_select_image_grid') {
        const items = Array.isArray(rawAnswer)
            ? rawAnswer
            : Array.isArray(rawAnswer?.panels)
                ? rawAnswer.panels
                : Array.isArray(rawAnswer?.selected_panels)
                    ? rawAnswer.selected_panels
                    : [rawAnswer];

        const panels = items
            .map((item: any) => resolveOptionValue(challenge, String(item)))
            .filter(Boolean);

        return { panels, none: panels.length === 0 };
    }

    if (challenge.inputType === 'multi_select') {
        const items = Array.isArray(rawAnswer)
            ? rawAnswer
            : Array.isArray(rawAnswer?.selections)
                ? rawAnswer.selections
                : [rawAnswer];

        const selections = items
            .map((item: any) => resolveOptionValue(challenge, String(item)))
            .filter(Boolean);

        return { selections, none: selections.length === 0 };
    }

    if (challenge.inputType === 'radio_plus_slider') {
        const optVal =
            typeof rawAnswer === 'object' && rawAnswer !== null
                ? resolveOptionValue(challenge, rawAnswer.option)
                : resolveOptionValue(challenge, String(rawAnswer));

        const sliderVal =
            typeof rawAnswer === 'object' && rawAnswer !== null && typeof rawAnswer.slider === 'number'
                ? rawAnswer.slider
                : (challenge.sliderConfig?.defaultValue ?? 0);

        return { option: optVal, slider: sliderVal };
    }

    if (challenge.inputType === 'comparative_slider') {
        if (typeof rawAnswer === 'number' && !Number.isNaN(rawAnswer)) {
            return rawAnswer;
        }
        const parsed = Number(rawAnswer);
        if (!Number.isNaN(parsed) && String(rawAnswer).trim() !== '') {
            return parsed;
        }
        if (typeof rawAnswer === 'string') {
            if (/right|dreapta/i.test(rawAnswer)) {
                return challenge.sliderConfig?.max ?? 5;
            }
            if (/left|stânga|stanga/i.test(rawAnswer)) {
                return challenge.sliderConfig?.min ?? -5;
            }
        }
        return challenge.sliderConfig?.defaultValue ?? 0;
    }

    if (typeof rawAnswer === 'string') {
        return resolveOptionValue(challenge, rawAnswer);
    }

    if (typeof rawAnswer === 'object' && typeof rawAnswer.option === 'string') {
        return resolveOptionValue(challenge, rawAnswer.option);
    }

    return rawAnswer;
}

export const ChallengeWorkspace: React.FC<ChallengeWorkspaceProps> = ({
                                                                          challenge,
                                                                          protocolNumber,
                                                                          language,
                                                                          onSubmit,
                                                                          isSubmitting = false,
                                                                          aiPreviewAnswer,
                                                                      }) => {
    const [answer, setAnswer] = useState<any>(null);
    const { resetTimer, getTelemetry } = useTelemetry();
    const copy = getCopy(language);

    useEffect(() => {
        if (challenge.inputType === 'comparative_slider') {
            setAnswer(challenge.sliderConfig?.defaultValue ?? 0);
        } else if (challenge.inputType === 'radio_plus_slider') {
            setAnswer({ option: '', slider: challenge.sliderConfig?.defaultValue ?? 0 });
        } else {
            setAnswer(null);
        }
    }, [challenge.id, challenge.inputType, challenge.sliderConfig?.defaultValue]);

    useEffect(() => {
        if (aiPreviewAnswer !== undefined && aiPreviewAnswer !== null) {
            setAnswer(normalizeAiAnswerForWorkspace(challenge, aiPreviewAnswer));
        }
    }, [aiPreviewAnswer, challenge]);

    const handleFormSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        const telemetry = getTelemetry();

        onSubmit({
            challengeId: challenge.id,
            category: challenge.category,
            answer,
            telemetry,
        });
    };

    return (
        <div className="challenge-stage mx-auto w-full max-w-[76rem]">
            <form onSubmit={handleFormSubmit}>
                <div className="workspace-grid">
                    <section
                        className={`question-card handmade-card ${
                            challenge.inputType === 'radio_plus_slider' ? 'is-dense' : ''
                        }`}
                    >
                        <div>
                            <div className="question-kicker">
                                <span className="hand-note">
                                    #{String(protocolNumber).padStart(2, '0')}
                                </span>
                            </div>

                            <h2 className="question-title">{challenge.prompt}</h2>

                            <div className="answer-ui mt-6">
                                <InputRenderer
                                    challenge={challenge}
                                    language={language}
                                    value={answer}
                                    onChange={setAnswer}
                                />
                            </div>
                        </div>

                        <div className="mt-7 space-y-3">
                            <button
                                type="submit"
                                disabled={isSubmitting}
                                className="submit-button"
                            >
                                {copy.submit} <span aria-hidden="true">→</span>
                            </button>
                        </div>
                    </section>

                    <section className="visual-card">
                        <div className="visual-card-heading">
                            <span className="hand-note sparkle-decor">
                                {getChallengeName(challenge.category, language)}
                            </span>
                        </div>

                        <div
                            className={`stimulus-shell ${
                                challenge.inputType === 'multi_select_image_grid' ? 'is-panel-grid' : ''
                            }`}
                        >
                            <ProtectedMedia>
                                <StimulusRenderer
                                    challenge={challenge}
                                    language={language}
                                    answerValue={answer}
                                    onAnswerChange={setAnswer}
                                    onMediaReady={resetTimer}
                                />
                            </ProtectedMedia>
                        </div>
                    </section>
                </div>
            </form>
        </div>
    );
};