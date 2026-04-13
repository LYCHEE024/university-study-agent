'use client';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function TestImagePage() {
  return (
    <div className="p-8">
      <h1 className="text-2xl mb-4">Image Test</h1>
      <img
        src={`${API_BASE_URL}/api/document/bilingual-comp-ad612f2d/page/1/image`}
        alt="Test"
        onLoad={() => console.log('Image loaded successfully')}
        onError={(e) => console.log('Image failed to load', e)}
        className="border-2 border-red-500"
      />
    </div>
  );
}
