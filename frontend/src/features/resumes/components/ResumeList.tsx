import { Resume } from '../../../types';
import { ResumeCard } from './ResumeCard';

interface ResumeListProps {
  resumes: Resume[];
  onActivate: (resumeId: string) => void;
  onDownload: (resume: Resume) => void;
  onDelete: (resumeId: string) => void;
  onAnalyze: (resumeId: string) => void;
  isActivating: boolean;
  isDeleting: boolean;
}

export function ResumeList({
  resumes,
  onActivate,
  onDownload,
  onDelete,
  onAnalyze,
  isActivating,
  isDeleting,
}: ResumeListProps) {
  if (resumes.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">
          No resumes uploaded yet. Upload your first resume above to get started.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {resumes.map((resume) => (
        <ResumeCard
          key={resume.id}
          resume={resume}
          onActivate={() => onActivate(resume.id)}
          onDownload={() => onDownload(resume)}
          onDelete={() => onDelete(resume.id)}
          onAnalyze={() => onAnalyze(resume.id)}
          isActivating={isActivating}
          isDeleting={isDeleting}
        />
      ))}
    </div>
  );
}
