import { getCopy, Language } from '../../i18n';

interface HomeLogoProps {
    language: Language;
    onClick: () => void;
}

export function HomeLogo({ language, onClick }: HomeLogoProps) {
    return (
        <h1>
            <button type="button" className="brand-home" onClick={onClick} aria-label={getCopy(language).homeLogoLabel}>
                Illusion CAPTCHA
                <span className="brand-sparkle" aria-hidden="true">✦</span>
            </button>
        </h1>
    );
}
