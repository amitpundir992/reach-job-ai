import { formatDistanceToNow } from 'date-fns';
import {
  Download,
  Trash2,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Star,
  Brain,
  Target,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Resume } from '../../../types';
import { Button } from '../../../components/ui/Button';
import { Badge } from '../../../components/ui/badge';

interface ResumeCardProps {
  resume: Resume;
  onActivate: () => void;
  onDownload: () => void;
  onDelete: () => void;
  onAnalyze: () => void;
  isActivating: boolean;
  isDeleting: boolean;
}

const fileTypeIcons: Record<string, string> = {
  pdf: '📄',
  docx: '📘',
  txt: '📝',
};

const fileTypeColors: Record<string, string> = {
  pdf: 'text-red-600 dark:text-red-400',
  docx: 'text-blue-600 dark:text-blue-400',
  txt: 'text-gray-600 dark:text-gray-400',
};

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function ResumeCard({
  resume,
  onActivate,
  onDownload,
  onDelete,
  onAnalyze,
  isActivating,
  isDeleting,
}: ResumeCardProps) {
  const navigate = useNavigate();
  const fileIcon = fileTypeIcons[resume.file_type] || '📄';
  const fileColor = fileTypeColors[resume.file_type] || 'text-gray-600';

  const getStatusBadge = () => {
    switch (resume.parsing_status) {
      case 'success':
        return (
          <Badge variant="outline" className="gap-1 text-green-600 border-green-600">
            <CheckCircle2 className="h-3 w-3" />
            Parsed
          </Badge>
        );
      case 'failed':
        return (
          <Badge variant="outline" className="gap-1 text-red-600 border-red-600">
            <AlertCircle className="h-3 w-3" />
            Parse Failed
          </Badge>
        );
      case 'pending':
        return (
          <Badge variant="outline" className="gap-1">
            <Loader2 className="h-3 w-3 animate-spin" />
            Processing
          </Badge>
        );
      default:
        return null;
    }
  };

  const handleMatchJob = () => {
    navigate(`/job-matching?resumeId=${resume.id}`);
  };

  return (
    <div
      className={`
        flex items-center gap-4 p-4 rounded-lg border transition-colors
        ${resume.is_active ? 'border-primary bg-primary/5' : 'border-border'}
        hover:border-primary/50
      `}
    >
      {/* File Icon */}
      <div className={`text-3xl ${fileColor}`}>{fileIcon}</div>

      {/* Resume Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <h3 className="font-medium truncate">{resume.original_filename}</h3>
          {resume.is_active && (
            <Badge variant="default" className="gap-1 shrink-0">
              <Star className="h-3 w-3 fill-current" />
              Active
            </Badge>
          )}
          {getStatusBadge()}
        </div>

        <div className="flex items-center gap-4 text-xs text-muted-foreground">
          <span className="uppercase">{resume.file_type}</span>
          <span>{formatFileSize(resume.file_size)}</span>
          <span>
            Uploaded {formatDistanceToNow(new Date(resume.created_at), { addSuffix: true })}
          </span>
        </div>

        {resume.parsing_status === 'failed' && resume.parsing_error && (
          <p className="text-xs text-red-600 mt-2 line-clamp-2">{resume.parsing_error}</p>
        )}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2 shrink-0">
        {resume.parsing_status === 'success' && (
          <>
            <Button
              variant="outline"
              size="sm"
              onClick={onAnalyze}
              disabled={isDeleting}
            >
              <Brain className="h-4 w-4 mr-1" />
              Analyze
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              onClick={handleMatchJob}
              disabled={isDeleting}
            >
              <Target className="h-4 w-4 mr-1" />
              Match Job
            </Button>
          </>
        )}

        {!resume.is_active && resume.parsing_status === 'success' && (
          <Button
            variant="outline"
            size="sm"
            onClick={onActivate}
            disabled={isActivating || isDeleting}
          >
            {isActivating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                <Star className="h-4 w-4 mr-1" />
                Set Active
              </>
            )}
          </Button>
        )}

        <Button
          variant="ghost"
          size="sm"
          onClick={onDownload}
          disabled={isDeleting}
        >
          <Download className="h-4 w-4" />
        </Button>

        <Button
          variant="ghost"
          size="sm"
          onClick={onDelete}
          disabled={isDeleting}
          className="text-destructive hover:text-destructive"
        >
          {isDeleting ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Trash2 className="h-4 w-4" />
          )}
        </Button>
      </div>
    </div>
  );
}
