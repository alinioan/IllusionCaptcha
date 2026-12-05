import { ChallengeResponsePayload } from '../types/challenge.types';
import { AgentVerdict } from '../components/common/AgentBadge';

export interface VerdictDecision {
    verdict: AgentVerdict;
    confidence: number; // 0..100
    aiScore: number;
    humanScore: number;
    reasons: string[];
}

export interface ClassificationContext {
    payload: ChallengeResponsePayload;
    evaluation?: {
        passed?: boolean;
        score?: number;
        reason?: string;
    };
    recentAnswers?: Array<{
        challengeId: string;
        category: string;
        answer: any;
        responseTimeMs?: number;
    }>;
}

function getAnswerSignature(answer: any): string {
    if (answer === null || answer === undefined) return 'empty';
    if (typeof answer === 'object') return JSON.stringify(answer);
    return String(answer);
}

export function classifyAgentVerdict({
                                         payload,
                                         evaluation,
                                         recentAnswers = [],
                                     }: ClassificationContext): VerdictDecision {
    let aiScore = 0;
    let humanScore = 0;
    const reasons: string[] = [];

    const { category, answer, telemetry } = payload;
    const rt = telemetry?.response_time_ms ?? null;

    // 1. Evaluarea răspunsului (acuratețe / plauzibilitate)
    if (typeof evaluation?.score === 'number') {
        if (evaluation.score >= 0.7 || evaluation.passed) {
            humanScore += 30;
            reasons.push('Răspuns coerent cu percepția așteptată');
        } else if (evaluation.score <= 0.2) {
            aiScore += 20;
            reasons.push('Potrivire scăzută cu răspunsul așteptat');
        }
    } else if (evaluation?.passed === true) {
        humanScore += 25;
    }

    // 2. Consistența internă a răspunsului pe categorii
    if (
        (category === 'Blackhole' || category === 'CafeWall' || category === 'Grids2') &&
        answer &&
        typeof answer === 'object'
    ) {
        const { option, slider } = answer;
        if (option === 'completely_still' && typeof slider === 'number' && Math.abs(slider) >= 7) {
            aiScore += 25;
            reasons.push('Contradicție între opțiunea „nemișcat” și amplitudinea mare a sliderului');
        } else if (option && typeof slider === 'number' && slider !== 0) {
            humanScore += 15;
            reasons.push('Ajustare gradată pe slider asociată alegerii');
        }
    }

    if (category === 'DynamicShape') {
        if (answer === 'no_clear_shape') {
            humanScore += 15;
            reasons.push('Alegere prudentă („nu disting o formă clară”) în zgomot');
        } else if (typeof answer === 'string' && answer.length > 0) {
            humanScore += 15;
        }
    }

    // 3. Tipar repetitiv în istoricul recent (anti-bot)
    const currentSig = getAnswerSignature(answer);
    const sameAsPreviousCount = recentAnswers
        .slice(0, 3)
        .filter((item) => getAnswerSignature(item.answer) === currentSig).length;

    if (sameAsPreviousCount >= 2 && currentSig !== 'empty') {
        aiScore += 30;
        reasons.push('Același răspuns repetat consecutiv pe stimuli diferiți');
    } else if (recentAnswers.length >= 2) {
        humanScore += 10;
    }

    // 4. Telemetria ca factor secundar (nu decisiv singur)
    if (typeof rt === 'number' && rt > 0) {
        if (rt < 350 || telemetry?.flag === 'suspiciously_fast') {
            aiScore += 20;
            reasons.push(`Timp de reacție foarte scurt (${rt} ms)`);
        } else if (rt >= 1200 && rt <= 45000) {
            humanScore += 20;
            reasons.push(`Timp de observare natural (${rt} ms)`);
        } else if (rt > 60000 || telemetry?.flag === 'abnormally_long') {
            aiScore += 10;
            reasons.push(`Durată neobișnuit de lungă (${rt} ms)`);
        }
    }

    // Fallback echilibrat dacă nu s-au acumulat semnale clare
    if (aiScore === 0 && humanScore === 0) {
        humanScore = 20;
        reasons.push('Semnale neutre, încadrare implicită umană');
    }

    const verdict: AgentVerdict = aiScore > humanScore ? 'ai' : 'human';
    const total = Math.max(1, aiScore + humanScore);
    const winningScore = verdict === 'ai' ? aiScore : humanScore;
    const confidence = Math.min(99, Math.max(51, Math.round((winningScore / total) * 100)));

    return {
        verdict,
        confidence,
        aiScore,
        humanScore,
        reasons,
    };
}