import type { FileType } from '../api/types';

const SUPPORTED: FileType[] = ['pdf', 'docx', 'doc', 'txt', 'md'];

/** Returns the supported FileType for a file name, or null if unsupported. */
export function fileTypeFromName(name: string): FileType | null {
  const ext = name.split('.').pop()?.toLowerCase();
  return SUPPORTED.find((t) => t === ext) ?? null;
}

/** Reads a file and returns its content as a raw base64 string (no data-URL prefix). */
export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result ?? '');
      resolve(result.slice(result.indexOf(',') + 1));
    };
    reader.onerror = () => reject(reader.error ?? new Error('Failed to read file'));
    reader.readAsDataURL(file);
  });
}
