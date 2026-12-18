interface ExportButtonProps {
  content: string;
  title: string;
  className?: string;
}

function toFileName(title: string): string {
  const slug = title
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  return `${slug || 'output'}.md`;
}

export function ExportButton({ content, title, className = '' }: ExportButtonProps) {
  const handleExport = () => {
    const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = toFileName(title);
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <button
      className={`btn btn-secondary btn-sm ${className}`}
      onClick={handleExport}
      style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}
      title="Download as markdown"
    >
      ⬇️ Export
    </button>
  );
}
