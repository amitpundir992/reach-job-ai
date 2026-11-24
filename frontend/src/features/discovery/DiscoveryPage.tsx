import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { discoveryService, type DiscoverySearchRequest } from '../../services/discovery';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';

const PROVIDERS = [
  { value: 'github', label: 'GitHub', description: 'Organizations and repositories' },
  { value: 'hackernews', label: 'Hacker News', description: 'Show HN and startup posts' },
];

const TECHNOLOGIES = [
  'Node.js', 'Python', 'React', 'TypeScript', 'FastAPI', 'PostgreSQL',
  'MongoDB', 'Redis', 'RabbitMQ', 'AI/ML', 'Backend', 'Full-stack'
];

const LOCATIONS = [
  'United States', 'Remote', 'Europe', 'Canada', 'India', 'United Kingdom'
];

export function DiscoveryPage() {
  const [provider, setProvider] = useState('github');
  const [selectedTech, setSelectedTech] = useState<string[]>([]);
  const [selectedLocations, setSelectedLocations] = useState<string[]>([]);
  const [keywords, setKeywords] = useState('');
  const [limit, setLimit] = useState(50);

  // Fetch discovery runs
  const { data: runsData, refetch: refetchRuns } = useQuery({
    queryKey: ['discoveryRuns'],
    queryFn: () => discoveryService.listRuns(1, 10),
  });

  // Execute discovery mutation
  const discoveryMutation = useMutation({
    mutationFn: (request: DiscoverySearchRequest) => discoveryService.executeSearch(request),
    onSuccess: () => {
      refetchRuns();
      // Clear form
      setSelectedTech([]);
      setSelectedLocations([]);
      setKeywords('');
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const request: DiscoverySearchRequest = {
      provider,
      technologies: selectedTech.length > 0 ? selectedTech : undefined,
      locations: selectedLocations.length > 0 ? selectedLocations : undefined,
      keywords: keywords ? keywords.split(',').map(k => k.trim()) : undefined,
      limit,
    };

    discoveryMutation.mutate(request);
  };

  const toggleTech = (tech: string) => {
    setSelectedTech(prev =>
      prev.includes(tech) ? prev.filter(t => t !== tech) : [...prev, tech]
    );
  };

  const toggleLocation = (location: string) => {
    setSelectedLocations(prev =>
      prev.includes(location) ? prev.filter(l => l !== location) : [...prev, location]
    );
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'text-green-600 bg-green-50';
      case 'running': return 'text-blue-600 bg-blue-50';
      case 'failed': return 'text-red-600 bg-red-50';
      default: return 'text-gray-600 bg-gray-50';
    }
  };

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Company Discovery</h1>
        <p className="text-gray-600 mt-2">Discover technology companies using multiple data sources</p>
      </div>

      {/* Discovery Form */}
      <Card className="p-6">
        <h2 className="text-xl font-semibold mb-4">Start New Discovery</h2>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Provider Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Discovery Source
            </label>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {PROVIDERS.map(p => (
                <div
                  key={p.value}
                  onClick={() => setProvider(p.value)}
                  className={`p-4 border-2 rounded-lg cursor-pointer transition-colors ${
                    provider === p.value
                      ? 'border-blue-500 bg-blue-50'
                      : 'border-gray-200 hover:border-gray-300'
                  }`}
                >
                  <div className="font-medium">{p.label}</div>
                  <div className="text-sm text-gray-600">{p.description}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Technologies */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Technologies (optional)
            </label>
            <div className="flex flex-wrap gap-2">
              {TECHNOLOGIES.map(tech => (
                <button
                  key={tech}
                  type="button"
                  onClick={() => toggleTech(tech)}
                  className={`px-3 py-1 rounded-full text-sm transition-colors ${
                    selectedTech.includes(tech)
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {tech}
                </button>
              ))}
            </div>
          </div>

          {/* Locations */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Locations (optional)
            </label>
            <div className="flex flex-wrap gap-2">
              {LOCATIONS.map(location => (
                <button
                  key={location}
                  type="button"
                  onClick={() => toggleLocation(location)}
                  className={`px-3 py-1 rounded-full text-sm transition-colors ${
                    selectedLocations.includes(location)
                      ? 'bg-green-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {location}
                </button>
              ))}
            </div>
          </div>

          {/* Keywords */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Additional Keywords (optional, comma-separated)
            </label>
            <input
              type="text"
              value={keywords}
              onChange={(e) => setKeywords(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="e.g., hiring, jobs, startup"
            />
          </div>

          {/* Limit */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Maximum Results: {limit}
            </label>
            <input
              type="range"
              min="10"
              max="200"
              step="10"
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
              className="w-full"
            />
          </div>

          {/* Error Message */}
          {discoveryMutation.isError && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
              {(discoveryMutation.error as any)?.response?.data?.detail || 'Discovery failed. Please try again.'}
            </div>
          )}

          {/* Submit Button */}
          <Button
            type="submit"
            className="w-full"
            disabled={discoveryMutation.isPending}
          >
            {discoveryMutation.isPending ? 'Discovering Companies...' : 'Start Discovery'}
          </Button>
        </form>
      </Card>

      {/* Recent Discovery Runs */}
      <Card className="p-6">
        <h2 className="text-xl font-semibold mb-4">Recent Discoveries</h2>

        {!runsData?.items || runsData.items.length === 0 ? (
          <p className="text-gray-600">No discovery runs yet. Start your first discovery above!</p>
        ) : (
          <div className="space-y-3">
            {runsData.items.map(run => (
              <div
                key={run.id}
                className="p-4 border border-gray-200 rounded-lg"
              >
                <div className="flex justify-between items-start">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium capitalize">{run.provider}</span>
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(run.status)}`}>
                        {run.status}
                      </span>
                    </div>
                    <div className="text-sm text-gray-600 mt-1">
                      {run.total_saved} saved out of {run.total_discovered} discovered
                    </div>
                    <div className="text-xs text-gray-500 mt-1">
                      {new Date(run.started_at).toLocaleString()}
                    </div>
                  </div>
                  {run.error_message && (
                    <div className="text-sm text-red-600 ml-4">
                      Error: {run.error_message}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
