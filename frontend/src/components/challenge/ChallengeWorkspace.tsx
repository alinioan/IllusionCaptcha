import React, { useState, useEffect } from 'react';
import { ChallengeDefinition, ChallengeResponsePayload } from '../../types/challenge.types';
import { InputRenderer } from '../inputs/InputRenderer';
import { StimulusRenderer } from '../media/StimulusRenderer';
import { ProtectedMedia } from '../common/ProtectedMedia';
import { useTelemetry } from '../../hooks/useTelemetry';
import { getCopy, Language } from '../../i18n';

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
        <div className="challenge-stage mx-auto max-w-[1440px]">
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
                            <span className="hand-note sparkle-decor">{challenge.category}</span>
                        </div>

                        <div className={`stimulus-shell ${challenge.inputType === 'multi_select_image_grid' ? 'is-panel-grid' : ''}`}>
                            <ProtectedMedia maxWidth={540} maxHeight={540}>
                                <StimulusRenderer
                                    challenge={challenge}
                                    language={language}
                                    answerValue={answer}
                                    onAnswerChange={setAnswer}
                                    onMediaReady={resetTimer}
                                />
                            </ProtectedMedia>

                            {(challenge.category === 'CCOB' || challenge.category === 'Whiteill') && (
                                <div className="font-data mt-4 flex w-full max-w-[540px] items-center justify-between text-[11px] uppercase tracking-[0.14em] text-[#55524D]">
                                    <span className="border-l-2 border-[#18181B] pl-2">
                                        {challenge.category === 'Whiteill' ? copy.barA : copy.left}
                                    </span>
                                    <span className="border-r-2 border-[#18181B] pr-2">
                                        {challenge.category === 'Whiteill' ? copy.barB : copy.right}
                                    </span>
                                </div>
                            )}
                        </div>
                    </section>
                </div>
            </form>
        </div>
    );
};
