# How to Keep Services Running

## IMPORTANT: Understand Local vs Production

### Local Development (Your Mac)
- URL: `http://localhost:3000`
- Only accessible from your computer
- For testing and development
- Services stop when terminal closes

### Production (Alibaba Cloud)
- URL: `http://magic-study.cn`
- Accessible from anywhere
- Live website for users
- **THIS IS WHAT NEEDS TO BE FIXED**

---

## Option 1: Keep Local Services Running Persistently

### Method A: Using nohup (Simple)

**1. Stop all existing processes:**
```bash
# Kill all node processes
lsof -ti:3000 | xargs kill -9 2>/dev/null
lsof -ti:8000 | xargs kill -9 2>/dev/null
```

**2. Start backend with nohup:**
```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend
nohup venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
echo "Backend PID: $!"
```

**3. Start frontend with nohup:**
```bash
cd /Users/yuzhe/Desktop/university-study-agent/frontend
nohup npm run start > frontend.log 2>&1 &
echo "Frontend PID: $!"
```

**4. Check status:**
```bash
# Check if running
curl http://localhost:8000/
curl http://localhost:3000/

# View logs
tail -f /Users/yuzhe/Desktop/university-study-agent/backend/backend.log
tail -f /Users/yuzhe/Desktop/university-study-agent/frontend/frontend.log
```

**5. To stop services later:**
```bash
lsof -ti:3000 | xargs kill
lsof -ti:8000 | xargs kill
```

### Method B: Using PM2 (Professional)

**1. Install PM2 globally:**
```bash
npm install -g pm2
```

**2. Create PM2 ecosystem file:**
```bash
cd /Users/yuzhe/Desktop/university-study-agent
cat > ecosystem.config.js << 'EOF'
module.exports = {
  apps: [
    {
      name: 'backend',
      cwd: './backend',
      script: 'venv/bin/uvicorn',
      args: 'app.main:app --host 0.0.0.0 --port 8000',
      interpreter: 'none'
    },
    {
      name: 'frontend',
      cwd: './frontend',
      script: 'npm',
      args: 'run start'
    }
  ]
};
EOF
```

**3. Start with PM2:**
```bash
pm2 start ecosystem.config.js
pm2 save          # Save process list
pm2 startup       # Auto-start on Mac reboot
```

**4. Manage services:**
```bash
pm2 list          # View all services
pm2 logs          # View logs
pm2 restart all   # Restart services
pm2 stop all      # Stop services
pm2 delete all    # Remove services
```

---

## Option 2: Fix Production Website (RECOMMENDED)

**This is what you ACTUALLY need to do to fix `http://magic-study.cn`:**

### Step 1: SSH into Alibaba Cloud Server

```bash
ssh root@magic-study.cn
```

If SSH fails, use Alibaba Cloud Web Console:
1. Go to https://ecs.console.aliyun.com/
2. Find your instance
3. Click "Connect" → "VNC Connection"

### Step 2: Find Project Location

```bash
# Search for project
find / -name "magic-learning" -type d 2>/dev/null
# OR
find / -name "package.json" -path "*/magic-learning/*" 2>/dev/null
```

Let's assume it's at `/var/www/magic-learning/`

### Step 3: Update Backend CORS

```bash
cd /var/www/magic-learning/backend
nano app/core/config.py
```

Change line 22 from:
```python
BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
```

To:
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

Save: `Ctrl+X`, then `Y`, then `Enter`

### Step 4: Create Frontend Environment File

```bash
cd /var/www/magic-learning/frontend
echo 'NEXT_PUBLIC_API_URL=http://magic-study.cn' > .env.production
cat .env.production  # Verify
```

### Step 5: Rebuild Frontend

```bash
# Still in frontend directory
rm -rf .next
npm run build
```

Wait for "Compiled successfully" message.

### Step 6: Restart Services

**If using PM2:**
```bash
pm2 restart all
pm2 list
```

**If using systemd:**
```bash
sudo systemctl restart magic-learning-backend
sudo systemctl restart magic-learning-frontend
sudo systemctl status magic-learning-backend
sudo systemctl status magic-learning-frontend
```

**If running manually:**
```bash
# Kill old processes
lsof -ti:3000 | xargs kill -9
lsof -ti:8000 | xargs kill -9

# Start backend
cd /var/www/magic-learning/backend
nohup python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &

# Start frontend
cd /var/www/magic-learning/frontend
nohup npm run start > frontend.log 2>&1 &
```

### Step 7: Test Production Website

```bash
# On the server
curl http://localhost:8000/
curl http://localhost:3000/
```

Then open `http://magic-study.cn` in your browser and test:
1. Registration
2. Login
3. Upload

Check browser Network tab (F12) - requests should go to `magic-study.cn`, not `localhost:8000`.

---

## Which Option Should You Choose?

### If you want to fix the LIVE WEBSITE (magic-study.cn):
→ **Use Option 2** (Deploy to Alibaba Cloud)

### If you want local development to stay running:
→ **Use Option 1, Method A** (nohup) - Simple and quick
→ **Use Option 1, Method B** (PM2) - Professional, auto-restart on reboot

---

## Current Status

✅ Local services are running but will stop when terminal closes
❌ Production website (magic-study.cn) still calls localhost:8000
❌ Users cannot register/login/upload on magic-study.cn

**Next Step**: Deploy to Alibaba Cloud to fix production website.
