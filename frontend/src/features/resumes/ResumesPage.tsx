import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { resumeService } from '../../services/resume';
import { Resume } from '../../types';
import { ResumeUploadArea } from './components/ResumeUploadArea';
import { ResumeList } from './components/ResumeList';
import { ResumeAnalysisView } from './components/ResumeAnalysisView';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/Card';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../../components/ui/dialog';
import { Button } from '../../components/ui/Button';
import { Loader2, X } from 'lucide-react';

export function ResumesPage() {
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const queryClient = useQueryClient();

  // Fetch resumes
  const {
    data: resumesData,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['resumes'],
    queryFn: () => resumeService.listResumes(),
  });

  // Upload mutation
  const uploadMutation = useMutation({
    mutationFn: (file: File) => resumeService.uploadResume(file),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
      setUploadError(null);
      
      if (data.parsing_status === 'success') {
        setUploadSuccess('Resume uploaded and parsed successfully!');
      } else if (data.parsing_status === 'failed') {
        setUploadError(`Resume uploaded but parsing failed: ${data.parsing_error || 'Unknown error'}`);
      } else {
        setUploadSuccess('Resume uploaded successfully!');
      }
      
      // Clear success message after 5 seconds
      setTimeout(() => setUploadSuccess(null), 5000);
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to upload resume. Please try again.';
      setUploadError(message);
    },
  });

  // Activate mutation
  const activateMutation = useMutation({
    mutationFn: (resumeId: string) => resumeService.activateResume(resumeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to activate resume.';
      setUploadError(message);
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (resumeId: string) => resumeService.deleteResume(resumeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to delete resume.';
      setUploadError(message);
    },
  });

  // Analysis query (only fetch when a resume is selected)
  const {
    data: analysisData,
    isLoading: isLoadingAnalysis,
    error: analysisQueryError,
  } = useQuery({
    queryKey: ['resume-analysis', selectedResumeId],
    queryFn: () => resumeService.getAnalysis(selectedResumeId!),
    enabled: !!selectedResumeId,
    retry: false,
  });

  // Analyze mutation
  const analyzeMutation = useMutation({
    mutationFn: ({ resumeId, force }: { resumeId: string; force: boolean }) =>
      resumeService.analyzeResume(resumeId, force),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resume-analysis', selectedResumeId] });
      setAnalysisError(null);
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to analyze resume.';
      setAnalysisError(message);
    },
  });

  // Download handler
  const handleDownload = async (resume: Resume) => {
    try {
      const blob = await resumeService.downloadResume(resume.id);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = resume.original_filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Failed to download resume.';
      setUploadError(message);
    }
  };

  const handleUpload = (file: File) => {
    setUploadError(null);
    setUploadSuccess(null);
    uploadMutation.mutate(file);
  };

  const handleActivate = (resumeId: string) => {
    activateMutation.mutate(resumeId);
  };

  const handleDelete = (resumeId: string) => {
    if (window.confirm('Are you sure you want to delete this resume?')) {
      deleteMutation.mutate(resumeId);
    }
  };

  const handleAnalyze = (resumeId: string) => {
    setSelectedResumeId(resumeId);
    setAnalysisError(null);
  };

  const handleCloseAnalysis = () => {
    setSelectedResumeId(null);
    setAnalysisError(null);
  };

  const handleReanalyze = () => {
    if (selectedResumeId) {
      analyzeMutation.mutate({ resumeId: selectedResumeId, force: true });
    }
  };

  const handleStartAnalysis = () => {
    if (selectedResumeId) {
      analyzeMutation.mutate({ resumeId: selectedResumeId, force: false });
    }
  };

  return (
    <div className="container mx-auto py-8 px-4">
      <div className="max-w-6xl mx-auto space-y-6">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Resume Management</h1>
          <p className="text-muted-foreground mt-2">
            Upload and manage your resumes for job applications
          </p>
        </div>

        {/* Error/Success Messages */}
        {uploadError && (
          <Alert variant="destructive">
            <AlertDescription>{uploadError}</AlertDescription>
          </Alert>
        )}

        {uploadSuccess && (
          <Alert>
            <AlertDescription>{uploadSuccess}</AlertDescription>
          </Alert>
        )}

        {/* Upload Area */}
        <Card>
          <CardHeader>
            <CardTitle>Upload Resume</CardTitle>
            <CardDescription>
              Supported formats: PDF, DOCX, TXT • Maximum size: 10MB
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ResumeUploadArea
              onUpload={handleUpload}
              isUploading={uploadMutation.isPending}
            />
          </CardContent>
        </Card>

        {/* Resume List */}
        <Card>
          <CardHeader>
            <CardTitle>Your Resumes</CardTitle>
            <CardDescription>
              {resumesData?.total
                ? `${resumesData.total} resume${resumesData.total !== 1 ? 's' : ''} uploaded`
                : 'No resumes uploaded yet'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
              </div>
            ) : error ? (
              <Alert variant="destructive">
                <AlertDescription>
                  Failed to load resumes. Please try again.
                </AlertDescription>
              </Alert>
            ) : (
              <ResumeList
                resumes={resumesData?.items || []}
                onActivate={handleActivate}
                onDownload={handleDownload}
                onDelete={handleDelete}
                onAnalyze={handleAnalyze}
                isActivating={activateMutation.isPending}
                isDeleting={deleteMutation.isPending}
              />
            )}
          </CardContent>
        </Card>
      </div>

      {/* Analysis Modal */}
      <Dialog open={!!selectedResumeId} onOpenChange={handleCloseAnalysis}>
        <DialogContent className="max-w-5xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <div className="flex items-center justify-between">
              <DialogTitle>Resume Analysis</DialogTitle>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleCloseAnalysis}
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </DialogHeader>

          {isLoadingAnalysis && (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
              <span className="ml-2 text-muted-foreground">Loading analysis...</span>
            </div>
          )}

          {analysisError && !isLoadingAnalysis && (
            <Alert variant="destructive">
              <AlertDescription>{analysisError}</AlertDescription>
            </Alert>
          )}

          {analysisQueryError && !isLoadingAnalysis && (
            <div className="text-center py-12 space-y-4">
              <p className="text-muted-foreground">
                No analysis found for this resume.
              </p>
              <Button onClick={handleStartAnalysis} disabled={analyzeMutation.isPending}>
                {analyzeMutation.isPending ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Analyzing...
                  </>
                ) : (
                  'Start Analysis'
                )}
              </Button>
            </div>
          )}

          {analysisData && selectedResumeId && !isLoadingAnalysis && (
            <div className="space-y-4">
              <ResumeAnalysisView
                analysis={analysisData}
                resumeId={selectedResumeId}
              />
              <div className="flex justify-end pt-4 border-t">
                <Button
                  onClick={handleReanalyze}
                  disabled={analyzeMutation.isPending}
                  variant="outline"
                >
                  {analyzeMutation.isPending ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Reanalyzing...
                    </>
                  ) : (
                    'Reanalyze Resume'
                  )}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
