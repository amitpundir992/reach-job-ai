import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { emailService } from '../../services/email';

interface EmailDiscoveryButtonProps {
  companyId?: string;
  contactId?: string;
  variant?: 'primary' | 'secondary';
}

export function EmailDiscoveryButton({
  companyId,
  contactId,
  variant = 'primary',
}: EmailDiscoveryButtonProps) {
  const [showResults, setShowResults] = useState(false);
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: async () => {
      if (companyId) {
        return emailService.discoverCompanyEmails(companyId, { max_emails: 10 });
      } else if (contactId) {
        return emailService.discoverContactEmails(contactId, undefined, { max_emails: 5 });
      }
      throw new Error('Either companyId or contactId is required');
    },
    onSuccess: () => {
      setShowResults(true);
      queryClient.invalidateQueries({ queryKey: ['emails'] });
      setTimeout(() => setShowResults(false), 5000);
    },
  });

  const baseClasses = 'px-4 py-2 rounded-lg font-medium transition-colors';
  const variantClasses =
    variant === 'primary'
      ? 'bg-blue-600 text-white hover:bg-blue-700 disabled:bg-blue-400'
      : 'bg-white border border-gray-300 text-gray-700 hover:bg-gray-50 disabled:bg-gray-100';

  return (
    <div>
      <button
        onClick={() => mutation.mutate()}
        disabled={mutation.isPending}
        className={`${baseClasses} ${variantClasses}`}
      >
        {mutation.isPending
          ? 'Discovering Emails...'
          : companyId
          ? 'Discover Emails'
          : 'Find Email'}
      </button>

      {mutation.isError && (
        <div className="mt-2 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-800">
            Failed to discover emails. Please try again.
          </p>
        </div>
      )}

      {showResults && mutation.data && (
        <div className="mt-2 p-3 bg-green-50 border border-green-200 rounded-lg">
          <p className="text-sm text-green-800">
            ✓ Discovered {mutation.data.emails_discovered} email(s), saved{' '}
            {mutation.data.emails_saved}
          </p>
        </div>
      )}
    </div>
  );
}
