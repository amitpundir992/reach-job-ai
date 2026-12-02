import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { emailService } from '../../services/email';
import { EmailAddress } from '../../types';

interface EmailListProps {
  companyId?: string;
  contactId?: string;
}

export function EmailList({ companyId, contactId }: EmailListProps) {
  const [page, setPage] = useState(1);
  const [verificationFilter, setVerificationFilter] = useState<string>('');
  const [typeFilter, setTypeFilter] = useState<string>('');
  const queryClient = useQueryClient();

  const { data, isLoading, error } = useQuery({
    queryKey: ['emails', page, companyId, contactId, verificationFilter, typeFilter],
    queryFn: () =>
      emailService.listEmails({
        page,
        page_size: 20,
        company_id: companyId,
        contact_id: contactId,
        verification_status: verificationFilter || undefined,
        email_type: typeFilter || undefined,
      }),
  });

  const deleteMutation = useMutation({
    mutationFn: emailService.deleteEmail,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['emails'] });
    },
  });

  const verifyMutation = useMutation({
    mutationFn: emailService.verifyEmail,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['emails'] });
    },
  });

  if (isLoading) {
    return (
      <div className="flex justify-center items-center p-8">
        <div className="text-gray-500">Loading emails...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">Failed to load emails</p>
      </div>
    );
  }

  const emails = data?.emails || [];
  const total = data?.total || 0;
  const totalPages = Math.ceil(total / 20);

  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Verification Status
          </label>
          <select
            value={verificationFilter}
            onChange={(e) => setVerificationFilter(e.target.value)}
            className="border border-gray-300 rounded-md px-3 py-2 text-sm"
          >
            <option value="">All</option>
            <option value="publicly_published">Publicly Published</option>
            <option value="domain_valid">Domain Valid</option>
            <option value="syntax_valid">Syntax Valid</option>
            <option value="discovered">Discovered</option>
            <option value="unverified">Unverified</option>
            <option value="invalid">Invalid</option>
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Email Type
          </label>
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="border border-gray-300 rounded-md px-3 py-2 text-sm"
          >
            <option value="">All</option>
            <option value="business">Business</option>
            <option value="generic_business">Generic Business</option>
            <option value="personal">Personal</option>
            <option value="unknown">Unknown</option>
          </select>
        </div>
      </div>

      {/* Email List */}
      {emails.length === 0 ? (
        <div className="text-center py-12 bg-gray-50 rounded-lg">
          <p className="text-gray-500">No emails found</p>
        </div>
      ) : (
        <div className="space-y-3">
          {emails.map((email: EmailAddress) => (
            <div
              key={email.id}
              className="border border-gray-200 rounded-lg p-4 hover:bg-gray-50"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-sm font-medium text-gray-900">
                      {email.email}
                    </span>
                    {email.is_primary && (
                      <span className="px-2 py-0.5 text-xs font-medium bg-blue-100 text-blue-800 rounded">
                        Primary
                      </span>
                    )}
                    <span
                      className={`px-2 py-0.5 text-xs font-medium rounded ${
                        email.verification_status === 'publicly_published'
                          ? 'bg-green-100 text-green-800'
                          : email.verification_status === 'domain_valid'
                          ? 'bg-blue-100 text-blue-800'
                          : email.verification_status === 'invalid'
                          ? 'bg-red-100 text-red-800'
                          : 'bg-gray-100 text-gray-800'
                      }`}
                    >
                      {email.verification_status.replace('_', ' ')}
                    </span>
                    <span className="px-2 py-0.5 text-xs font-medium bg-purple-100 text-purple-800 rounded">
                      {email.email_type.replace('_', ' ')}
                    </span>
                  </div>
                  <div className="mt-2 flex items-center gap-4 text-xs text-gray-600">
                    <span>Confidence: {(email.confidence_score * 100).toFixed(0)}%</span>
                    <span>{email.sources.length} source(s)</span>
                  </div>
                  {email.sources.length > 0 && (
                    <div className="mt-3 pl-4 border-l-2 border-gray-200">
                      <div className="text-xs text-gray-500">
                        <span className="font-medium">Source: </span>
                        <a
                          href={email.sources[0].source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-blue-600 hover:underline"
                        >
                          {email.sources[0].source_title || email.sources[0].source_url}
                        </a>
                      </div>
                      {email.sources[0].evidence_text && (
                        <div className="mt-1 text-xs text-gray-500 italic">
                          "{email.sources[0].evidence_text.substring(0, 150)}..."
                        </div>
                      )}
                    </div>
                  )}
                </div>
                <div className="flex gap-2 ml-4">
                  <button
                    onClick={() => verifyMutation.mutate(email.id)}
                    disabled={verifyMutation.isPending}
                    className="px-3 py-1.5 text-xs font-medium text-blue-700 bg-blue-50 hover:bg-blue-100 rounded disabled:opacity-50"
                  >
                    {verifyMutation.isPending ? 'Verifying...' : 'Re-verify'}
                  </button>
                  <button
                    onClick={() => {
                      if (confirm('Delete this email address?')) {
                        deleteMutation.mutate(email.id);
                      }
                    }}
                    disabled={deleteMutation.isPending}
                    className="px-3 py-1.5 text-xs font-medium text-red-700 bg-red-50 hover:bg-red-100 rounded disabled:opacity-50"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between pt-4">
          <div className="text-sm text-gray-600">
            Showing {emails.length} of {total} emails
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setPage(page - 1)}
              disabled={page === 1}
              className="px-3 py-1.5 text-sm font-medium border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Previous
            </button>
            <span className="px-3 py-1.5 text-sm text-gray-600">
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => setPage(page + 1)}
              disabled={page >= totalPages}
              className="px-3 py-1.5 text-sm font-medium border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
