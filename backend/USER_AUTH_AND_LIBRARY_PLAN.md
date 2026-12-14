# User Authentication & Document Library Implementation Plan

## Overview

Transform the Magic Learning system from single-user prototype to multi-user production system with:
- User registration and authentication
- Personal document library for each user
- Secure storage of user information
- Document access control and management

## Current System State

### What We Have:
- ✅ File upload and processing
- ✅ Magic learning generation
- ✅ Magic Tutor chat system
- ✅ Document viewer
- ❌ No user authentication
- ❌ No document ownership
- ❌ No user data storage
- ❌ All documents are public/shared

### What We Need:
- User registration and login
- Personal document library per user
- Document ownership and access control
- Secure user data storage
- Session management

---

## Part 1: User Authentication System

### 1.1 Authentication Strategy

**Recommended Approach: JWT (JSON Web Tokens) + HTTP-Only Cookies**

**Why JWT?**
- Stateless authentication (scalable)
- Works well with REST APIs
- Can include user metadata in token
- Industry standard

**Why HTTP-Only Cookies?**
- More secure than localStorage (XSS protection)
- Automatic transmission with requests
- Can set secure flags for HTTPS

**Alternative Approaches:**
1. **Session-based auth** (Redis/database sessions)
   - Pros: Can revoke sessions immediately
   - Cons: Requires session storage, less scalable

2. **OAuth 2.0** (Google, GitHub login)
   - Pros: No password management, trusted providers
   - Cons: Dependency on third parties, more complex

3. **Magic Links** (email-based passwordless)
   - Pros: No password to remember
   - Cons: Requires email service, slower login

**Decision: Start with JWT + HTTP-Only Cookies, add OAuth later**

### 1.2 User Registration Flow

```
User Registration:
1. User fills form: email, password, name
2. Backend validates:
   - Email format
   - Email uniqueness
   - Password strength (min 8 chars, uppercase, lowercase, number)
3. Hash password with bcrypt (cost factor: 12)
4. Create user record in database
5. Send verification email (optional but recommended)
6. Return success message
7. Auto-login or redirect to login page
```

**Email Verification (Recommended for Production):**
- Generate verification token (UUID)
- Store token in database with expiry (24 hours)
- Send email with verification link
- User clicks link → verify token → activate account
- Prevents fake email registrations

### 1.3 Login Flow

```
User Login:
1. User submits email + password
2. Backend:
   - Find user by email
   - Compare password hash with bcrypt
   - If valid:
     - Generate JWT token with payload:
       {
         user_id: "uuid",
         email: "user@example.com",
         name: "User Name",
         exp: timestamp (7 days from now)
       }
     - Sign token with secret key
     - Set HTTP-only cookie with token
     - Return user info (without password)
   - If invalid:
     - Return 401 Unauthorized
     - Rate limit to prevent brute force
```

**Security Measures:**
- Rate limiting: Max 5 login attempts per 15 minutes per IP
- Account lockout: Lock account after 10 failed attempts
- Password hashing: bcrypt with cost factor 12
- JWT secret: Strong random string (256 bits)
- Token expiry: 7 days (refresh token for longer sessions)

### 1.4 Session Management

**Access Token (Short-lived):**
- Expires in 7 days
- Stored in HTTP-only cookie
- Used for API authentication

**Refresh Token (Long-lived) - Optional:**
- Expires in 30 days
- Stored in database
- Used to get new access token
- Can be revoked

**Logout:**
- Clear HTTP-only cookie
- Invalidate refresh token (if used)
- Redirect to login page

### 1.5 Password Reset Flow

```
Password Reset:
1. User clicks "Forgot Password"
2. User enters email
3. Backend:
   - Generate reset token (UUID)
   - Store token in database with expiry (1 hour)
   - Send email with reset link
4. User clicks link → enters new password
5. Backend:
   - Verify token is valid and not expired
   - Hash new password
   - Update user record
   - Invalidate reset token
   - Send confirmation email
```

---

## Part 2: Database Schema Design

### 2.1 Users Table

```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,

    -- Account status
    is_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP,

    -- Profile (optional)
    avatar_url VARCHAR(500),
    bio TEXT,

    -- Security
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMP,

    -- Indexes
    INDEX idx_email (email),
    INDEX idx_created_at (created_at)
);
```

### 2.2 Email Verification Tokens Table

```sql
CREATE TABLE email_verification_tokens (
    token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_token (token),
    INDEX idx_user_id (user_id)
);
```

### 2.3 Password Reset Tokens Table

```sql
CREATE TABLE password_reset_tokens (
    token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_token (token),
    INDEX idx_user_id (user_id)
);
```

### 2.4 Refresh Tokens Table (Optional)

```sql
CREATE TABLE refresh_tokens (
    token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(500) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    revoked_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_token (token),
    INDEX idx_user_id (user_id)
);
```

### 2.5 Update Existing Tables for User Ownership

**uploaded_files table:**
```sql
ALTER TABLE uploaded_files
ADD COLUMN user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
ADD COLUMN is_public BOOLEAN DEFAULT FALSE,
ADD INDEX idx_user_id (user_id);
```

**comprehensive_learning table (if exists):**
```sql
ALTER TABLE comprehensive_learning
ADD COLUMN user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
ADD COLUMN is_public BOOLEAN DEFAULT FALSE,
ADD INDEX idx_user_id (user_id);
```

**chat_sessions table:**
```sql
ALTER TABLE chat_sessions
ADD COLUMN user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
ADD INDEX idx_user_id (user_id);
```

**chat_history table:**
```sql
ALTER TABLE chat_history
ADD COLUMN user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
ADD INDEX idx_user_id (user_id);
```

---

## Part 3: Document Library System

### 3.1 Library Features

**Core Features:**
1. **My Documents** - List all user's uploaded documents
2. **Document Metadata** - Title, subject, week, upload date, status
3. **Search & Filter** - By subject, week, date, status
4. **Sort** - By date, name, subject
5. **Delete** - Remove documents (soft delete recommended)
6. **Share** - Share documents with other users (optional)
7. **Favorites** - Mark documents as favorites

**Advanced Features (Future):**
1. **Folders/Collections** - Organize documents into folders
2. **Tags** - Custom tags for documents
3. **Notes** - Add personal notes to documents
4. **Export** - Download documents as PDF/markdown
5. **Collaboration** - Share with classmates, comments

### 3.2 Document Access Control

**Access Levels:**
1. **Private** - Only owner can access
2. **Public** - Anyone with link can access
3. **Shared** - Specific users can access (future)

**Implementation:**
```python
def check_document_access(user_id: str, doc_id: str, db: Session) -> bool:
    """Check if user has access to document"""
    doc = db.query(ComprehensiveLearning).filter_by(doc_id=doc_id).first()

    if not doc:
        return False

    # Owner always has access
    if doc.user_id == user_id:
        return True

    # Public documents are accessible
    if doc.is_public:
        return True

    # Check shared access (future)
    # shared = db.query(SharedDocuments).filter_by(
    #     doc_id=doc_id,
    #     shared_with_user_id=user_id
    # ).first()
    # if shared:
    #     return True

    return False
```

### 3.3 Library API Endpoints

**Document Management:**
```
GET    /api/library/documents          - List user's documents
GET    /api/library/documents/:id      - Get document details
DELETE /api/library/documents/:id      - Delete document
PATCH  /api/library/documents/:id      - Update document metadata
POST   /api/library/documents/:id/favorite - Toggle favorite
```

**Search & Filter:**
```
GET /api/library/documents?search=query&subject=finance&week=2&sort=date
```

**Statistics:**
```
GET /api/library/stats - Get user's library statistics
Response:
{
  total_documents: 15,
  total_pages: 450,
  subjects: ["Finance", "Economics", "Marketing"],
  recent_uploads: [...],
  storage_used: "125 MB"
}
```

---

## Part 4: Security & Production Considerations

### 4.1 Data Storage & Privacy

**User Data Storage:**

**Development/Testing:**
- PostgreSQL database (local or Docker)
- Store on local machine or development server
- Use environment variables for credentials

**Production Options:**

**Option 1: Self-Hosted (Full Control)**
- **Database**: PostgreSQL on VPS (DigitalOcean, Linode, AWS EC2)
- **File Storage**: Local disk or S3-compatible storage (MinIO, Backblaze B2)
- **Pros**: Full control, no vendor lock-in, cost-effective at scale
- **Cons**: Requires server management, backups, security updates

**Option 2: Managed Services (Easy to Scale)**
- **Database**:
  - AWS RDS PostgreSQL
  - Google Cloud SQL
  - Supabase (PostgreSQL + Auth built-in)
  - Neon (Serverless PostgreSQL)
- **File Storage**:
  - AWS S3
  - Google Cloud Storage
  - Cloudflare R2 (no egress fees)
- **Pros**: Automatic backups, scaling, security patches
- **Cons**: Higher cost, vendor lock-in

**Option 3: Hybrid (Recommended for Start)**
- **Database**: Supabase (free tier: 500MB, 2GB bandwidth)
- **File Storage**: Cloudflare R2 (free tier: 10GB storage, no egress fees)
- **Backend**: Railway/Render (free tier available)
- **Frontend**: Vercel/Netlify (free tier)
- **Pros**: Free to start, easy to scale, managed services
- **Cons**: Free tier limits

**Recommended Stack for Production:**
```
Frontend: Vercel (Next.js)
Backend: Railway or Render (FastAPI)
Database: Supabase or Neon
File Storage: Cloudflare R2 or AWS S3
Email: SendGrid or Resend
Monitoring: Sentry
Analytics: PostHog or Plausible
```

### 4.2 Data Protection & Compliance

**GDPR Compliance (if serving EU users):**
1. **Right to Access** - Users can download their data
2. **Right to Deletion** - Users can delete their account and all data
3. **Data Minimization** - Only collect necessary data
4. **Consent** - Clear privacy policy and terms of service
5. **Data Portability** - Export data in standard format (JSON)

**Security Best Practices:**
1. **Encryption at Rest** - Database encryption
2. **Encryption in Transit** - HTTPS only (TLS 1.3)
3. **Password Security** - bcrypt hashing, no plaintext storage
4. **API Security** - Rate limiting, CORS, input validation
5. **Secrets Management** - Environment variables, never commit secrets
6. **Audit Logging** - Log important actions (login, document access)
7. **Regular Backups** - Automated daily backups with retention policy
8. **Security Headers** - CSP, HSTS, X-Frame-Options, etc.

**Data Retention Policy:**
- Active users: Keep all data
- Inactive users (1 year): Send reminder email
- Inactive users (2 years): Archive or delete (with notice)
- Deleted accounts: Soft delete for 30 days, then hard delete

### 4.3 File Storage Strategy

**Current System:**
- Files stored in `data/uploads/` directory
- Magic learning stored in `data/comprehensive_learning/`

**Production Strategy:**

**Option A: Local Disk (Simple, Low Cost)**
- Store files on server disk
- Pros: Simple, fast, no external dependencies
- Cons: Not scalable, no redundancy, backup complexity
- **Use case**: Small deployments (<1000 users)

**Option B: Object Storage (Recommended)**
- Store files in S3/R2/GCS
- Pros: Scalable, redundant, CDN integration, automatic backups
- Cons: Additional cost, network latency
- **Use case**: Production deployments

**Implementation:**
```python
# Abstract storage interface
class StorageService:
    def upload_file(self, file: UploadFile, user_id: str) -> str:
        """Upload file and return file_id"""
        pass

    def download_file(self, file_id: str) -> bytes:
        """Download file by file_id"""
        pass

    def delete_file(self, file_id: str) -> bool:
        """Delete file by file_id"""
        pass

# Local storage implementation
class LocalStorageService(StorageService):
    def upload_file(self, file: UploadFile, user_id: str) -> str:
        file_id = str(uuid.uuid4())
        path = f"data/uploads/{user_id}/{file_id}.{file.filename.split('.')[-1]}"
        # Save file to disk
        return file_id

# S3 storage implementation
class S3StorageService(StorageService):
    def upload_file(self, file: UploadFile, user_id: str) -> str:
        file_id = str(uuid.uuid4())
        key = f"uploads/{user_id}/{file_id}.{file.filename.split('.')[-1]}"
        # Upload to S3
        return file_id
```

**File Organization:**
```
Storage Structure:
/uploads/{user_id}/{file_id}.{ext}
/magic-learning/{user_id}/{doc_id}.json
/magic-learning/{user_id}/{doc_id}.md
/avatars/{user_id}.{ext}
```

### 4.4 Cost Estimation (Monthly)

**Small Scale (100 users, 10GB storage):**
- Supabase: Free tier
- Cloudflare R2: Free tier
- Railway: $5-10
- SendGrid: Free tier (100 emails/day)
- **Total: $5-10/month**

**Medium Scale (1,000 users, 100GB storage):**
- Supabase: $25
- Cloudflare R2: $1.50 (storage) + $0 (egress)
- Railway: $20-30
- SendGrid: $15 (40k emails/month)
- **Total: $60-70/month**

**Large Scale (10,000 users, 1TB storage):**
- AWS RDS: $100-200
- AWS S3: $23 (storage) + $90 (egress)
- AWS EC2: $50-100
- SendGrid: $90 (100k emails/month)
- **Total: $350-500/month**

---

## Part 5: Implementation Phases

### Phase 1: Backend Authentication (Week 1)

**Tasks:**
1. Create database schema for users and tokens
2. Implement user registration endpoint
3. Implement login endpoint with JWT
4. Implement password hashing with bcrypt
5. Add authentication middleware
6. Implement logout endpoint
7. Add rate limiting for auth endpoints

**Files to Create:**
- `app/models/user.py` - User SQLAlchemy model
- `app/models/auth_tokens.py` - Token models
- `app/services/auth_service.py` - Authentication logic
- `app/services/password_service.py` - Password hashing/verification
- `app/services/jwt_service.py` - JWT token generation/verification
- `app/api/endpoints/auth.py` - Auth endpoints
- `app/middleware/auth_middleware.py` - JWT verification middleware
- `app/core/security.py` - Security utilities

**API Endpoints:**
```
POST /api/auth/register
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
POST /api/auth/refresh
```

### Phase 2: Frontend Authentication (Week 1-2)

**Tasks:**
1. Create registration page
2. Create login page
3. Implement JWT storage in HTTP-only cookies
4. Add authentication context/provider
5. Implement protected routes
6. Add logout functionality
7. Create user profile page

**Files to Create:**
- `frontend/app/auth/register/page.tsx` - Registration page
- `frontend/app/auth/login/page.tsx` - Login page
- `frontend/contexts/AuthContext.tsx` - Auth state management
- `frontend/components/auth/RegisterForm.tsx`
- `frontend/components/auth/LoginForm.tsx`
- `frontend/components/auth/ProtectedRoute.tsx`
- `frontend/lib/auth.ts` - Auth utilities

**Pages:**
```
/auth/register - Registration form
/auth/login - Login form
/auth/logout - Logout handler
/profile - User profile
```

### Phase 3: Document Ownership (Week 2)

**Tasks:**
1. Add user_id to uploaded_files table
2. Add user_id to comprehensive_learning table
3. Add user_id to chat_sessions table
4. Update upload endpoint to associate with user
5. Update generation endpoint to associate with user
6. Update chat endpoint to associate with user
7. Add access control checks to all endpoints

**Files to Modify:**
- `app/api/routes/upload.py` - Add user_id
- `app/api/routes/generate.py` - Add user_id
- `app/api/endpoints/chat.py` - Add user_id
- `app/services/access_control.py` - New file for access checks

**Database Migrations:**
```sql
-- Add user_id to existing tables
ALTER TABLE uploaded_files ADD COLUMN user_id UUID REFERENCES users(user_id);
ALTER TABLE comprehensive_learning ADD COLUMN user_id UUID REFERENCES users(user_id);
ALTER TABLE chat_sessions ADD COLUMN user_id UUID REFERENCES users(user_id);
```

### Phase 4: Document Library (Week 3)

**Tasks:**
1. Create library API endpoints
2. Implement document listing with pagination
3. Add search and filter functionality
4. Implement document deletion
5. Add favorites functionality
6. Create library frontend page
7. Add document cards with metadata

**Files to Create:**
- `app/api/endpoints/library.py` - Library endpoints
- `app/services/library_service.py` - Library logic
- `frontend/app/library/page.tsx` - Library page
- `frontend/components/library/DocumentCard.tsx`
- `frontend/components/library/DocumentList.tsx`
- `frontend/components/library/SearchBar.tsx`
- `frontend/components/library/FilterPanel.tsx`

**API Endpoints:**
```
GET    /api/library/documents
GET    /api/library/documents/:id
DELETE /api/library/documents/:id
PATCH  /api/library/documents/:id
POST   /api/library/documents/:id/favorite
GET    /api/library/stats
```

### Phase 5: Email Verification (Week 3-4)

**Tasks:**
1. Set up email service (SendGrid/Resend)
2. Create email templates
3. Implement email verification flow
4. Implement password reset flow
5. Add email verification UI
6. Add password reset UI

**Files to Create:**
- `app/services/email_service.py` - Email sending
- `app/templates/emails/verification.html` - Email template
- `app/templates/emails/password_reset.html` - Email template
- `app/api/endpoints/email_verification.py` - Verification endpoints
- `frontend/app/auth/verify-email/page.tsx`
- `frontend/app/auth/reset-password/page.tsx`

**API Endpoints:**
```
POST /api/auth/send-verification-email
GET  /api/auth/verify-email/:token
POST /api/auth/forgot-password
POST /api/auth/reset-password
```

### Phase 6: Production Deployment (Week 4)

**Tasks:**
1. Set up production database (Supabase/Neon)
2. Set up file storage (Cloudflare R2/S3)
3. Configure environment variables
4. Set up CI/CD pipeline
5. Deploy backend to Railway/Render
6. Deploy frontend to Vercel
7. Configure custom domain
8. Set up SSL certificates
9. Configure monitoring (Sentry)
10. Set up backups

**Deployment Checklist:**
- [ ] Environment variables configured
- [ ] Database migrations run
- [ ] File storage configured
- [ ] Email service configured
- [ ] HTTPS enabled
- [ ] CORS configured
- [ ] Rate limiting enabled
- [ ] Monitoring enabled
- [ ] Backups configured
- [ ] Error tracking enabled

---

## Part 6: Testing Strategy

### 6.1 Unit Tests

**Authentication:**
- Test password hashing
- Test JWT generation/verification
- Test token expiry
- Test rate limiting

**Access Control:**
- Test document ownership checks
- Test public document access
- Test unauthorized access

### 6.2 Integration Tests

**User Flow:**
1. Register → Verify Email → Login → Upload → Generate → View Library
2. Login → Upload → Share → Logout
3. Forgot Password → Reset → Login

### 6.3 Security Tests

- SQL injection attempts
- XSS attempts
- CSRF attempts
- Brute force login attempts
- Token manipulation attempts

---

## Part 7: Migration Strategy

### 7.1 Migrating Existing Data

**If you have existing documents without user_id:**

**Option A: Assign to Admin User**
```sql
-- Create admin user
INSERT INTO users (email, password_hash, name, is_verified)
VALUES ('admin@example.com', '$2b$12$...', 'Admin', TRUE);

-- Assign all existing documents to admin
UPDATE uploaded_files SET user_id = (SELECT user_id FROM users WHERE email = 'admin@example.com');
UPDATE comprehensive_learning SET user_id = (SELECT user_id FROM users WHERE email = 'admin@example.com');
```

**Option B: Delete Existing Data**
```sql
-- Clean slate
TRUNCATE uploaded_files CASCADE;
TRUNCATE comprehensive_learning CASCADE;
TRUNCATE chat_sessions CASCADE;
```

### 7.2 Backward Compatibility

**During Migration:**
- Make user_id nullable initially
- Add user_id gradually
- Once all data has user_id, make it NOT NULL

```sql
-- Step 1: Add nullable column
ALTER TABLE uploaded_files ADD COLUMN user_id UUID REFERENCES users(user_id);

-- Step 2: Assign user_id to existing records
UPDATE uploaded_files SET user_id = '...' WHERE user_id IS NULL;

-- Step 3: Make it NOT NULL
ALTER TABLE uploaded_files ALTER COLUMN user_id SET NOT NULL;
```

---

## Part 8: Future Enhancements

### 8.1 Social Features
- Share documents with classmates
- Collaborative study groups
- Comments and discussions
- Study streaks and achievements

### 8.2 Advanced Features
- Document versioning
- Export to PDF/Anki
- Mobile app (React Native)
- Offline mode (PWA)
- Voice input for questions
- AI study recommendations

### 8.3 Monetization (Optional)
- Free tier: 5 documents/month
- Pro tier: Unlimited documents, priority processing
- Team tier: Shared libraries, collaboration
- Enterprise: Custom deployment, SSO

---

## Summary

### Recommended Implementation Order:
1. ✅ **Week 1**: Backend authentication + Frontend auth pages
2. ✅ **Week 2**: Document ownership + Access control
3. ✅ **Week 3**: Document library + Email verification
4. ✅ **Week 4**: Production deployment + Testing

### Key Technologies:
- **Auth**: JWT + HTTP-only cookies + bcrypt
- **Database**: PostgreSQL (Supabase for production)
- **File Storage**: Cloudflare R2 or AWS S3
- **Email**: SendGrid or Resend
- **Deployment**: Railway (backend) + Vercel (frontend)

### Security Priorities:
1. Password hashing (bcrypt)
2. HTTPS only
3. Rate limiting
4. Input validation
5. Access control checks
6. Audit logging

### Cost:
- **Development**: Free (local PostgreSQL)
- **Small Production**: $5-10/month
- **Medium Production**: $60-70/month
- **Large Production**: $350-500/month

This plan provides a complete roadmap from prototype to production-ready multi-user system with proper authentication, authorization, and data management.
