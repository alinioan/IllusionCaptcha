import React from 'react';

interface ProtectedMediaProps {
    children: React.ReactNode;
}

export const ProtectedMedia: React.FC<ProtectedMediaProps> = ({ children }) => {
    return (
        <div
            onContextMenu={(e) => e.preventDefault()}
            onDragStart={(e) => e.preventDefault()}
            className="protected-media select-none"
        >
            {children}
        </div>
    );
};
