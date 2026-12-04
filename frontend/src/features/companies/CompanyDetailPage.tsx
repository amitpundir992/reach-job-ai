import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useParams, useNavigate } from 'react-router-dom';
import { companyService } from '../../services/company';
import { contactService, type ContactResearchRequest } from '../../services/contact';
import { emailService } from '../../services/email';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { formatDateTime } from '../../lib/utils';
import { EmailList } from '../emails/EmailList';
import { EmailDiscoveryButton } from '../emails/EmailDiscoveryButton';

type TabType = 'overview' | 'contacts' | 'emails' | 'sources';

export function CompanyDetailPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  
  const [activeTab, setActiveTab] = useState<TabType>('overview');
  const [showResearchModal, setShowResearchModal] = useState(false);
  const [contactsPage, setContactsPage] = useState(1);
  const [verificationFilter, setVerificationFilter] = useState('');
  const [minRelevance, setMinRelevance] = useState<number | undefined>(undefined);

  // Fetch company details
  const { data: company, isLoading: companyLoading, error: companyError } = useQuery({
    queryKey: ['company', companyId],
    queryFn: () => companyService.getCompany(companyId!),
    enabled: !!companyId,
  });

  // Fetch company contacts
  const { data: contactsData, isLoading: contactsLoading } = useQuery({
    queryKey: ['company-contacts', companyId, contactsPage, verificationFilter, minRelevance],
    queryFn: () => contactService.listCompanyContacts(companyId!, {
      page: contactsPage,
      page_size: 20,
      verification_status: verificationFilter || undefined,
      min_relevance: minRelevance,
    }),
    enabled: !!companyId && activeTab === 'contacts',
  });

  // Fetch company emails
  const { data: emailsData, isLoading: emailsLoading } = useQuery({
    queryKey: ['company-emails', companyId],
    queryFn: () => emailService.listEmails({ company_id: companyId }),
    enabled: !!companyId && activeTab === 'emails',
  });

  // Research contacts mutation
  const researchMutation = useMutation({
    mutationFn: (request: ContactResearchRequest) => contactService.researchCompanyContacts(companyId!, request),
    onSuccess: () => {
      setShowResearchModal(false);
      queryClient.invalidateQueries({ queryKey: ['company-contacts', companyId] });
      setActiveTab('contacts');
    },
  });

  const handleViewContact = (contactId: string) => {
    navigate(`/contacts/${contactId}`);
  };

  const getVerificationBadgeColor = (status: string) => {
    switch (status) {
      case 'official':
        return 'bg-green-100 text-green-800';
      case 'credible':
        return 'bg-blue-100 text-blue-800';
      case 'unverified':
        return 'bg-gray-100 text-gray-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getRelevanceBadgeColor = (score: number) => {
    if (score >= 0.8) return 'bg-green-100 text-green-800';
    if (score >= 0.5) return 'bg-yellow-100 text-yellow-800';
    return 'bg-gray-100 text-gray-800';
  };

  if (companyLoading) {
    return (
      <div className="p-6">
        <div className="text-center py-12">
          <div className="text-gray-600">Loading company details...</div>
        </div>
      </div>
    );
  }

  if (companyError || !company) {
    return (
      <div className="p-6">
        <div className="text-center py-12">
          <div className="text-red-600 mb-4">Failed to load company details</div>
          <Button onClick={() => navigate('/companies')}>
            Back to Companies
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <Button
            onClick={() => navigate('/companies')}
            variant="ghost"
            className="mb-2"
          >
            ← Back to Companies
          </Button>
          <h1 className="text-3xl font-bold text-gray-900">{company.name}</h1>
          {company.website && (
            <a
              href={company.website}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-600 hover:underline"
            >
              {company.website}
            </a>
          )}
        </div>
        <Button onClick={() => setShowResearchModal(true)}>
          🔍 Research Decision Makers
        </Button>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex space-x-8">
          <button
            onClick={() => setActiveTab('overview')}
            className={`py-4 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'overview'
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Overview
          </button>
          <button
            onClick={() => setActiveTab('contacts')}
            className={`py-4 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'contacts'
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Contacts
            {contactsData && contactsData.total > 0 && (
              <span className="ml-2 px-2 py-0.5 bg-gray-200 text-gray-700 rounded-full text-xs">
                {contactsData.total}
              </span>
            )}
          </button>
          <button
            onClick={() => setActiveTab('emails')}
            className={`py-4 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'emails'
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Email Intelligence
            {emailsData && emailsData.total > 0 && (
              <span className="ml-2 px-2 py-0.5 bg-gray-200 text-gray-700 rounded-full text-xs">
                {emailsData.total}
              </span>
            )}
          </button>
          <button
            onClick={() => setActiveTab('sources')}
            className={`py-4 px-1 border-b-2 font-medium text-sm ${
              activeTab === 'sources'
                ? 'border-blue-500 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            Discovery Sources
          </button>
        </nav>
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <Card className="p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Company Information</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Industry</label>
                <p className="mt-1 text-gray-900">{company.industry || 'Not specified'}</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700">Company Size</label>
                <p className="mt-1 text-gray-900">{company.company_size || 'Not specified'}</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700">Headquarters</label>
                <p className="mt-1 text-gray-900">{company.headquarters || 'Not specified'}</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700">Country</label>
                <p className="mt-1 text-gray-900">{company.country || 'Not specified'}</p>
              </div>
            </div>

            {company.description && (
              <div className="mt-4">
                <label className="block text-sm font-medium text-gray-700">Description</label>
                <p className="mt-1 text-gray-900">{company.description}</p>
              </div>
            )}

            {company.careers_url && (
              <div className="mt-4">
                <label className="block text-sm font-medium text-gray-700">Careers Page</label>
                <a
                  href={company.careers_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-1 text-blue-600 hover:underline inline-block"
                >
                  {company.careers_url}
                </a>
              </div>
            )}

            {company.technologies && Object.keys(company.technologies).length > 0 && (
              <div className="mt-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">Technologies</label>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(company.technologies).map(([key, value]) => (
                    <span key={key} className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm">
                      {key}: {String(value)}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Contacts Tab */}
      {activeTab === 'contacts' && (
        <div className="space-y-6">
          {/* Filters */}
          <Card className="p-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Verification Status
                </label>
                <select
                  value={verificationFilter}
                  onChange={(e) => setVerificationFilter(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">All</option>
                  <option value="official">Official</option>
                  <option value="credible">Credible</option>
                  <option value="unverified">Unverified</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Min Relevance
                </label>
                <select
                  value={minRelevance?.toString() || ''}
                  onChange={(e) => setMinRelevance(e.target.value ? parseFloat(e.target.value) : undefined)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">All</option>
                  <option value="0.8">High (80%+)</option>
                  <option value="0.5">Medium (50%+)</option>
                  <option value="0.3">Low (30%+)</option>
                </select>
              </div>
              <div className="flex items-end">
                <Button
                  onClick={() => {
                    setVerificationFilter('');
                    setMinRelevance(undefined);
                  }}
                  variant="outline"
                  className="w-full"
                >
                  Clear Filters
                </Button>
              </div>
            </div>
          </Card>

          {/* Contacts List */}
          <Card className="p-6">
            {contactsLoading ? (
              <div className="text-center py-12">
                <div className="text-gray-600">Loading contacts...</div>
              </div>
            ) : !contactsData?.contacts || contactsData.contacts.length === 0 ? (
              <div className="text-center py-12">
                <div className="text-gray-600 mb-4">No contacts discovered yet</div>
                <p className="text-sm text-gray-500 mb-4">
                  Start researching decision-makers at this company
                </p>
                <Button onClick={() => setShowResearchModal(true)}>
                  🔍 Research Decision Makers
                </Button>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Table Header */}
                <div className="grid grid-cols-12 gap-4 pb-2 border-b border-gray-200 font-medium text-sm text-gray-700">
                  <div className="col-span-3">Name</div>
                  <div className="col-span-3">Title</div>
                  <div className="col-span-2">Location</div>
                  <div className="col-span-2">Relevance</div>
                  <div className="col-span-1">Status</div>
                  <div className="col-span-1">Actions</div>
                </div>

                {/* Table Rows */}
                {contactsData.contacts.map((companyContact) => (
                  <div
                    key={companyContact.id}
                    className="grid grid-cols-12 gap-4 py-3 border-b border-gray-100 hover:bg-gray-50 items-center"
                  >
                    <div className="col-span-3">
                      <div className="font-medium text-gray-900">{companyContact.contact.full_name}</div>
                      {companyContact.contact.linkedin_url && (
                        <a
                          href={companyContact.contact.linkedin_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs text-blue-600 hover:underline"
                        >
                          LinkedIn
                        </a>
                      )}
                    </div>
                    <div className="col-span-3 text-sm text-gray-600">
                      {companyContact.relationship_title}
                      {companyContact.department && (
                        <div className="text-xs text-gray-500">{companyContact.department}</div>
                      )}
                    </div>
                    <div className="col-span-2 text-sm text-gray-600">
                      {companyContact.contact.location || '-'}
                    </div>
                    <div className="col-span-2">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${getRelevanceBadgeColor(companyContact.relevance_score)}`}>
                        {(companyContact.relevance_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="col-span-1">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${getVerificationBadgeColor(companyContact.verification_status)}`}>
                        {companyContact.verification_status}
                      </span>
                    </div>
                    <div className="col-span-1">
                      <button
                        onClick={() => handleViewContact(companyContact.contact.id)}
                        className="text-sm text-blue-600 hover:text-blue-800"
                      >
                        View
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Pagination */}
            {contactsData && contactsData.total > 0 && (
              <div className="mt-6 flex justify-between items-center">
                <div className="text-sm text-gray-600">
                  Showing {(contactsPage - 1) * 20 + 1} to{' '}
                  {Math.min(contactsPage * 20, contactsData.total)} of {contactsData.total} contacts
                </div>
                <div className="flex gap-2">
                  <Button
                    onClick={() => setContactsPage(p => Math.max(1, p - 1))}
                    disabled={contactsPage === 1}
                    variant="outline"
                  >
                    Previous
                  </Button>
                  <div className="flex items-center px-4">
                    Page {contactsPage} of {Math.ceil(contactsData.total / 20)}
                  </div>
                  <Button
                    onClick={() => setContactsPage(p => p + 1)}
                    disabled={contactsPage * 20 >= contactsData.total}
                    variant="outline"
                  >
                    Next
                  </Button>
                </div>
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Email Intelligence Tab */}
      {activeTab === 'emails' && (
        <div className="space-y-6">
          <Card className="p-6">
            <div className="flex justify-between items-center mb-6">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">Email Intelligence</h2>
                <p className="text-sm text-gray-600 mt-1">
                  Discovered and verified email addresses for {company.name}
                </p>
              </div>
              <EmailDiscoveryButton 
                companyId={companyId!}
              />
            </div>

            {emailsLoading ? (
              <div className="text-center py-12">
                <div className="text-gray-600">Loading emails...</div>
              </div>
            ) : (
              <EmailList 
                companyId={companyId}
              />
            )}
          </Card>
        </div>
      )}

      {/* Sources Tab */}
      {activeTab === 'sources' && (
        <Card className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Discovery Sources</h2>
          {company.sources && company.sources.length > 0 ? (
            <div className="space-y-2">
              {company.sources.map((source) => (
                <div key={source.id} className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="font-medium capitalize">{source.provider}</span>
                      {source.source_url && (
                        <a
                          href={source.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="ml-2 text-sm text-blue-600 hover:underline"
                        >
                          View Source
                        </a>
                      )}
                    </div>
                    {source.confidence_score && (
                      <span className="text-sm text-gray-600">
                        Confidence: {(source.confidence_score * 100).toFixed(0)}%
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    Discovered: {formatDateTime(source.discovered_at)}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-600">
              No discovery sources available
            </div>
          )}
        </Card>
      )}

      {/* Research Modal */}
      {showResearchModal && (
        <ResearchContactsModal
          companyName={company.name}
          onClose={() => setShowResearchModal(false)}
          onSubmit={(request) => researchMutation.mutate(request)}
          isLoading={researchMutation.isPending}
          error={researchMutation.isError}
        />
      )}
    </div>
  );
}

// Research Contacts Modal
function ResearchContactsModal({
  companyName,
  onClose,
  onSubmit,
  isLoading,
  error,
}: {
  companyName: string;
  onClose: () => void;
  onSubmit: (request: ContactResearchRequest) => void;
  isLoading: boolean;
  error: boolean;
}) {
  const [maxContacts, setMaxContacts] = useState(20);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({ max_contacts: maxContacts });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-lg w-full">
        <div className="p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-2xl font-bold text-gray-900">Research Decision Makers</h2>
            <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
              ✕
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <p className="text-gray-600 mb-4">
                Start automated research to discover key decision-makers at <strong>{companyName}</strong>.
              </p>
              <p className="text-sm text-gray-500 mb-4">
                This will search the company website for founders, executives, technical leaders, and hiring managers.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Maximum Contacts to Discover
              </label>
              <input
                type="number"
                min="1"
                max="100"
                value={maxContacts}
                onChange={(e) => setMaxContacts(parseInt(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="text-xs text-gray-500 mt-1">
                Default target positions: CEO, CTO, Founder, VP Engineering, Hiring Manager, etc.
              </p>
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
                Failed to start research. Please try again or check if the company has a valid website.
              </div>
            )}

            <div className="flex justify-end gap-2 pt-4 border-t">
              <Button onClick={onClose} variant="outline" type="button" disabled={isLoading}>
                Cancel
              </Button>
              <Button type="submit" disabled={isLoading}>
                {isLoading ? 'Starting Research...' : 'Start Research'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
