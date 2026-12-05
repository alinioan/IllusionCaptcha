import React, { useState, useEffect } from 'react';
import { ChallengeDefinition, ChallengeResponsePayload } from '../../types/challenge.types';
import { InputRenderer } from '../inputs/InputRenderer';
import { StimulusRenderer } from '../media/StimulusRenderer';
import { ProtectedMedia } from '../common/ProtectedMedia';
import { useTelemetry } from '../../hooks/useTelemetry';

interface ChallengeWorkspaceProps {
    challenge: ChallengeDefinition;
    onSubmit: (payload: ChallengeResponsePayload) => void;
    onOpenAccessibilityFallback: () => void;
}

export const ChallengeWorkspace: React.FC<ChallengeWorkspaceProps> = ({
                                                                          challenge,
                                                                          onSubmit,
                                                                          onOpenAccessibilityFallback,
                                                                      }) => {
    const [answer, setAnswer] = useState<any>(null);
    const { resetTimer, getTelemetry } = useTelemetry();

    // Resetăm răspunsul la schimbarea sarcinii (păstrăm null la swatch_selector până la selecția pe wheel)
    useEffect(() => {
        if (challenge.inputType === 'comparative_slider') {
            setAnswer(challenge.sliderConfig?.defaultValue ?? 0);
        } else if (challenge.inputType === 'radio_plus_slider') {
            setAnswer({ option: '', slider: challenge.sliderConfig?.defaultValue ?? 0 });
        } else {
            setAnswer(null);
        }
    }, [challenge]);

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
        <div className="mx-auto max-w-6xl">
            <form onSubmit={handleFormSubmit}>
                <div className="grid grid-cols-1 items-center gap-6 lg:grid-cols-12">
                    {/* COLOANA STÂNGĂ: Caseta albă cu întrebarea, variantele și butonul */}
                    <div className="flex h-full flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-6 shadow-[0_8px_30px_-12px_rgba(15,23,42,0.08)] sm:p-7 lg:col-span-5">
                        <div>
                            <h2 className="text-[17px] font-semibold leading-snug text-slate-900">
                                {challenge.prompt}
                            </h2>

                            <div className="mt-5">
                                <InputRenderer
                                    challenge={challenge}
                                    value={answer}
                                    onChange={setAnswer}
                                />
                            </div>
                        </div>

                        <div className="mt-6 space-y-2.5 border-t border-slate-100 pt-4">
                            <button
                                type="submit"
                                className="w-full rounded-xl bg-indigo-600 px-5 py-3 text-sm font-bold text-white shadow-[0_3px_10px_-3px_rgba(79,70,229,0.4)] transition-colors hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 active:bg-indigo-800"
                            >
                                Trimite răspunsul
                            </button>
                        </div>
                    </div>

                    {/* COLOANA DREAPTĂ: Complet transparentă, pe fundalul paginii */}
                    <div className="flex flex-col items-center justify-center bg-transparent p-2 sm:p-4 lg:col-span-7">
                        <div className="rounded-2xl p-3.5">
                            <ProtectedMedia maxWidth={420} maxHeight={420}>
                                <StimulusRenderer
                                    challenge={challenge}
                                    answerValue={answer}
                                    onAnswerChange={setAnswer}
                                    onMediaReady={resetTimer}
                                />
                            </ProtectedMedia>
                        </div>
                    </div>
                </div>
            </form>
        </div>
    );
};