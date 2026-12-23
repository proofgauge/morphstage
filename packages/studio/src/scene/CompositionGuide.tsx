export type GuideId = 'none' | 'thirds' | 'golden' | 'fibonacci' | 'triangle' | 'diagonal';

export function CompositionGuide({ guide, visible }: { guide: GuideId; visible: boolean }) {
  if (!visible || guide === 'none') return null;
  return (
    <svg className="composition-guide" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      {guide === 'thirds' ? (
        <>
          <line x1="33.33" y1="0" x2="33.33" y2="100" />
          <line x1="66.67" y1="0" x2="66.67" y2="100" />
          <line x1="0" y1="33.33" x2="100" y2="33.33" />
          <line x1="0" y1="66.67" x2="100" y2="66.67" />
        </>
      ) : null}
      {guide === 'golden' ? (
        <>
          <line x1="38.2" y1="0" x2="38.2" y2="100" />
          <line x1="61.8" y1="0" x2="61.8" y2="100" />
          <line x1="0" y1="38.2" x2="100" y2="38.2" />
          <line x1="0" y1="61.8" x2="100" y2="61.8" />
        </>
      ) : null}
      {guide === 'fibonacci' ? (
        <path d="M100 100 A100 100 0 0 1 0 0 A61.8 61.8 0 0 1 61.8 61.8 A38.2 38.2 0 0 1 23.6 23.6 A23.6 23.6 0 0 1 47.2 47.2" />
      ) : null}
      {guide === 'triangle' ? <polygon points="50,12 14,88 86,88" /> : null}
      {guide === 'diagonal' ? (
        <>
          <line x1="0" y1="100" x2="100" y2="0" />
          <line x1="0" y1="62" x2="62" y2="0" />
        </>
      ) : null}
    </svg>
  );
}
