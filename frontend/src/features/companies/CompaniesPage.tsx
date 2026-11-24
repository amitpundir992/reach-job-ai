import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { 
  companyService, 
  type CompanyDetail,
  type CompanyCreateRequest,
} from '../../services/company';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';

export function CompaniesPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [countryFilter, setCountryFilter] = useState('');
  const [activeFilter, setActiveFilter] = useState<boolean | undefined>(undefined);
  const [selectedCompany, setSelectedCompany] = useState<CompanyDetail | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  
  // Fetch companies
  const { data: companiesData, isLoading, error } = useQuery({
    queryKey: ['companies', page, pageSize, search, countryFilter, activeFilter],
    queryFn: () => companyService.listCompanies(page, pageSize, search, countryFilter, activeFilter),
  });

  // Delete company mutation
  const deleteMutation = useMutation({
    mutationFn: (companyId: string) => companyService.deleteCompany(companyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['companies'] });
      setSelectedCompany(null);
    },
  });

  const handleViewCompany = async (companyId: string) => {
    try {
      const details = await companyService.getCompany(companyId);
      setSelectedCompany(details);
    } catch (err) {
      console.error('Failed to load company details:', err);
    }
  };

  const handleDeleteCompany = (companyId: string) => {
    if (confirm('Are you sure you want to delete this company?')) {
      deleteMutation.mutate(companyId);
    }
  };

  const getActiveStatusColor = (isActive: boolean) => {
    return isActive 
      ? 'bg-green-100 text-green-800' 
      : 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Companies</h1>
          <p className="text-gray-600 mt-2">
            Manage discovered companies and add custom entries
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            onClick={() => navigate('/discovery')}
            variant="outline"
          >
            🔍 Discover Companies
          </Button>
          <Button onClick={() => setShowCreateModal(true)}>
            + Add Company
          </Button>
        </div>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Search
            </label>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Company name..."
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Country
            </label>
            <input
              type="text"
              value={countryFilter}
              onChange={(e) => setCountryFilter(e.target.value)}
              placeholder="All countries"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Status
            </label>
            <select
              value={activeFilter === undefined ? 'all' : activeFilter ? 'active' : 'inactive'}
              onChange={(e) => {
                const val = e.target.value;
                setActiveFilter(val === 'all' ? undefined : val === 'active');
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
          </div>
          <div className="flex items-end">
            <Button
              onClick={() => {
                setSearch('');
                setCountryFilter('');
                setActiveFilter(undefined);
              }}
              variant="outline"
              className="w-full"
            >
              Clear Filters
            </Button>
          </div>
        </div>
      </Card>

      {/* Companies List */}
      <Card className="p-6">
        {isLoading ? (
          <div className="text-center py-12">
            <div className="text-gray-600">Loading companies...</div>
          </div>
        ) : error ? (
          <div className="text-center py-12">
            <div className="text-red-600">Failed to load companies. Please try again.</div>
          </div>
        ) : !companiesData?.items || companiesData.items.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-gray-600 mb-4">No companies found</div>
            <Button onClick={() => navigate('/discovery')}>
              Start Your First Discovery
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Table Header */}
            <div className="grid grid-cols-12 gap-4 pb-2 border-b border-gray-200 font-medium text-sm text-gray-700">
              <div className="col-span-3">Company</div>
              <div className="col-span-2">Industry</div>
              <div className="col-span-2">Location</div>
              <div className="col-span-2">Size</div>
              <div className="col-span-1">Status</div>
              <div className="col-span-2">Actions</div>
            </div>

            {/* Table Rows */}
            {companiesData.items.map((company) => (
              <div
                key={company.id}
                className="grid grid-cols-12 gap-4 py-3 border-b border-gray-100 hover:bg-gray-50 items-center"
              >
                <div className="col-span-3">
                  <div className="font-medium text-gray-900">{company.name}</div>
                  {company.website && (
                    <a
                      href={company.website}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-blue-600 hover:underline"
                    >
                      {company.website}
                    </a>
                  )}
                </div>
                <div className="col-span-2 text-sm text-gray-600">
                  {company.industry || '-'}
                </div>
                <div className="col-span-2 text-sm text-gray-600">
                  {company.headquarters || company.country || '-'}
                </div>
                <div className="col-span-2 text-sm text-gray-600">
                  {company.company_size || '-'}
                </div>
                <div className="col-span-1">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getActiveStatusColor(company.is_active)}`}>
                    {company.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <div className="col-span-2 flex gap-2">
                  <button
                    onClick={() => handleViewCompany(company.id)}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    View
                  </button>
                  <button
                    onClick={() => handleDeleteCompany(company.id)}
                    className="text-sm text-red-600 hover:text-red-800"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Pagination */}
        {companiesData && companiesData.total > 0 && (
          <div className="mt-6 flex justify-between items-center">
            <div className="text-sm text-gray-600">
              Showing {(page - 1) * pageSize + 1} to{' '}
              {Math.min(page * pageSize, companiesData.total)} of {companiesData.total} companies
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
                Page {page} of {companiesData.total_pages}
              </div>
              <Button
                onClick={() => setPage(p => Math.min(companiesData.total_pages, p + 1))}
                disabled={page === companiesData.total_pages}
                variant="outline"
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Company Detail Modal */}
      {selectedCompany && (
        <CompanyDetailModal
          company={selectedCompany}
          onClose={() => setSelectedCompany(null)}
        />
      )}

      {/* Create Company Modal */}
      {showCreateModal && (
        <CreateCompanyModal
          onClose={() => setShowCreateModal(false)}
          onSuccess={() => {
            setShowCreateModal(false);
            queryClient.invalidateQueries({ queryKey: ['companies'] });
          }}
        />
      )}
    </div>
  );
}

// Company Detail Modal Component
function CompanyDetailModal({ 
  company, 
  onClose 
}: { 
  company: CompanyDetail; 
  onClose: () => void;
}) {
  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-3xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6 space-y-6">
          {/* Header */}
          <div className="flex justify-between items-start">
            <div>
              <h2 className="text-2xl font-bold text-gray-900">{company.name}</h2>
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
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600"
            >
              ✕
            </button>
          </div>

          {/* Company Information */}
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
            <div>
              <label className="block text-sm font-medium text-gray-700">Description</label>
              <p className="mt-1 text-gray-900">{company.description}</p>
            </div>
          )}

          {company.careers_url && (
            <div>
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
            <div>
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

          {/* Discovery Sources */}
          {company.sources && company.sources.length > 0 && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Discovery Sources</label>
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
                      Discovered: {new Date(source.discovered_at).toLocaleDateString()}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Footer */}
          <div className="flex justify-end gap-2 pt-4 border-t">
            <Button onClick={onClose} variant="outline">
              Close
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

// Create Company Modal Component
function CreateCompanyModal({ 
  onClose, 
  onSuccess 
}: { 
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [formData, setFormData] = useState<CompanyCreateRequest>({
    name: '',
    website: '',
    description: '',
    industry: '',
    company_size: '',
    headquarters: '',
    country: '',
    careers_url: '',
  });

  const createMutation = useMutation({
    mutationFn: (data: CompanyCreateRequest) => companyService.createCompany(data),
    onSuccess: () => {
      onSuccess();
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate(formData);
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-2xl font-bold text-gray-900">Add Company</h2>
            <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
              ✕
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Company Name *
              </label>
              <input
                type="text"
                required
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Website
              </label>
              <input
                type="url"
                value={formData.website}
                onChange={(e) => setFormData({ ...formData, website: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Description
              </label>
              <textarea
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                rows={3}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Industry
                </label>
                <input
                  type="text"
                  value={formData.industry}
                  onChange={(e) => setFormData({ ...formData, industry: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Company Size
                </label>
                <input
                  type="text"
                  value={formData.company_size}
                  onChange={(e) => setFormData({ ...formData, company_size: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Headquarters
                </label>
                <input
                  type="text"
                  value={formData.headquarters}
                  onChange={(e) => setFormData({ ...formData, headquarters: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Country
                </label>
                <input
                  type="text"
                  value={formData.country}
                  onChange={(e) => setFormData({ ...formData, country: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Careers URL
              </label>
              <input
                type="url"
                value={formData.careers_url}
                onChange={(e) => setFormData({ ...formData, careers_url: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            {createMutation.isError && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
                Failed to create company. Please try again.
              </div>
            )}

            <div className="flex justify-end gap-2 pt-4 border-t">
              <Button onClick={onClose} variant="outline" type="button">
                Cancel
              </Button>
              <Button type="submit" disabled={createMutation.isPending}>
                {createMutation.isPending ? 'Creating...' : 'Create Company'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
