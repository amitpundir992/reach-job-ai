import { useCallback, useState } from 'react';
import { Upload, Loader2, FileText } from 'lucide-react';
import { Button } from '../../../components/ui/Button';

interface ResumeUploadAreaProps {
  onUpload: (file: File) => void;
  isUploading: boolean;
}

const ACCEPTED_FILE_TYPES = ['.pdf', '.docx', '.txt'];
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

export function ResumeUploadArea({ onUpload, isUploading }: ResumeUploadAreaProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  const validateFile = (file: File): string | null => {
    // Check file extension
    const fileName = file.name.toLowerCase();
    const hasValidExtension = ACCEPTED_FILE_TYPES.some((ext) =>
      fileName.endsWith(ext)
    );

    if (!hasValidExtension) {
      return `Invalid file type. Please upload ${ACCEPTED_FILE_TYPES.join(', ')} files only.`;
    }

    // Check file size
    if (file.size > MAX_FILE_SIZE) {
      return 'File size exceeds 10MB limit.';
    }

    // Check if file is empty
    if (file.size === 0) {
      return 'File is empty.';
    }

    return null;
  };

  const handleFile = useCallback(
    (file: File) => {
      setValidationError(null);

      const error = validateFile(file);
      if (error) {
        setValidationError(error);
        return;
      }

      onUpload(file);
    },
    [onUpload]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);

      const files = Array.from(e.dataTransfer.files);
      if (files.length > 0) {
        handleFile(files[0]);
      }
    },
    [handleFile]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      handleFile(files[0]);
    }
    // Reset input value to allow uploading the same file again
    e.target.value = '';
  };

  return (
    <div className="space-y-4">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        className={`
          relative border-2 border-dashed rounded-lg p-8 text-center transition-colors
          ${
            isDragging
              ? 'border-primary bg-primary/5'
              : 'border-muted-foreground/25 hover:border-primary/50'
          }
          ${isUploading ? 'pointer-events-none opacity-50' : ''}
        `}
      >
        <input
          type="file"
          id="resume-upload"
          className="hidden"
          accept={ACCEPTED_FILE_TYPES.join(',')}
          onChange={handleFileInput}
          disabled={isUploading}
        />

        {isUploading ? (
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="h-12 w-12 animate-spin text-primary" />
            <p className="text-sm font-medium">Uploading and processing...</p>
          </div>
        ) : (
          <>
            <div className="flex flex-col items-center gap-3 mb-4">
              {isDragging ? (
                <Upload className="h-12 w-12 text-primary" />
              ) : (
                <FileText className="h-12 w-12 text-muted-foreground" />
              )}
              <div>
                <p className="text-sm font-medium">
                  {isDragging ? 'Drop your resume here' : 'Drag and drop your resume'}
                </p>
                <p className="text-xs text-muted-foreground mt-1">or</p>
              </div>
            </div>

            <label htmlFor="resume-upload">
              <Button type="button" variant="outline" asChild>
                <span>Choose File</span>
              </Button>
            </label>

            <p className="text-xs text-muted-foreground mt-4">
              PDF, DOCX, or TXT • Max 10MB
            </p>
          </>
        )}
      </div>

      {validationError && (
        <div className="text-sm text-destructive">{validationError}</div>
      )}
    </div>
  );
}
