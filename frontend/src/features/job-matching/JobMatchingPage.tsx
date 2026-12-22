import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { resumeService } from '../../services/resume';
import { jobMatchService } from '../../services/jobMatch';
import { JobMatchForm } from './components/JobMatchForm';
import { JobMatchResults } from './components/JobMatchResults';

export function JobMatchingPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const resumeId = searchParams.get('resumeId');
  const matchId = searchParams.get('matchId');

  const [currentMatchId, setCurrentMatchId] = useState<string | null>(matchId);

  // Fetch resume details
  const { data: resume, isLoading: isLoadingResume } = useQuery({
    queryKey: ['resume', resumeId],
    queryFn: () => resumeService.getResume(resumeId!),
    enabled: !!resumeId,
  });

  // Fetch job match if matchId is provided
  const { data: match, isLoading: isLoadingMatch } = useQuery({
    queryKey: ['jobMatch', currentMatchId],
    queryFn: () => jobMatchService.getJobMatch(currentMatchId!),
    enabled: !!currentMatchId,
  });

  if (!resumeId) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="bg-red-50 border border-red-200 text-red-700 px-6 py-4 rounded-lg">
          <p className="font-medium">No resume selected</p>
          <p className="text-sm mt-1">
            Please select a resume from the{' '}
            <button
              onClick={() => navigate('/resumes')}
              className="underline hover:text-red-800"
            >
              Resumes page
            </button>
            .
          </p>
        </div>
      </div>
    );
  }

  if (isLoadingResume) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
          <p className="mt-2 text-gray-600">Loading resume...</p>
        </div>
      </div>
    );
  }

  if (!resume) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="bg-red-50 border border-red-200 text-red-700 px-6 py-4 rounded-lg">
          <p className="font-medium">Resume not found</p>
        </div>
      </div>
    );
  }

  // Show results if we have a match
  if (currentMatchId) {
    if (isLoadingMatch) {
      return (
        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            <p className="mt-2 text-gray-600">Loading match results...</p>
          </div>
        </div>
      );
    }

    if (match) {
      return (
        <div className="max-w-7xl mx-auto px-4 py-8">
          <JobMatchResults
            match={match}
            onClose={() => {
              setCurrentMatchId(null);
              navigate(`/job-matching?resumeId=${resumeId}`);
            }}
          />
        </div>
      );
    }
  }

  // Show form by default
  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <div className="mb-6">
        <button
          onClick={() => navigate('/resumes')}
          className="text-indigo-600 hover:text-indigo-800 flex items-center gap-2"
        >
          <svg
            className="h-5 w-5"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M15 19l-7-7 7-7"
            />
          </svg>
          Back to Resumes
        </button>
      </div>

      <div className="mb-6 bg-indigo-50 border border-indigo-200 rounded-lg p-4">
        <div className="flex items-center gap-3">
          <svg
            className="h-6 w-6 text-indigo-600"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <div>
            <p className="font-medium text-indigo-900">{resume.original_filename}</p>
            <p className="text-sm text-indigo-700">
              Uploaded {new Date(resume.created_at).toLocaleDateString()}
            </p>
          </div>
        </div>
      </div>

      <JobMatchForm
        resumeId={resumeId}
        onSuccess={(matchId) => {
          setCurrentMatchId(matchId);
          navigate(`/job-matching?resumeId=${resumeId}&matchId=${matchId}`);
        }}
        onCancel={() => navigate('/resumes')}
      />
    </div>
  );
}
