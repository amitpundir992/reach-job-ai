import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ResumeAnalysis, ResumeAnalysisUpdateRequest } from '../../../types';
import { resumeService } from '../../../services/resume';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../../components/ui/Card';
import { Button } from '../../../components/ui/Button';
import { Alert, AlertDescription } from '../../../components/ui/alert';
import { Badge } from '../../../components/ui/badge';
import {
  Edit2,
  Save,
  X,
  Loader2,
  Briefcase,
  FolderGit2,
  GraduationCap,
  Code,
  AlertCircle,
} from 'lucide-react';

interface ResumeAnalysisViewProps {
  analysis: ResumeAnalysis;
  resumeId: string;
}

export function ResumeAnalysisView({ analysis, resumeId }: ResumeAnalysisViewProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editedData, setEditedData] = useState<ResumeAnalysisUpdateRequest>({});
  const [updateError, setUpdateError] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const updateMutation = useMutation({
    mutationFn: (data: ResumeAnalysisUpdateRequest) =>
      resumeService.updateAnalysis(resumeId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resume-analysis', resumeId] });
      setIsEditing(false);
      setEditedData({});
      setUpdateError(null);
    },
    onError: (error: any) => {
      const message = error.response?.data?.detail || 'Failed to update analysis';
      setUpdateError(message);
    },
  });

  const handleEdit = () => {
    setIsEditing(true);
    setUpdateError(null);
    // Initialize edited data with current values
    setEditedData({
      full_name: analysis.full_name,
      professional_headline: analysis.professional_headline,
      professional_summary: analysis.professional_summary,
    });
  };

  const handleCancel = () => {
    setIsEditing(false);
    setEditedData({});
    setUpdateError(null);
  };

  const handleSave = () => {
    updateMutation.mutate(editedData);
  };

  if (analysis.analysis_status === 'pending') {
    return (
      <Alert>
        <Loader2 className="h-4 w-4 animate-spin" />
        <AlertDescription>Analysis in progress...</AlertDescription>
      </Alert>
    );
  }

  if (analysis.analysis_status === 'failed') {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertDescription>
          Analysis failed: {analysis.analysis_error || 'Unknown error'}
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Actions */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold">Resume Analysis</h2>
          <p className="text-sm text-muted-foreground">
            Analyzed on {new Date(analysis.analyzed_at || '').toLocaleDateString()}
          </p>
        </div>
        <div className="flex gap-2">
          {!isEditing ? (
            <Button onClick={handleEdit} variant="outline" size="sm">
              <Edit2 className="h-4 w-4 mr-2" />
              Edit
            </Button>
          ) : (
            <>
              <Button
                onClick={handleSave}
                disabled={updateMutation.isPending}
                size="sm"
              >
                {updateMutation.isPending ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Save className="h-4 w-4 mr-2" />
                )}
                Save
              </Button>
              <Button onClick={handleCancel} variant="outline" size="sm">
                <X className="h-4 w-4 mr-2" />
                Cancel
              </Button>
            </>
          )}
        </div>
      </div>

      {updateError && (
        <Alert variant="destructive">
          <AlertDescription>{updateError}</AlertDescription>
        </Alert>
      )}

      {/* Professional Summary */}
      <Card>
        <CardHeader>
          <CardTitle>
            {isEditing ? (
              <input
                type="text"
                value={editedData.full_name ?? analysis.full_name ?? ''}
                onChange={(e) =>
                  setEditedData({ ...editedData, full_name: e.target.value })
                }
                className="w-full border rounded px-2 py-1"
                placeholder="Full Name"
              />
            ) : (
              analysis.full_name || 'Name not found'
            )}
          </CardTitle>
          <CardDescription>
            {isEditing ? (
              <input
                type="text"
                value={
                  editedData.professional_headline ??
                  analysis.professional_headline ??
                  ''
                }
                onChange={(e) =>
                  setEditedData({
                    ...editedData,
                    professional_headline: e.target.value,
                  })
                }
                className="w-full border rounded px-2 py-1 mt-1"
                placeholder="Professional Headline"
              />
            ) : (
              analysis.professional_headline || 'Title not found'
            )}
          </CardDescription>
        </CardHeader>
        {analysis.professional_summary && (
          <CardContent>
            {isEditing ? (
              <textarea
                value={
                  editedData.professional_summary ??
                  analysis.professional_summary ??
                  ''
                }
                onChange={(e) =>
                  setEditedData({
                    ...editedData,
                    professional_summary: e.target.value,
                  })
                }
                className="w-full border rounded px-2 py-1 min-h-[100px]"
                placeholder="Professional Summary"
              />
            ) : (
              <p className="text-sm text-muted-foreground">
                {analysis.professional_summary}
              </p>
            )}
          </CardContent>
        )}
      </Card>

      {/* Skills */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Code className="h-5 w-5" />
            Technical Skills
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {analysis.skills.languages.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold mb-2">Programming Languages</h4>
              <div className="flex flex-wrap gap-2">
                {analysis.skills.languages.map((skill, idx) => (
                  <Badge key={idx} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {analysis.skills.frameworks.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold mb-2">Frameworks & Libraries</h4>
              <div className="flex flex-wrap gap-2">
                {analysis.skills.frameworks.map((skill, idx) => (
                  <Badge key={idx} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {analysis.skills.databases.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold mb-2">Databases</h4>
              <div className="flex flex-wrap gap-2">
                {analysis.skills.databases.map((skill, idx) => (
                  <Badge key={idx} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {analysis.skills.cloud.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold mb-2">Cloud & Infrastructure</h4>
              <div className="flex flex-wrap gap-2">
                {analysis.skills.cloud.map((skill, idx) => (
                  <Badge key={idx} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {analysis.skills.tools.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold mb-2">Tools</h4>
              <div className="flex flex-wrap gap-2">
                {analysis.skills.tools.map((skill, idx) => (
                  <Badge key={idx} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {analysis.skills.other.length > 0 && (
            <div>
              <h4 className="text-sm font-semibold mb-2">Other Skills</h4>
              <div className="flex flex-wrap gap-2">
                {analysis.skills.other.map((skill, idx) => (
                  <Badge key={idx} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Work Experience */}
      {analysis.experience.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Briefcase className="h-5 w-5" />
              Work Experience
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {analysis.experience.map((exp, idx) => (
              <div key={idx} className="border-b last:border-0 pb-4 last:pb-0">
                <h4 className="font-semibold">{exp.title}</h4>
                <p className="text-sm text-muted-foreground">{exp.company}</p>
                {exp.duration && (
                  <p className="text-xs text-muted-foreground mt-1">{exp.duration}</p>
                )}
                {exp.responsibilities.length > 0 && (
                  <ul className="list-disc list-inside mt-2 space-y-1">
                    {exp.responsibilities.map((resp, respIdx) => (
                      <li key={respIdx} className="text-sm">
                        {resp}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Projects */}
      {analysis.projects.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FolderGit2 className="h-5 w-5" />
              Projects
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {analysis.projects.map((project, idx) => (
              <div key={idx} className="border-b last:border-0 pb-4 last:pb-0">
                <h4 className="font-semibold">{project.name}</h4>
                <p className="text-sm text-muted-foreground mt-1">
                  {project.description}
                </p>
                {project.technologies.length > 0 && (
                  <div className="flex flex-wrap gap-2 mt-2">
                    {project.technologies.map((tech, techIdx) => (
                      <Badge key={techIdx} variant="outline" className="text-xs">
                        {tech}
                      </Badge>
                    ))}
                  </div>
                )}
                {project.outcomes && (
                  <p className="text-sm text-green-600 mt-2">✓ {project.outcomes}</p>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Education */}
      {analysis.education.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <GraduationCap className="h-5 w-5" />
              Education
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {analysis.education.map((edu, idx) => (
              <div key={idx} className="border-b last:border-0 pb-3 last:pb-0">
                <h4 className="font-semibold">{edu.degree}</h4>
                <p className="text-sm text-muted-foreground">{edu.institution}</p>
                {edu.year && (
                  <p className="text-xs text-muted-foreground mt-1">
                    Graduated: {edu.year}
                  </p>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
