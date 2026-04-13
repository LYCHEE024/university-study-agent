// TypeScript type definitions for the application

export interface Document {
  doc_id: string;
  filename: string;
  upload_id: string;
  total_pages: number;
  created_at: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface ChatSession {
  session_id: string;
  doc_id: string;
  upload_id: string;
  messages: ChatMessage[];
}

export interface StudyPageProps {
  params: {
    docId: string;
  };
}
