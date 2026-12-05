import { useRef, useCallback } from 'react';

export function useTelemetry() {
    const startTimeRef = useRef<number>(performance.now());

    const resetTimer = useCallback(() => {
        startTimeRef.current = performance.now();
    }, []);

    const getTelemetry = useCallback(() => {
        const elapsed = Math.round(performance.now() - startTimeRef.current);
        let flag: 'normal' | 'suspiciously_fast' | 'abnormally_long' = 'normal';

        if (elapsed < 800) {
            flag = 'suspiciously_fast';
        } else if (elapsed > 45000) {
            flag = 'abnormally_long';
        }

        return {
            response_time_ms: elapsed,
            flag,
        };
    }, []);

    return { resetTimer, getTelemetry };
}