"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { CheckCircle, XCircle, Loader2 } from "lucide-react";
import { GenerationProgress } from "@/components/progress/GenerationProgress";

interface ProgressData {
  status: "processing" | "completed" | "failed";
  progress_percentage: number;
  time_elapsed: string;
  time_remaining: string;
  estimated_total_time: string;
  current_tranche: number;
  total_tranches: number;
  tranche_details: any[];
  pages_completed: number;
  total_pages: number;
  current_stage: string;
  doc_id?: string;
  error_message?: string;
}

export default function GenerationProgressPage() {
  const router = useRouter();
  const params = useParams();
  const jobId = params.jobId as string;
  const [progress, setProgress] = useState<ProgressData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [redirecting, setRedirecting] = useState(false);

  useEffect(() => {
    if (!jobId) return;

    let intervalId: NodeJS.Timeout;

    const fetchProgress = async () => {
      try {
        const response = await fetch(
          `http://localhost:8000/api/generate/status/${jobId}`
        );

        if (!response.ok) {
          throw new Error("Failed to fetch progress");
        }

        const data = await response.json();
        setProgress(data);

        // Auto-redirect when completed
        if (data.status === "completed" && data.doc_id) {
          setRedirecting(true);
          setTimeout(() => {
            router.push(`/study/${data.doc_id}`);
          }, 3000);
        }

        // Stop polling if completed or failed
        if (data.status === "completed" || data.status === "failed") {
          clearInterval(intervalId);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to fetch progress");
        clearInterval(intervalId);
      }
    };

    // Initial fetch
    fetchProgress();

    // Poll every 2 seconds
    intervalId = setInterval(fetchProgress, 2000);

    return () => clearInterval(intervalId);
  }, [jobId, router]);

  if (error) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-red-50 to-red-100 flex items-center justify-center p-8">
        <div className="max-w-md w-full bg-white rounded-lg shadow-xl p-8 text-center">
          <XCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Error</h2>
          <p className="text-gray-600 mb-6">{error}</p>
          <button
            onClick={() => router.push("/")}
            className="px-6 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800"
          >
            Back to Home
          </button>
        </div>
      </div>
    );
  }

  if (!progress) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-16 h-16 text-blue-500 animate-spin mx-auto mb-4" />
          <p className="text-gray-600">Loading progress...</p>
        </div>
      </div>
    );
  }

  if (progress.status === "completed") {
    return (
      <div className="min-h-screen bg-gradient-to-br from-green-50 to-green-100 flex items-center justify-center p-8">
        <div className="max-w-md w-full bg-white rounded-lg shadow-xl p-8 text-center">
          <CheckCircle className="w-20 h-20 text-green-500 mx-auto mb-4" />
          <h2 className="text-3xl font-bold text-gray-900 mb-2">
            Generation Complete!
          </h2>
          <p className="text-gray-600 mb-2">
            Your magic learning content is ready
          </p>
          <p className="text-sm text-gray-500 mb-6">
            {redirecting ? "Redirecting to study page..." : ""}
          </p>
          {!redirecting && (
            <button
              onClick={() => router.push(`/study/${progress.doc_id}`)}
              className="px-8 py-3 bg-green-600 text-white rounded-lg hover:bg-green-700 text-lg font-medium"
            >
              Go to Study Page
            </button>
          )}
        </div>
      </div>
    );
  }

  if (progress.status === "failed") {
    return (
      <div className="min-h-screen bg-gradient-to-br from-red-50 to-red-100 flex items-center justify-center p-8">
        <div className="max-w-md w-full bg-white rounded-lg shadow-xl p-8 text-center">
          <XCircle className="w-16 h-16 text-red-500 mx-auto mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 mb-2">
            Generation Failed
          </h2>
          <p className="text-gray-600 mb-6">
            {progress.error_message || "An error occurred during generation"}
          </p>
          <button
            onClick={() => router.push("/upload")}
            className="px-6 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800"
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 py-8">
      <GenerationProgress progress={progress} />
    </div>
  );
}
