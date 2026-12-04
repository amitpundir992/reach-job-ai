import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useParams, useNavigate } from 'react-router-dom';
import { contactService, type ContactUpdateRequest, type ContactSource } from '../../services/contact';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { formatDateTime } from '../../lib/utils';
import { EmailList } from '../emails/EmailList';
import { EmailDiscoveryButton } from '../emails/EmailDiscoveryButton';

export function ContactDetailPage() {
  const { contactId } = useParams<{ contactId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  
  const [isEditing, setIsEditing] = useState(false);
  const [editForm, setEditForm] = useState<ContactUpdateRequest>({});

  // Fetch contact details
  const { data: contact, isLoading, error } = useQuery({
    queryKey: ['contact', contactId],
    queryFn: () => contactService.getContact(contactId!),
    enabled: !!contactId,
  });

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: (data: ContactUpdateRequest) => contactService.updateContact(contactId!, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contact', contactId] });
      queryClient.invalidateQueries({ queryKey: ['contacts'] });
      setIsEditing(false);
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: () => contactService.deleteContact(contactId!),
    onSuccess: () => {
      navigate('/contacts');
    },
  });

  const handleEdit = () => {
    if (contact) {
      setEditForm({
        full_name: contact.full_name,
        current_title: contact.current_title,
        professional_summary: contact.professional_summary,
        linkedin_url: contact.linkedin_url,
        professional_website: contact.professional_website,
        location: contact.location,
      });
      setIsEditing(true);
    }
  };

  const handleSave = () => {
    updateMutation.mutate(editForm);
  };

  const handleDelete = () => {
    if (confirm('Are you sure you want to remove this contact? This action cannot be undone.')) {
      deleteMutation.mutate();
    }
  };

  const getConfidenceBadgeColor = (score: number) => {
    if (score >= 0.8) return 'bg-green-100 text-green-800';
    if (score >= 0.6) return 'bg-yellow-100 text-yellow-800';
    return 'bg-gray-100 text-gray-800';
  };

  if (isLoading) {
    return (
      <div className="p-6">
        <div className="text-center py-12">
          <div className="text-gray-600">Loading contact details...</div>
        </div>
      </div>
    );
  }

  if (error || !contact) {
    return (
      <div className="p-6">
        <div className="text-center py-12">
          <div className="text-red-600 mb-4">Failed to load contact details</div>
          <Button onClick={() => navigate('/contacts')}>
            Back to Contacts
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
            onClick={() => navigate('/contacts')}
            variant="ghost"
            className="mb-2"
          >
            ← Back to Contacts
          </Button>
          <h1 className="text-3xl font-bold text-gray-900">{contact.full_name}</h1>
          <p className="text-gray-600 mt-1">{contact.current_title || 'No title specified'}</p>
        </div>
        <div className="flex gap-2">
          {!isEditing ? (
            <>
              <Button onClick={handleEdit} variant="outline">
                Edit Contact
              </Button>
              <Button onClick={handleDelete} variant="destructive">
                Remove Contact
              </Button>
            </>
          ) : (
            <>
              <Button onClick={() => setIsEditing(false)} variant="outline">
                Cancel
              </Button>
              <Button onClick={handleSave} disabled={updateMutation.isPending}>
                {updateMutation.isPending ? 'Saving...' : 'Save Changes'}
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Contact Information */}
      <Card className="p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Contact Information</h2>
        
        {!isEditing ? (
          <div className="grid grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700">Full Name</label>
              <p className="mt-1 text-gray-900">{contact.full_name}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Current Title</label>
              <p className="mt-1 text-gray-900">{contact.current_title || 'Not specified'}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Location</label>
              <p className="mt-1 text-gray-900">{contact.location || 'Not specified'}</p>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">LinkedIn Profile</label>
              {contact.linkedin_url ? (
                <a
                  href={contact.linkedin_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-1 text-blue-600 hover:underline inline-block"
                >
                  View Profile
                </a>
              ) : (
                <p className="mt-1 text-gray-900">Not available</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Professional Website</label>
              {contact.professional_website ? (
                <a
                  href={contact.professional_website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-1 text-blue-600 hover:underline inline-block"
                >
                  Visit Website
                </a>
              ) : (
                <p className="mt-1 text-gray-900">Not available</p>
              )}
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-gray-700">Professional Summary</label>
              <p className="mt-1 text-gray-900 whitespace-pre-wrap">
                {contact.professional_summary || 'Not available'}
              </p>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Full Name
              </label>
              <input
                type="text"
                value={editForm.full_name || ''}
                onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Current Title
              </label>
              <input
                type="text"
                value={editForm.current_title || ''}
                onChange={(e) => setEditForm({ ...editForm, current_title: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Location
              </label>
              <input
                type="text"
                value={editForm.location || ''}
                onChange={(e) => setEditForm({ ...editForm, location: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                LinkedIn URL
              </label>
              <input
                type="url"
                value={editForm.linkedin_url || ''}
                onChange={(e) => setEditForm({ ...editForm, linkedin_url: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Professional Website
              </label>
              <input
                type="url"
                value={editForm.professional_website || ''}
                onChange={(e) => setEditForm({ ...editForm, professional_website: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Professional Summary
              </label>
              <textarea
                value={editForm.professional_summary || ''}
                onChange={(e) => setEditForm({ ...editForm, professional_summary: e.target.value })}
                rows={4}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        )}

        {updateMutation.isError && (
          <div className="mt-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
            Failed to update contact. Please try again.
          </div>
        )}
      </Card>

      {/* Email Addresses */}
      <Card className="p-6">
        <div className="flex justify-between items-center mb-4">
          <div>
            <h2 className="text-xl font-semibold text-gray-900">Email Addresses</h2>
            <p className="text-sm text-gray-600 mt-1">
              Discovered and verified email addresses for this contact
            </p>
          </div>
          <EmailDiscoveryButton 
            contactId={contactId!}
          />
        </div>
        
        <EmailList 
          contactId={contactId}
        />
      </Card>

      {/* Source Evidence */}
      <Card className="p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Source Evidence</h2>
        
        {contact.sources && contact.sources.length > 0 ? (
          <div className="space-y-4">
            {contact.sources.map((source: ContactSource, index: number) => (
              <div key={source.id} className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <span className="font-medium text-gray-900">Source {index + 1}</span>
                    <span className="ml-2 text-sm text-gray-600 capitalize">
                      ({source.source_type.replace(/_/g, ' ')})
                    </span>
                  </div>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getConfidenceBadgeColor(source.confidence_score)}`}>
                    {(source.confidence_score * 100).toFixed(0)}% confidence
                  </span>
                </div>
                
                {source.source_title && (
                  <div className="mb-2">
                    <span className="text-sm font-medium text-gray-700">Title: </span>
                    <span className="text-sm text-gray-900">{source.source_title}</span>
                  </div>
                )}
                
                <div className="mb-2">
                  <span className="text-sm font-medium text-gray-700">URL: </span>
                  <a
                    href={source.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm text-blue-600 hover:underline"
                  >
                    {source.source_url}
                  </a>
                </div>
                
                {source.evidence_text && (
                  <div className="mt-3 p-3 bg-white rounded border border-gray-200">
                    <span className="text-xs font-medium text-gray-700 uppercase">Evidence:</span>
                    <p className="text-sm text-gray-900 mt-1 whitespace-pre-wrap">{source.evidence_text}</p>
                  </div>
                )}
                
                <div className="mt-2 text-xs text-gray-500">
                  Retrieved: {formatDateTime(source.retrieved_at)}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8 text-gray-600">
            No source evidence available
          </div>
        )}
      </Card>

      {/* Metadata */}
      <Card className="p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Metadata</h2>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-gray-700 font-medium">Contact ID:</span>
            <span className="ml-2 text-gray-900 font-mono text-xs">{contact.id}</span>
          </div>
          <div>
            <span className="text-gray-700 font-medium">Normalized Name:</span>
            <span className="ml-2 text-gray-900">{contact.normalized_name}</span>
          </div>
          <div>
            <span className="text-gray-700 font-medium">Created:</span>
            <span className="ml-2 text-gray-900">{formatDateTime(contact.created_at)}</span>
          </div>
          <div>
            <span className="text-gray-700 font-medium">Last Updated:</span>
            <span className="ml-2 text-gray-900">{formatDateTime(contact.updated_at)}</span>
          </div>
        </div>
      </Card>
    </div>
  );
}
