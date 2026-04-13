// API client for backend communication

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Helper to get auth token from localStorage
const getAuthToken = () => {
  if (typeof window !== 'undefined') {
    return localStorage.getItem('access_token');
  }
  return null;
};

// Helper to get auth headers
const getAuthHeaders = () => {
  const token = getAuthToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
};

export const api = {
  // Authentication endpoints
  async register(email: string, password: string, username: string) {
    const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, username }),
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Registration failed');
    }
    return response.json();
  },

  async login(email: string, password: string) {
    const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Login failed');
    }
    return response.json();
  },

  async getCurrentUser() {
    const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
      headers: getAuthHeaders(),
    });
    if (!response.ok) {
      throw new Error('Failed to get current user');
    }
    return response.json();
  },

  async refreshToken(refreshToken: string) {
    const response = await fetch(`${API_BASE_URL}/api/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!response.ok) {
      throw new Error('Failed to refresh token');
    }
    return response.json();
  },
  // Document endpoints
  async getDocuments() {
    const response = await fetch(`${API_BASE_URL}/api/comprehensive-learning/`, {
      headers: getAuthHeaders(),
    });
    if (!response.ok) throw new Error('Failed to fetch documents');
    return response.json();
  },

  async getDocument(docId: string) {
    // docId format: bilingual-comp-{upload_id} or english-comp-{upload_id}
    const response = await fetch(`${API_BASE_URL}/api/comprehensive-learning/${docId}`, {
      headers: getAuthHeaders(),
    });
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
      console.error('Failed to fetch document:', {
        status: response.status,
        statusText: response.statusText,
        docId,
        error: errorData
      });
      throw new Error(`Failed to fetch document: ${response.status} ${errorData.detail || response.statusText}`);
    }
    return response.json();
  },

  getPageImage(docId: string, pageNum: number) {
    // Add timestamp to prevent caching issues
    const timestamp = Date.now();
    return `${API_BASE_URL}/api/document/${docId}/page/${pageNum}/image?t=${timestamp}`;
  },

  // Chat endpoints
  async createChatSession(docId: string, uploadId: string) {
    const response = await fetch(`${API_BASE_URL}/api/chat/session`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ doc_id: docId, upload_id: uploadId }),
    });
    if (!response.ok) throw new Error('Failed to create chat session');
    return response.json();
  },

  async sendChatMessage(
    sessionId: string,
    docId: string,
    uploadId: string,
    message: string,
    currentPage: number,
    highlightedText?: string | null
  ) {
    // Set a 180-second timeout for chat messages (LLM with history can take up to 150s)
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 180000);

    try {
      const response = await fetch(`${API_BASE_URL}/api/chat/message`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          chat_id: sessionId,  // Backend expects 'chat_id', not 'session_id'
          doc_id: docId,
          upload_id: uploadId,
          message,
          page_number: currentPage,  // Backend expects 'page_number', not 'current_page'
          highlighted_text: highlightedText || null,
          context: null,
        }),
        signal: controller.signal,
      });
      clearTimeout(timeoutId);
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
        console.error('Chat API error:', {
          status: response.status,
          statusText: response.statusText,
          error: errorData
        });
        // Special handling for insufficient balance
        if (response.status === 402) {
          throw new Error('INSUFFICIENT_BALANCE');
        }
        throw new Error(`Failed to send message: ${response.status} ${errorData.detail || response.statusText}`);
      }
      return response.json();
    } catch (error) {
      clearTimeout(timeoutId);
      throw error;
    }
  },
};
