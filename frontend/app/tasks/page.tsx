'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2, CheckCircle2, XCircle, Trash2, RefreshCw } from 'lucide-react';

interface Job {
  job_id: string;
  status: string;
  upload_id: string;
  doc_id: string | null;
  current_tranche: number;
  total_tranches: number;
  progress: number;
  eta_seconds: number | null;
  current_step: string;
  created_at: string;
  completed_at: string | null;
  error_message: string | null;
  process_pid: number | null;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function TasksPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deletingJobId, setDeletingJobId] = useState<string | null>(null);

  const fetchJobs = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/generate/jobs`);
      if (!response.ok) {
        throw new Error('Failed to fetch jobs');
      }
      const data = await response.json();
      setJobs(data.jobs || []);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load jobs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();

    // Auto-refresh every 5 seconds
    const interval = setInterval(fetchJobs, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleDelete = async (jobId: string) => {
    if (!confirm('Are you sure you want to delete this job?')) {
      return;
    }

    setDeletingJobId(jobId);
    try {
      const response = await fetch(`${API_BASE_URL}/api/generate/jobs/${jobId}`, {
        method: 'DELETE',
      });

      if (!response.ok) {
        throw new Error('Failed to delete job');
      }

      // Remove from list
      setJobs(jobs.filter(j => j.job_id !== jobId));
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to delete job');
    } finally {
      setDeletingJobId(null);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'DONE':
        return 'text-green-600 bg-green-50';
      case 'FAILED':
        return 'text-red-600 bg-red-50';
      case 'PROCESSING':
        return 'text-blue-600 bg-blue-50';
      case 'PENDING':
        return 'text-yellow-600 bg-yellow-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'DONE':
        return <CheckCircle2 className="w-5 h-5" />;
      case 'FAILED':
        return <XCircle className="w-5 h-5" />;
      case 'PROCESSING':
      case 'PENDING':
        return <Loader2 className="w-5 h-5 animate-spin" />;
      default:
        return null;
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900 mb-2">
              Generation Tasks
            </h1>
            <p className="text-gray-600">
              Monitor and manage all Magic Learning generation tasks
            </p>
          </div>
          <button
            onClick={fetchJobs}
            className="flex items-center gap-2 px-4 py-2 bg-white rounded-lg shadow hover:shadow-md transition-shadow"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
            <p className="text-red-800">{error}</p>
          </div>
        )}

        {jobs.length === 0 ? (
          <div className="bg-white rounded-lg shadow-lg p-12 text-center">
            <p className="text-gray-500 text-lg">No generation tasks found</p>
          </div>
        ) : (
          <div className="space-y-4">
            {jobs.map((job) => (
              <div
                key={job.job_id}
                className="bg-white rounded-lg shadow-lg p-6 hover:shadow-xl transition-shadow"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-3">
                      <span className={`flex items-center gap-2 px-3 py-1 rounded-full text-sm font-medium ${getStatusColor(job.status)}`}>
                        {getStatusIcon(job.status)}
                        {job.status}
                      </span>
                      {job.status === 'PROCESSING' && (
                        <span className="text-sm text-gray-600">
                          {job.progress}% complete
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <span className="text-gray-500">Job ID:</span>
                        <span className="ml-2 font-mono text-xs">{job.job_id.substring(0, 8)}...</span>
                      </div>
                      <div>
                        <span className="text-gray-500">Upload ID:</span>
                        <span className="ml-2 font-mono text-xs">{job.upload_id.substring(0, 8)}...</span>
                      </div>
                      <div>
                        <span className="text-gray-500">Created:</span>
                        <span className="ml-2">{formatDate(job.created_at)}</span>
                      </div>
                      {job.doc_id && (
                        <div>
                          <span className="text-gray-500">Document:</span>
                          <button
                            onClick={() => router.push(`/study/${job.doc_id}`)}
                            className="ml-2 text-blue-600 hover:underline"
                          >
                            View
                          </button>
                        </div>
                      )}
                    </div>

                    {job.current_step && (
                      <div className="mt-3 text-sm text-gray-600">
                        <span className="font-medium">Status:</span> {job.current_step}
                      </div>
                    )}

                    {job.status === 'PROCESSING' && (
                      <div className="mt-3">
                        <div className="w-full bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${job.progress}%` }}
                          />
                        </div>
                      </div>
                    )}

                    {job.error_message && (
                      <div className="mt-3 text-sm text-red-600 bg-red-50 p-2 rounded">
                        <span className="font-medium">Error:</span> {job.error_message.substring(0, 200)}
                        {job.error_message.length > 200 && '...'}
                      </div>
                    )}
                  </div>

                  <button
                    onClick={() => handleDelete(job.job_id)}
                    disabled={deletingJobId === job.job_id}
                    className="ml-4 p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
                    title="Delete job"
                  >
                    {deletingJobId === job.job_id ? (
                      <Loader2 className="w-5 h-5 animate-spin" />
                    ) : (
                      <Trash2 className="w-5 h-5" />
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
