import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { resumeService } from '../../services/resume';
import { Resume } from '../../types';
import { ResumeUploadArea } from './components/ResumeUploadArea';
import { ResumeList } from './components/ResumeList';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/Card';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Loader2 } from 'lucide-react';

export function ResumesPage() {
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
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
                isActivating={activateMutation.isPending}
                isDeleting={deleteMutation.isPending}
              />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
