# How to Deploy the Fix to Alibaba Cloud Server

**Problem**: Website calls localhost:8000 instead of production backend
**Solution**: Deploy the rebuilt frontend with correct production URL

---

## Prerequisites

Before starting, you need to know:
1. How do you access your Alibaba Cloud server? (SSH, Web console, FTP?)
2. Where is the project installed on the server? (e.g., `/var/www/magic-learning/`)
3. How are services started? (systemd, PM2, or manual?)

---

## OPTION 1: Deploy via SSH (Recommended)

### Step 1: Connect to your Alibaba Cloud server

```bash
# From your Mac, connect to the server
ssh root@magic-study.cn

# If SSH key verification fails, you may need to add the server to known hosts
ssh-keyscan -H magic-study.cn >> ~/.ssh/known_hosts
ssh root@magic-study.cn
```

### Step 2: Find where the project is installed

```bash
# Common locations:
ls /var/www/
ls /home/
ls /root/

# Or search for it:
find / -name "magic-learning" -type d 2>/dev/null
find / -name "university-study-agent" -type d 2>/dev/null
```

Let's assume it's at `/var/www/magic-learning/` (replace with your actual path)

### Step 3: Update backend CORS configuration

```bash
# Go to project directory
cd /var/www/magic-learning/backend

# Backup the current config
cp app/core/config.py app/core/config.py.backup

# Edit the config file
nano app/core/config.py
# OR
vi app/core/config.py
```

**Find this line** (around line 22):
```python
BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
```

**Replace with**:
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

Save and exit (in nano: Ctrl+X, then Y, then Enter)

### Step 4: Update frontend environment configuration

```bash
# Go to frontend directory
cd /var/www/magic-learning/frontend

# Create .env.production file
echo 'NEXT_PUBLIC_API_URL=http://magic-study.cn' > .env.production

# Verify it was created
cat .env.production
```

Should show: `NEXT_PUBLIC_API_URL=http://magic-study.cn`

### Step 5: Rebuild the frontend

```bash
# Still in frontend directory
# Remove old build
rm -rf .next

# Rebuild with production environment
npm run build

# This will take 30-60 seconds
# Wait for "Compiled successfully" message
```

### Step 6: Restart the services

**If using systemd:**
```bash
# Restart backend
sudo systemctl restart magic-learning-backend

# Restart frontend
sudo systemctl restart magic-learning-frontend

# Check status
sudo systemctl status magic-learning-backend
sudo systemctl status magic-learning-frontend
```

**If using PM2:**
```bash
# Restart all services
pm2 restart all

# Check status
pm2 list
pm2 logs
```

**If services are run manually:**
```bash
# Find and kill the processes
lsof -ti:3000 | xargs kill -9
lsof -ti:8000 | xargs kill -9

# Start backend
cd /var/www/magic-learning/backend
nohup python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &

# Start frontend
cd /var/www/magic-learning/frontend
nohup npm run start &
```

### Step 7: Verify it works

```bash
# Test backend is running
curl http://localhost:8000/
# Should return: {"message":"University Study Agent API","version":"1.0.0","status":"running"}

# Test frontend is running
curl http://localhost:3000/
# Should return HTML content

# Exit SSH
exit
```

### Step 8: Test from your browser

1. Open `http://magic-study.cn` in browser
2. Press F12 to open Developer Tools
3. Go to "Network" tab
4. Try to register a new account
5. **Check the request URL** - should be `http://magic-study.cn/api/auth/register`
   - ✅ If it shows `magic-study.cn` → SUCCESS!
   - ❌ If it shows `localhost:8000` → Frontend rebuild failed

---

## OPTION 2: Deploy via Alibaba Cloud Web Console

### Step 1: Login to Alibaba Cloud Console

1. Go to https://ecs.console.aliyun.com/
2. Login with your account
3. Find your ECS instance
4. Click "Connect" → "VNC Connection" or "Connect"

### Step 2: Follow the same steps as Option 1

Once connected via web console, follow **Option 1, Steps 2-8**

---

## OPTION 3: Deploy from Your Mac (Upload Files)

If you can't SSH, you can upload the files manually:

### Step 1: On your Mac, compress the files

```bash
cd /Users/yuzhe/Desktop/university-study-agent

# Compress the rebuilt frontend
tar -czf frontend-build.tar.gz frontend/.next frontend/.env.production

# Compress the backend config
tar -czf backend-config.tar.gz backend/app/core/config.py
```

### Step 2: Upload to server

**Using Alibaba Cloud Console File Upload:**
1. Go to ECS Console
2. Connect to instance
3. Use the file upload feature to upload `frontend-build.tar.gz` and `backend-config.tar.gz`

**OR using SCP (if SSH works):**
```bash
# Upload frontend
scp frontend-build.tar.gz root@magic-study.cn:/tmp/

# Upload backend config
scp backend-config.tar.gz root@magic-study.cn:/tmp/
```

### Step 3: Extract on the server

```bash
# SSH or connect via web console
ssh root@magic-study.cn

# Extract frontend
cd /var/www/magic-learning/frontend
tar -xzf /tmp/frontend-build.tar.gz --strip-components=1

# Extract backend config
cd /var/www/magic-learning/backend
tar -xzf /tmp/backend-config.tar.gz --strip-components=1

# Clean up
rm /tmp/frontend-build.tar.gz /tmp/backend-config.tar.gz
```

### Step 4: Restart services (same as Option 1, Step 6)

---

## Troubleshooting

### Problem 1: Can't connect via SSH

**Solution**:
1. Check if SSH port (22) is open in Alibaba Cloud Security Group
2. Try connecting via Alibaba Cloud Web Console instead
3. Reset server password in Alibaba Cloud Console if needed

### Problem 2: Don't know where project is installed

**Solution**:
```bash
# Search for package.json (frontend)
find / -name "package.json" -path "*/magic-learning/*" 2>/dev/null

# Search for app/main.py (backend)
find / -name "main.py" -path "*/app/*" 2>/dev/null
```

### Problem 3: Services won't restart

**Solution**:
```bash
# Check what's running on the ports
sudo lsof -i:3000
sudo lsof -i:8000

# Force kill if needed
sudo lsof -ti:3000 | xargs sudo kill -9
sudo lsof -ti:8000 | xargs sudo kill -9

# Then restart
```

### Problem 4: npm: command not found

**Solution**:
```bash
# Install Node.js if missing
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Verify
node --version
npm --version
```

### Problem 5: Still shows localhost in browser

**Solution**: Frontend rebuild failed or browser cached old version
```bash
# On server, check if .env.production exists
cat /var/www/magic-learning/frontend/.env.production

# Rebuild again with verbose output
cd /var/www/magic-learning/frontend
rm -rf .next
NEXT_PUBLIC_API_URL=http://magic-study.cn npm run build

# Clear browser cache or try incognito mode
```

---

## Quick Checklist

Before deployment:
- [ ] Know how to access server (SSH, web console, or FTP)
- [ ] Know where project is installed
- [ ] Know how to restart services

After deployment:
- [ ] Backend config updated with CORS
- [ ] Frontend .env.production created
- [ ] Frontend rebuilt (removed .next, ran npm run build)
- [ ] Services restarted
- [ ] Tested in browser Network tab

---

## What If You Don't Have Access?

If you don't have direct server access:

1. **Contact your hosting provider** to:
   - Update `backend/app/core/config.py` with new CORS settings
   - Create `frontend/.env.production` file
   - Rebuild frontend with `npm run build`
   - Restart services

2. **OR** give me temporary access:
   - SSH credentials
   - Server IP
   - Project location

---

## Expected Result After Deployment

✅ Register works
✅ Login works
✅ Upload works
✅ Browser Network tab shows: `http://magic-study.cn/api/...`
❌ NO MORE `localhost:8000`

---

**Need help with a specific step? Tell me:**
1. Which option you're using (SSH, web console, or upload)
2. Where you're stuck
3. Any error messages you see
