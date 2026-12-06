import React, { useState, useEffect } from 'react';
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
}

export const ChallengeWorkspace: React.FC<ChallengeWorkspaceProps> = ({
                                                                          challenge,
                                                                          protocolNumber,
                                                                          language,
                                                                          onSubmit,
                                                                          isSubmitting = false,
                                                                      }) => {
    const [answer, setAnswer] = useState<any>(null);
    const { resetTimer, getTelemetry } = useTelemetry();
    const copy = getCopy(language);

    // Resetăm răspunsul la schimbarea sarcinii (păstrăm null la swatch_selector până la selecția pe wheel)
    useEffect(() => {
        if (challenge.inputType === 'comparative_slider') {
            setAnswer(challenge.sliderConfig?.defaultValue ?? 0);
        } else if (challenge.inputType === 'radio_plus_slider') {
            setAnswer({ option: '', slider: challenge.sliderConfig?.defaultValue ?? 0 });
        } else {
            setAnswer(null);
        }
    }, [challenge.id, challenge.inputType]);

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
                    <section className={`question-card handmade-card ${challenge.inputType === 'radio_plus_slider' ? 'is-dense' : ''}`}>
                        <div>
                            <div className="question-kicker">
                                <span className="hand-note">#{String(protocolNumber).padStart(2, '0')}</span>
                            </div>

                            <h2 className="question-title">
                                {challenge.prompt}
                            </h2>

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
                            <span className="hand-note sparkle-decor">{getChallengeName(challenge.category, language)}</span>
                        </div>

                        <div className={`stimulus-shell ${challenge.inputType === 'multi_select_image_grid' ? 'is-panel-grid' : ''}`}>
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
