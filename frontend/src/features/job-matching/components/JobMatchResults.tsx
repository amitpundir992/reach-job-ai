import { JobMatch } from '../../../types';

interface JobMatchResultsProps {
  match: JobMatch;
  onClose: () => void;
}

export function JobMatchResults({ match, onClose }: JobMatchResultsProps) {
  const getScoreColor = (score: number): string => {
    if (score >= 80) return 'text-green-700 bg-green-100';
    if (score >= 60) return 'text-yellow-700 bg-yellow-100';
    return 'text-red-700 bg-red-100';
  };

  const getScoreLabel = (score: number): string => {
    if (score >= 80) return 'Excellent Match';
    if (score >= 60) return 'Good Match';
    if (score >= 40) return 'Fair Match';
    return 'Weak Match';
  };

  const renderSkillsCategory = (
    title: string,
    matched: string[] | undefined,
    missing: string[] | undefined
  ) => {
    const hasMatched = matched && matched.length > 0;
    const hasMissing = missing && missing.length > 0;

    if (!hasMatched && !hasMissing) return null;

    return (
      <div className="mb-4">
        <h4 className="font-medium text-gray-900 mb-2">{title}</h4>
        {hasMatched && (
          <div className="mb-2">
            <span className="text-sm font-medium text-green-700">✓ Matched:</span>
            <div className="flex flex-wrap gap-2 mt-1">
              {matched.map((skill, idx) => (
                <span
                  key={idx}
                  className="px-2 py-1 bg-green-100 text-green-800 text-sm rounded"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>
        )}
        {hasMissing && (
          <div>
            <span className="text-sm font-medium text-red-700">✗ Missing:</span>
            <div className="flex flex-wrap gap-2 mt-1">
              {missing.map((skill, idx) => (
                <span
                  key={idx}
                  className="px-2 py-1 bg-red-100 text-red-800 text-sm rounded"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="bg-white rounded-lg shadow-lg max-w-5xl mx-auto">
      {/* Header */}
      <div className="border-b border-gray-200 px-6 py-4 flex justify-between items-center">
        <h2 className="text-2xl font-bold text-gray-900">Job Match Analysis</h2>
        <button
          onClick={onClose}
          className="text-gray-400 hover:text-gray-600"
        >
          <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        </button>
      </div>

      <div className="px-6 py-6 max-h-[calc(100vh-200px)] overflow-y-auto">
        {/* Job Info */}
        <div className="mb-6">
          <h3 className="text-xl font-semibold text-gray-900">{match.job_title}</h3>
          {match.company_name && (
            <p className="text-gray-600">{match.company_name}</p>
          )}
        </div>

        {/* Overall Score */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-2">
            <span className="text-lg font-medium text-gray-900">Overall Match</span>
            <span
              className={`px-4 py-2 rounded-full font-bold text-lg ${getScoreColor(
                match.overall_match_score
              )}`}
            >
              {match.overall_match_score}% - {getScoreLabel(match.overall_match_score)}
            </span>
          </div>

          {/* Score Breakdown */}
          <div className="grid grid-cols-2 gap-4 mt-4">
            <div className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium text-gray-700">Required Skills</span>
                <span className={`font-bold ${getScoreColor(match.required_skills_score).split(' ')[0]}`}>
                  {match.required_skills_score}%
                </span>
              </div>
              <p className="text-xs text-gray-500 mt-1">Weight: 50%</p>
            </div>

            <div className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium text-gray-700">Preferred Skills</span>
                <span className={`font-bold ${getScoreColor(match.preferred_skills_score).split(' ')[0]}`}>
                  {match.preferred_skills_score}%
                </span>
              </div>
              <p className="text-xs text-gray-500 mt-1">Weight: 20%</p>
            </div>

            <div className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium text-gray-700">Experience</span>
                <span className={`font-bold ${getScoreColor(match.experience_score).split(' ')[0]}`}>
                  {match.experience_score}%
                </span>
              </div>
              <p className="text-xs text-gray-500 mt-1">Weight: 20%</p>
            </div>

            <div className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium text-gray-700">Education</span>
                <span className={`font-bold ${getScoreColor(match.education_score).split(' ')[0]}`}>
                  {match.education_score}%
                </span>
              </div>
              <p className="text-xs text-gray-500 mt-1">Weight: 10%</p>
            </div>
          </div>
        </div>

        {/* Required Skills Analysis */}
        {(match.matched_required_skills || match.missing_required_skills) && (
          <div className="mb-6 border border-gray-200 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Required Skills Analysis</h3>
            {Object.entries(match.matched_required_skills || {}).map(([category, _]) => {
              const matched = match.matched_required_skills?.[category];
              const missing = match.missing_required_skills?.[category];
              return renderSkillsCategory(
                category.charAt(0).toUpperCase() + category.slice(1),
                matched,
                missing
              );
            })}
          </div>
        )}

        {/* Preferred Skills Analysis */}
        {(match.matched_preferred_skills || match.missing_preferred_skills) && (
          <div className="mb-6 border border-gray-200 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Preferred Skills Analysis</h3>
            {Object.entries(match.matched_preferred_skills || {}).map(([category, _]) => {
              const matched = match.matched_preferred_skills?.[category];
              const missing = match.missing_preferred_skills?.[category];
              return renderSkillsCategory(
                category.charAt(0).toUpperCase() + category.slice(1),
                matched,
                missing
              );
            })}
          </div>
        )}

        {/* Experience Analysis */}
        {match.experience_match_analysis && (
          <div className="mb-6 border border-gray-200 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Experience Analysis</h3>
            <p className="text-gray-700">{match.experience_match_analysis}</p>
            {match.required_experience_years && (
              <p className="text-sm text-gray-500 mt-2">
                Required: {match.required_experience_years}+ years
              </p>
            )}
          </div>
        )}

        {/* Education Analysis */}
        {match.education_match_analysis && (
          <div className="mb-6 border border-gray-200 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Education Analysis</h3>
            <p className="text-gray-700">{match.education_match_analysis}</p>
            {match.required_education && (
              <p className="text-sm text-gray-500 mt-2">
                Required: {match.required_education}
              </p>
            )}
          </div>
        )}

        {/* Strengths */}
        {match.strengths && match.strengths.length > 0 && (
          <div className="mb-6 border border-green-200 bg-green-50 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-green-900 mb-2">Your Strengths</h3>
            <ul className="list-disc list-inside space-y-1">
              {match.strengths.map((strength, idx) => (
                <li key={idx} className="text-green-800">{strength}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Gaps */}
        {match.gaps && match.gaps.length > 0 && (
          <div className="mb-6 border border-orange-200 bg-orange-50 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-orange-900 mb-2">Areas to Address</h3>
            <ul className="list-disc list-inside space-y-1">
              {match.gaps.map((gap, idx) => (
                <li key={idx} className="text-orange-800">{gap}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Recommendations */}
        {match.recommendations && (
          <div className="mb-6 border border-indigo-200 bg-indigo-50 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-indigo-900 mb-2">Recommendations</h3>
            <p className="text-indigo-800">{match.recommendations}</p>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="border-t border-gray-200 px-6 py-4 flex justify-end">
        <button
          onClick={onClose}
          className="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700"
        >
          Close
        </button>
      </div>
    </div>
  );
}
