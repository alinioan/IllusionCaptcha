import React from 'react';

export type AgentVerdict = 'human' | 'ai';

interface AgentBadgeProps {
    kind: AgentVerdict;
    label?: string;
}

export const AgentBadge: React.FC<AgentBadgeProps> = ({ kind, label }) => {
    if (kind === 'human') {
        return (
            <span className="tabular-nums-ui inline-flex items-center gap-1.5 rounded-xl border border-indigo-200/90 bg-indigo-50/90 px-2.5 py-1 text-xs font-bold text-indigo-800">
        {/* Ilustrație vectorială 2D: Human */}
                <svg
                    aria-hidden="true"
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    className="shrink-0 text-indigo-600"
                >
          <circle cx="12" cy="7.5" r="4" stroke="currentColor" strokeWidth="2" />
          <path
              d="M4.5 19.5C4.5 16.1863 7.85786 13.5 12 13.5C16.1421 13.5 19.5 16.1863 19.5 19.5"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
          />
          <circle cx="18.5" cy="6.5" r="2" fill="#0891b2" />
        </svg>
        <span>{label ?? 'Human'}</span>
      </span>
        );
    }

    return (
        <span className="tabular-nums-ui inline-flex items-center gap-1.5 rounded-xl border border-cyan-200/90 bg-cyan-50/90 px-2.5 py-1 text-xs font-bold text-cyan-900">
      {/* Ilustrație vectorială 2D: AI / Cip */}
            <svg
                aria-hidden="true"
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                className="shrink-0 text-cyan-700"
            >
        <rect
            x="6.5"
            y="6.5"
            width="11"
            height="11"
            rx="2.5"
            stroke="currentColor"
            strokeWidth="2"
        />
        <rect
            x="10"
            y="10"
            width="4"
            height="4"
            rx="1"
            fill="#4f46e5"
        />
        <path
            d="M9 3.5V6.5M15 3.5V6.5M9 17.5V20.5M15 17.5V20.5M3.5 9H6.5M3.5 15H6.5M17.5 9H20.5M17.5 15H20.5"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
        />
      </svg>
      <span>{label ?? 'AI'}</span>
    </span>
    );
};