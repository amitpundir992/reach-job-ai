import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { contactService } from '../../services/contact';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';

export function ContactsPage() {
  const navigate = useNavigate();
  
  const [page, setPage] = useState(1);
  const [pageSize] = useState(50);
  const [search, setSearch] = useState('');
  const [titleFilter, setTitleFilter] = useState('');
  const [verificationFilter, setVerificationFilter] = useState('');
  const [minRelevance, setMinRelevance] = useState<number | undefined>(undefined);
  const [companyFilter, setCompanyFilter] = useState('');

  // Fetch contacts
  const { data: contactsData, isLoading, error } = useQuery({
    queryKey: ['contacts', page, pageSize, search, titleFilter, verificationFilter, minRelevance, companyFilter],
    queryFn: () => contactService.listContacts({
      page,
      page_size: pageSize,
      search,
      title: titleFilter || undefined,
      verification_status: verificationFilter || undefined,
      min_relevance: minRelevance,
      company_id: companyFilter || undefined,
    }),
  });

  // Fetch research runs for stats
  const { data: researchRunsData } = useQuery({
    queryKey: ['research-runs'],
    queryFn: () => contactService.listResearchRuns({ page: 1, page_size: 100 }),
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

  // Calculate stats
  const totalContacts = contactsData?.total || 0;
  const officialCount = contactsData?.contacts.filter(c => c.verification_status === 'official').length || 0;
  const credibleCount = contactsData?.contacts.filter(c => c.verification_status === 'credible').length || 0;
  const unverifiedCount = contactsData?.contacts.filter(c => c.verification_status === 'unverified').length || 0;
  const totalRuns = researchRunsData?.total || 0;

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Contact Intelligence</h1>
          <p className="text-gray-600 mt-2">
            Discover and manage decision-makers at target companies
          </p>
        </div>
        <Button onClick={() => navigate('/companies')}>
          🏢 View Companies
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        <Card className="p-4">
          <div className="text-sm text-gray-600">Total Contacts</div>
          <div className="text-2xl font-bold text-gray-900 mt-1">{totalContacts}</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-gray-600">Official Verified</div>
          <div className="text-2xl font-bold text-green-600 mt-1">{officialCount}</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-gray-600">Credible Source</div>
          <div className="text-2xl font-bold text-blue-600 mt-1">{credibleCount}</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-gray-600">Unverified</div>
          <div className="text-2xl font-bold text-gray-600 mt-1">{unverifiedCount}</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-gray-600">Research Runs</div>
          <div className="text-2xl font-bold text-purple-600 mt-1">{totalRuns}</div>
        </Card>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Search
            </label>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Name or title..."
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Job Title
            </label>
            <input
              type="text"
              value={titleFilter}
              onChange={(e) => setTitleFilter(e.target.value)}
              placeholder="e.g. CEO, CTO..."
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Verification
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
                setSearch('');
                setTitleFilter('');
                setVerificationFilter('');
                setMinRelevance(undefined);
                setCompanyFilter('');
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
        {isLoading ? (
          <div className="text-center py-12">
            <div className="text-gray-600">Loading contacts...</div>
          </div>
        ) : error ? (
          <div className="text-center py-12">
            <div className="text-red-600">Failed to load contacts. Please try again.</div>
          </div>
        ) : !contactsData?.contacts || contactsData.contacts.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-gray-600 mb-4">No contacts discovered yet</div>
            <p className="text-sm text-gray-500 mb-4">
              Start by researching contacts at your target companies
            </p>
            <Button onClick={() => navigate('/companies')}>
              View Companies
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Table Header */}
            <div className="grid grid-cols-12 gap-4 pb-2 border-b border-gray-200 font-medium text-sm text-gray-700">
              <div className="col-span-3">Contact</div>
              <div className="col-span-2">Title</div>
              <div className="col-span-2">Location</div>
              <div className="col-span-2">Relevance</div>
              <div className="col-span-2">Verification</div>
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
                  <div className="text-xs text-gray-500">{companyContact.contact.sources.length} source(s)</div>
                </div>
                <div className="col-span-2 text-sm text-gray-600">
                  {companyContact.relationship_title || companyContact.contact.current_title || '-'}
                </div>
                <div className="col-span-2 text-sm text-gray-600">
                  {companyContact.contact.location || '-'}
                </div>
                <div className="col-span-2">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getRelevanceBadgeColor(companyContact.relevance_score)}`}>
                    {(companyContact.relevance_score * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="col-span-2">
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
              Showing {(page - 1) * pageSize + 1} to{' '}
              {Math.min(page * pageSize, contactsData.total)} of {contactsData.total} contacts
            </div>
            <div className="flex gap-2">
              <Button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                variant="outline"
              >
                Previous
              </Button>
              <div className="flex items-center px-4">
                Page {page} of {Math.ceil(contactsData.total / pageSize)}
              </div>
              <Button
                onClick={() => setPage(p => p + 1)}
                disabled={page * pageSize >= contactsData.total}
                variant="outline"
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
