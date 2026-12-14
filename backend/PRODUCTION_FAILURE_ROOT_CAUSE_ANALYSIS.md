# Production Failure Root Cause Analysis - magic-study.cn

**Date**: 2026-03-03
**Severity**: CRITICAL - Complete service outage
**Status**: ⚠️ DIAGNOSIS COMPLETE - FIXES REQUIRED

---

## Executive Summary

After deployment, the production website (magic-study.cn) experienced complete failure of all core functionality:
1. ❌ **Registration**: Not working
2. ❌ **Login**: Not working
3. ❌ **File Upload**: Not working (even for anonymous users)

**Root Cause**: Frontend production build is hardcoded to call `localhost:8000` instead of the production backend API, combined with CORS misconfiguration.

---

## What Happened: Timeline

### Before (Working State)
- ✅ Local development environment working perfectly
- ✅ Database migration applied to local database
- ✅ All features working on localhost

### After Deployment (Broken State)
- ❌ Production website completely non-functional
- ❌ Users cannot register, login, or upload
- ❌ All API calls failing silently or returning "not found" errors

---

## Root Cause Analysis

### Issue #1: Frontend Hardcoded to Localhost (CRITICAL)

**The Problem:**

The frontend was built WITHOUT setting the `NEXT_PUBLIC_API_URL` environment variable. This caused Next.js to bake `localhost:8000` into the production JavaScript bundle.

**Evidence from Production Build:**

```javascript
// From .next/server/chunks/ssr/app_test-image_page_tsx_3a7b328b._.js
let c=process.env.NEXT_PUBLIC_API_URL||"http://localhost:8000";
```

**What This Means:**

When users visit `magic-study.cn`:
1. Frontend loads from production server
2. Frontend tries to call `http://localhost:8000/api/...`
3. `localhost` on the user's browser = the user's computer, NOT the server
4. API calls fail completely (connection refused)
5. All functionality breaks

**Why This Wasn't Caught:**

- Local testing uses localhost for both frontend and backend
- The hardcoded localhost works perfectly in development
- Only breaks when frontend and backend are on different machines/domains

---

### Issue #2: CORS Configuration (SECONDARY)

**The Problem:**

Backend CORS settings only allow localhost origins:

```python
# backend/app/core/config.py line 22
BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
```

**What This Means:**

Even if the frontend pointed to the correct backend URL, the backend would REJECT the requests due to CORS policy.

**Required Fix:**

```python
BACKEND_CORS_ORIGINS: List[str] = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://magic-study.cn",
    "https://magic-study.cn",
    "http://www.magic-study.cn",
    "https://www.magic-study.cn"
]
```

---

### Issue #3: Production Architecture Unclear

**Questions That Need Answers:**

1. **Backend Deployment**: Where is the production backend running?
   - Same server as frontend?
   - Different server?
   - Cloud service?
   - Port 8000 publicly accessible?

2. **Domain Setup**: What should the API URL be?
   - `http://magic-study.cn:8000`?
   - `https://api.magic-study.cn`?
   - `https://magic-study.cn/api`?

3. **SSL/TLS**: Is HTTPS configured?
   - If frontend is HTTPS, backend MUST be HTTPS (mixed content block)

---

## Why Everything Broke "Overnight"

**User's Question**: "why one night, everything is not working, write a report tell me what happened that suddenly everything is not working after you make website work smoothly"

**Answer**:

Nothing broke overnight. **The deployment was never working correctly from the start.**

Here's what happened:

### Phase 1: UI Redesign Deployment
1. Made UI changes (Duolingo style colors, animations)
2. Built frontend: `npm run build`
3. Started frontend: `npm run start`
4. **MISTAKE**: Did not set `NEXT_PUBLIC_API_URL` environment variable before building

### Phase 2: First Test (Login)
1. User tried to login with `lyzgyh97@icloud.com`
2. Frontend called `localhost:8000` (hardcoded in build)
3. Local backend had database schema error (missing columns)
4. Login failed with "not found"

### Phase 3: Database Fix (Incomplete)
1. Fixed database schema on PRODUCTION server
2. But frontend still calls localhost (not production backend)
3. Fix didn't help because frontend wasn't calling production backend

### Phase 4: Registration Test
1. User tried to register
2. Frontend called `localhost:8000` (still hardcoded)
3. Registration endpoint works on localhost
4. But user accessing from `magic-study.cn` can't reach localhost
5. Gets "not found" error

### Phase 5: Upload Test
1. User tried to upload file
2. Same issue - frontend calls localhost
3. Upload fails

**The Pattern**: Every feature fails because the frontend is calling the wrong backend URL.

---

## Technical Deep Dive

### How Next.js Environment Variables Work

**CRITICAL UNDERSTANDING**:

```javascript
// In frontend/lib/api.ts
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
```

**Build Time** (when you run `npm run build`):
- Next.js reads `.env.local` and `.env.production`
- Replaces `process.env.NEXT_PUBLIC_API_URL` with actual value
- If not set, uses the fallback: `'http://localhost:8000'`
- **This value is BAKED into the JavaScript bundle**

**Runtime** (when user loads the page):
- The environment variable is ALREADY replaced
- Cannot be changed without rebuilding
- Hardcoded value is used for ALL API calls

**Example**:

```javascript
// Before build (source code)
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// After build WITHOUT environment variable
const API_BASE_URL = 'http://localhost:8000';

// After build WITH NEXT_PUBLIC_API_URL=http://magic-study.cn:8000
const API_BASE_URL = 'http://magic-study.cn:8000';
```

---

## How to Fix This: Step-by-Step

### Step 1: Determine Production Backend URL

**Option A**: Backend on same server, different port
```bash
NEXT_PUBLIC_API_URL=http://magic-study.cn:8000
```

**Option B**: Backend on subdomain
```bash
NEXT_PUBLIC_API_URL=https://api.magic-study.cn
```

**Option C**: Backend behind reverse proxy
```bash
NEXT_PUBLIC_API_URL=https://magic-study.cn/api
```

**Recommended**: Option B or C (use HTTPS for production)

---

### Step 2: Update Backend CORS Settings

Edit `backend/app/core/config.py`:

```python
class Settings(BaseSettings):
    # ... other settings ...

    # CORS - UPDATED for production
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",      # Local development
        "http://localhost:3001",       # Local development alt
        "http://magic-study.cn",       # Production HTTP
        "https://magic-study.cn",      # Production HTTPS
        "http://www.magic-study.cn",   # Production with www
        "https://www.magic-study.cn"   # Production HTTPS with www
    ]
```

---

### Step 3: Create Frontend Environment File

Create `frontend/.env.production`:

```bash
# Production environment variables
NEXT_PUBLIC_API_URL=http://magic-study.cn:8000

# OR if using HTTPS:
# NEXT_PUBLIC_API_URL=https://api.magic-study.cn
```

**NOTE**: The file name matters!
- `.env.local` = Used for `npm run dev` (development)
- `.env.production` = Used for `npm run build` (production)
- `NEXT_PUBLIC_` prefix = Exposed to browser (required for client-side code)

---

### Step 4: Rebuild Frontend with Correct Environment

```bash
cd /Users/yuzhe/Desktop/university-study-agent/frontend

# Clean previous build
rm -rf .next

# Build with production environment
npm run build

# Verify the API URL is correct in build
grep -r "http://magic-study.cn" .next/ | head -3
# Should see: let c="http://magic-study.cn:8000"

# Start production server
npm run start
```

---

### Step 5: Restart Backend with CORS Fix

```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend

# Restart backend to pick up new CORS settings
venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

### Step 6: Deploy to Production Server

**On the production server (magic-study.cn)**:

```bash
# 1. Pull latest code (with CORS fix)
cd /path/to/university-study-agent
git pull

# 2. Rebuild frontend with production environment
cd frontend
npm run build

# 3. Restart services
pm2 restart frontend-service
pm2 restart backend-service

# OR if using systemd:
sudo systemctl restart frontend-service
sudo systemctl restart backend-service
```

---

## Verification Checklist

After deploying fixes, verify:

### Backend Verification

```bash
# 1. Check backend is running and accessible
curl http://magic-study.cn:8000/
# Should return: {"message":"University Study Agent API","version":"1.0.0","status":"running"}

# 2. Check CORS headers
curl -H "Origin: http://magic-study.cn" \
     -H "Access-Control-Request-Method: POST" \
     -X OPTIONS \
     http://magic-study.cn:8000/api/auth/register -v
# Should see: Access-Control-Allow-Origin: http://magic-study.cn
```

### Frontend Verification

```bash
# 1. Inspect production build
grep -r "API_BASE_URL" frontend/.next/server/ | head -3
# Should show the production URL, NOT localhost

# 2. Check what the browser actually calls
# Open magic-study.cn in browser
# Open Developer Tools > Network tab
# Try to register
# Check the API call - should go to production URL
```

### End-to-End Testing

1. **Registration**: Create new account → Should succeed
2. **Login**: Login with new account → Should succeed
3. **Upload**: Upload file (logged in) → Should succeed
4. **Anonymous Upload**: Upload file (not logged in) → Should succeed

---

## Lessons Learned & Prevention

### 1. Environment Variables Must Be Set Before Build

**Wrong**:
```bash
npm run build  # Builds with default localhost
NEXT_PUBLIC_API_URL=... npm run start  # Too late, already built
```

**Right**:
```bash
NEXT_PUBLIC_API_URL=... npm run build  # Bakes into build
npm run start  # Uses the baked value
```

**OR** (Recommended):
```bash
# Create .env.production file
echo "NEXT_PUBLIC_API_URL=http://magic-study.cn:8000" > .env.production
npm run build  # Automatically reads .env.production
```

### 2. Test Deployment on Real Domain

**Don't just test**:
- localhost:3000 → localhost:8000 ✅

**Also test**:
- production-domain → production-backend ✅
- User's browser → production services ✅

### 3. Deployment Checklist

Before deploying to production:

- [ ] Verify environment variables are set correctly
- [ ] Check CORS allows production domain
- [ ] Build with production environment file
- [ ] Inspect build output to verify API URLs
- [ ] Test on actual production domain (not localhost)
- [ ] Check browser Network tab for API calls
- [ ] Monitor backend logs for incoming requests
- [ ] Test all critical flows (register, login, upload)

### 4. Architecture Documentation

Create a deployment architecture document showing:
- Frontend URL and port
- Backend URL and port
- Database connection
- CORS configuration
- SSL/TLS setup
- Reverse proxy configuration (if any)

---

## Immediate Action Items

### Critical (Do Now)

1. **Determine Production Backend URL**
   - Where is backend running?
   - What port?
   - Is it publicly accessible?

2. **Update CORS Configuration**
   - Add production domain to BACKEND_CORS_ORIGINS
   - Restart backend

3. **Create .env.production File**
   - Set NEXT_PUBLIC_API_URL to production backend
   - Commit to repository (this is not a secret)

4. **Rebuild Frontend**
   - `rm -rf .next`
   - `npm run build`
   - Verify API URL in build output

5. **Deploy and Test**
   - Deploy to production
   - Test from actual domain
   - Verify in browser Network tab

### Long-Term (Schedule)

1. **Implement Proper CI/CD**
   - Automated builds with correct environment
   - Deployment scripts
   - Rollback capability

2. **Add Monitoring**
   - Frontend error tracking (Sentry)
   - Backend API monitoring
   - CORS error alerts

3. **SSL/TLS Setup**
   - Use HTTPS for production
   - Prevent mixed content errors
   - Better security

4. **Database Migration System**
   - Use Alembic for schema changes
   - Automated migration on deployment
   - No manual ALTER TABLE commands

---

## Summary

**What Broke**: Frontend hardcoded to call localhost:8000

**Why It Broke**: Environment variable not set before building

**Impact**: Complete service outage on production

**Fix**: Set NEXT_PUBLIC_API_URL and rebuild frontend

**Prevention**: Use .env.production file and deployment checklist

---

**Report Generated**: 2026-03-03
**Next Steps**: Fix CORS, set environment variables, rebuild and redeploy

