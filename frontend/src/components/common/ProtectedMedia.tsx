import React from 'react';

interface ProtectedMediaProps {
    maxWidth?: number;
    maxHeight?: number;
    children: React.ReactNode;
}

export const ProtectedMedia: React.FC<ProtectedMediaProps> = ({
                                                                  maxWidth = 420,
                                                                  maxHeight = 420,
                                                                  children,
                                                              }) => {
    return (
        <div
            onContextMenu={(e) => e.preventDefault()}
            onDragStart={(e) => e.preventDefault()}
            style={{
                maxWidth: `${maxWidth}px`,
                maxHeight: `${maxHeight}px`,
            }}
            className="relative inline-flex max-w-full shrink-0 items-center justify-center overflow-hidden select-none rounded-xl border border-slate-200 bg-slate-900 shadow-inner"
        >
            {children}
        </div>
    );
};