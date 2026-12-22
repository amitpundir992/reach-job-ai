import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { jobMatchService } from '../../../services/jobMatch';
import { JobMatchRequest } from '../../../types';

interface JobMatchFormProps {
  resumeId: string;
  onSuccess: (matchId: string) => void;
  onCancel: () => void;
}

export function JobMatchForm({ resumeId, onSuccess, onCancel }: JobMatchFormProps) {
  const [formData, setFormData] = useState<JobMatchRequest>({
    job_title: '',
    company_name: '',
    job_description: '',
  });

  const matchMutation = useMutation({
    mutationFn: (data: JobMatchRequest) => jobMatchService.createJobMatch(resumeId, data),
    onSuccess: (match) => {
      onSuccess(match.id);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate
    if (!formData.job_title.trim() || !formData.job_description.trim()) {
      return;
    }

    matchMutation.mutate(formData);
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold text-gray-900 mb-6">Match Job Description</h2>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Job Title */}
        <div>
          <label htmlFor="job_title" className="block text-sm font-medium text-gray-700 mb-2">
            Job Title <span className="text-red-500">*</span>
          </label>
          <input
            type="text"
            id="job_title"
            value={formData.job_title}
            onChange={(e) => setFormData({ ...formData, job_title: e.target.value })}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            placeholder="e.g., Senior Software Engineer"
            required
          />
        </div>

        {/* Company Name */}
        <div>
          <label htmlFor="company_name" className="block text-sm font-medium text-gray-700 mb-2">
            Company Name (Optional)
          </label>
          <input
            type="text"
            id="company_name"
            value={formData.company_name || ''}
            onChange={(e) => setFormData({ ...formData, company_name: e.target.value || null })}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            placeholder="e.g., Acme Corporation"
          />
        </div>

        {/* Job Description */}
        <div>
          <label htmlFor="job_description" className="block text-sm font-medium text-gray-700 mb-2">
            Job Description <span className="text-red-500">*</span>
          </label>
          <textarea
            id="job_description"
            value={formData.job_description}
            onChange={(e) => setFormData({ ...formData, job_description: e.target.value })}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[300px]"
            placeholder="Paste the complete job description here..."
            required
          />
          <p className="mt-2 text-sm text-gray-500">
            Include requirements, responsibilities, qualifications, and any other relevant details.
          </p>
        </div>

        {/* Error Message */}
        {matchMutation.isError && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
            <p className="font-medium">Error creating job match</p>
            <p className="text-sm mt-1">
              {(matchMutation.error as any)?.response?.data?.detail || 
               'An unexpected error occurred. Please try again.'}
            </p>
          </div>
        )}

        {/* Actions */}
        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={matchMutation.isPending}
            className="px-6 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={matchMutation.isPending || !formData.job_title.trim() || !formData.job_description.trim()}
            className="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {matchMutation.isPending && (
              <svg
                className="animate-spin h-5 w-5"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
            )}
            {matchMutation.isPending ? 'Analyzing...' : 'Analyze Match'}
          </button>
        </div>
      </form>
    </div>
  );
}
