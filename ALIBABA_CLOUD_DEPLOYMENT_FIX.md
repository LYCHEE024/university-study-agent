# Alibaba Cloud Deployment Fix - Immediate Actions Required

**Date**: 2026-03-03
**Status**: 🔧 READY TO DEPLOY

---

## Problem Summary

The production website (magic-study.cn) is not working because:
1. Frontend is hardcoded to call `localhost:8000` instead of production backend
2. CORS configuration doesn't allow production domain

**Root Cause**: Frontend was built without setting `NEXT_PUBLIC_API_URL` environment variable.

---

## Solution (3 Steps)

### Step 1: Update Local Files (COMPLETED ✅)

I've already updated these files on your local machine:
- ✅ Created `frontend/.env.production` with correct API URL
- ✅ Updated `backend/app/core/config.py` with production CORS settings

### Step 2: Rebuild Frontend (DO THIS NOW)

On your local machine, run these commands:

```bash
cd /Users/yuzhe/Desktop/university-study-agent/frontend

# Remove old build
rm -rf .next

# Build with production environment (uses .env.production)
npm run build

# Verify the API URL is correct (should show http://magic-study.cn, NOT localhost)
grep -r "magic-study.cn" .next/server/chunks/ | head -3
```

**Expected output**:
```
.next/server/chunks/...: let c="http://magic-study.cn"
```

**If you see `localhost:8000` instead, the build failed to use .env.production!**

### Step 3: Deploy to Alibaba Cloud

Now deploy the updated files to your server:

#### Option A: If you have rsync access

```bash
# Deploy backend (with CORS fix)
rsync -avz backend/app/core/config.py root@magic-study.cn:/path/to/backend/app/core/

# Deploy frontend build
rsync -avz frontend/.next/ root@magic-study.cn:/path/to/frontend/.next/
rsync -avz frontend/package.json root@magic-study.cn:/path/to/frontend/
rsync -avz frontend/node_modules/ root@magic-study.cn:/path/to/frontend/node_modules/

# Restart services
ssh root@magic-study.cn "systemctl restart magic-learning-backend && systemctl restart magic-learning-frontend"
```

#### Option B: If you use git + deployment script

```bash
# Commit the changes
git add frontend/.env.production backend/app/core/config.py
git commit -m "Fix: Add production environment config and CORS settings"
git push

# SSH into server and pull changes
ssh root@magic-study.cn
cd /path/to/university-study-agent

# Pull latest code
git pull

# Rebuild frontend on server
cd frontend
npm run build

# Restart services
sudo systemctl restart magic-learning-backend
sudo systemctl restart magic-learning-frontend

# OR if using PM2:
pm2 restart all
```

#### Option C: Manual upload via Alibaba Cloud console

1. **Upload backend config**:
   - Go to Alibaba Cloud ECS console
   - Connect to instance
   - Upload `backend/app/core/config.py` to `/path/to/backend/app/core/config.py`

2. **Rebuild frontend on server**:
   ```bash
   # Connect to server via Alibaba console
   cd /path/to/frontend

   # Create .env.production on server
   echo 'NEXT_PUBLIC_API_URL=http://magic-study.cn' > .env.production

   # Remove old build and rebuild
   rm -rf .next
   npm run build
   ```

3. **Restart services**:
   ```bash
   sudo systemctl restart magic-learning-backend
   sudo systemctl restart magic-learning-frontend
   ```

---

## Verification Steps

After deployment, verify the fix worked:

### 1. Check Backend is Running

```bash
curl http://magic-study.cn/api/
```

**Expected**: Should return JSON with "University Study Agent API"

### 2. Check Frontend Calls Correct URL

1. Open `http://magic-study.cn` in browser
2. Open Developer Tools (F12) > Network tab
3. Try to register a new account
4. Look at the network request
5. **Verify**: Request URL should be `http://magic-study.cn/api/auth/register`
   - ❌ **WRONG**: `http://localhost:8000/api/auth/register`
   - ✅ **CORRECT**: `http://magic-study.cn/api/auth/register`

### 3. Test All Functionality

- [ ] **Registration**: Create new account → Should succeed
- [ ] **Login**: Login with account → Should succeed
- [ ] **Upload**: Upload file (logged in) → Should succeed
- [ ] **Anonymous Upload**: Upload file (not logged in) → Should succeed

---

## Expected Nginx Configuration

Your nginx config should look like this:

```nginx
server {
    listen 80;
    server_name magic-study.cn;

    # Frontend (Next.js)
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API (FastAPI)
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**How this works:**
1. User visits `http://magic-study.cn` → Nginx → Frontend (port 3000)
2. Frontend calls `http://magic-study.cn/api/auth/register`
3. Nginx sees `/api` → Proxies to Backend (port 8000)
4. Backend processes request → Returns response
5. Response goes back through Nginx → Frontend → User

---

## Troubleshooting

### Problem: Still showing localhost in browser Network tab

**Solution**: Frontend build failed to use .env.production

```bash
# Make sure .env.production exists
cat frontend/.env.production

# Should show: NEXT_PUBLIC_API_URL=http://magic-study.cn

# Rebuild with verbose output
cd frontend
rm -rf .next
NEXT_PUBLIC_API_URL=http://magic-study.cn npm run build

# Redeploy
```

### Problem: CORS errors in browser console

**Error**: "Access-Control-Allow-Origin" header is missing

**Solution**: Backend CORS not updated or not restarted

```bash
# Verify backend has new CORS settings
ssh root@magic-study.cn
cd /path/to/backend
cat app/core/config.py | grep magic-study.cn

# Should show magic-study.cn in BACKEND_CORS_ORIGINS

# Restart backend
sudo systemctl restart magic-learning-backend
```

### Problem: 502 Bad Gateway

**Cause**: Backend or Frontend service not running

**Solution**:
```bash
# Check service status
sudo systemctl status magic-learning-backend
sudo systemctl status magic-learning-frontend

# Check if ports are listening
sudo netstat -tlnp | grep :3000
sudo netstat -tlnp | grep :8000

# Restart if needed
sudo systemctl restart magic-learning-backend magic-learning-frontend
```

---

## Quick Reference

### Local Machine Commands

```bash
# Build frontend with production config
cd frontend
rm -rf .next
npm run build

# Verify build
grep -r "magic-study.cn" .next/server/chunks/ | head -3
```

### Server Commands

```bash
# Restart services
sudo systemctl restart magic-learning-backend
sudo systemctl restart magic-learning-frontend

# Check logs
sudo journalctl -u magic-learning-backend -f
sudo journalctl -u magic-learning-frontend -f

# Check if services are running
curl http://localhost:8000/
curl http://localhost:3000/
```

---

## Files Changed

### frontend/.env.production (NEW FILE)
```bash
NEXT_PUBLIC_API_URL=http://magic-study.cn
```

### backend/app/core/config.py (UPDATED)
```python
BACKEND_CORS_ORIGINS: List[str] = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://magic-study.cn",        # ADDED
    "https://magic-study.cn",       # ADDED
    "http://www.magic-study.cn",    # ADDED
    "https://www.magic-study.cn"    # ADDED
]
```

---

**Next Steps:**
1. ✅ Files updated locally (DONE)
2. ⏳ Rebuild frontend locally → RUN NOW
3. ⏳ Deploy to Alibaba Cloud → RUN NOW
4. ⏳ Verify website works → TEST

**Estimated time to fix**: 5-10 minutes

