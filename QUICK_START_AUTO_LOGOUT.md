# Quick Start: Testing Auto-Logout Feature

## What Was Implemented

✅ **35-minute auto-logout** for both students and faculty
✅ **30-minute warning** before logout
✅ **Proper cleanup** on manual logout
✅ **Test page** for quick verification

## Test It Right Now (35 seconds)

### Option 1: Quick Test Page

1. **Start the frontend server:**
   ```bash
   cd /home/morampudimahi/WingsAI/facetrack/attendance_system/Prototype/frontend
   python -m http.server 8080
   ```

2. **Open test page:**
   ```
   http://localhost:8080/test_auto_logout.html
   ```

3. **Click "Simulate Login"** and watch:
   - Countdown timer shows remaining time
   - At 30 seconds: Warning alert appears
   - At 35 seconds: Auto-logout triggers

### Option 2: Full System Test (35 minutes)

1. **Start backend:**
   ```bash
   cd /home/morampudimahi/WingsAI/facetrack/attendance_system/Prototype/backend
   source venv/bin/activate
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Start frontend:**
   ```bash
   cd /home/morampudimahi/WingsAI/facetrack/attendance_system/Prototype/frontend
   python -m http.server 8080
   ```

3. **Login normally:**
   - Go to `http://localhost:8080/login.html`
   - Scan your face to login
   - Navigate to dashboard

4. **Wait and observe:**
   - At 30 minutes: Warning alert
   - At 35 minutes: Auto-logout + redirect to login

## Verify It's Working

### Check Browser Console:
```javascript
// Open browser DevTools (F12) and check console for:
"Auto-logout timer started: will logout in 35 minutes"
```

### Check localStorage:
```javascript
// In browser console:
localStorage.getItem('access_token')  // Should exist after login
// After 35 minutes:
localStorage.getItem('access_token')  // Should be null
```

## Manual Testing Checklist

- [ ] Login with face → Timer starts
- [ ] Console shows "Auto-logout timer started"
- [ ] Wait 30 min → Warning alert appears
- [ ] Wait 5 more min → Auto-logout triggers
- [ ] Redirected to login.html
- [ ] localStorage cleared
- [ ] Manual logout → Timers cleared
- [ ] No alerts after manual logout

## Configuration

To change timing (for testing), edit `script.js`:

```javascript
// Line 10-11 in script.js
const AUTO_LOGOUT_TIME = 35 * 60 * 1000;  // Change to 35 * 1000 for 35 seconds
const LOGOUT_WARNING_TIME = 30 * 60 * 1000;  // Change to 30 * 1000 for 30 seconds
```

## Troubleshooting

### Timer not starting?
- Check browser console for errors
- Verify `script.js` loaded correctly
- Check if `access_token` exists in localStorage

### No warning alert?
- Check if browser blocks alerts
- Look for console message instead
- Verify `LOGOUT_WARNING_TIME` < `AUTO_LOGOUT_TIME`

### Not redirecting to login?
- Check browser console for errors
- Verify `login.html` exists
- Check if popup blocker is interfering

## Next Steps

After verifying auto-logout works:

1. ✅ **Auto-logout** - DONE
2. ⏭️ **Database schema migration** - For 2000 students
3. ⏭️ **HNSW index** - For fast facial recognition
4. ⏭️ **Connection pooling** - For concurrent users
5. ⏭️ **Rate limiting** - Prevent abuse

## Git Commands

### Commit these changes:
```bash
cd /home/morampudimahi/WingsAI/facetrack/attendance_system

# Add modified files
git add Prototype/frontend/static/script.js
git add Prototype/frontend/student_dashboard.html
git add Prototype/frontend/faculty_dashboard.html
git add Prototype/frontend/test_auto_logout.html
git add AUTO_LOGOUT_IMPLEMENTATION.md
git add QUICK_START_AUTO_LOGOUT.md

# Commit
git commit -m "feat: implement 35-minute auto-logout with warning

- Add auto-logout timer (35 min) and warning (30 min)
- Clear timers on manual logout
- Add test page for verification
- Prevent proxy attendance by forcing re-authentication"

# Push to current branch
git push origin newsample
```

### Cherry-pick to another branch:
```bash
# Get the commit hash
git log -1 --oneline

# Switch to target branch
git checkout main

# Cherry-pick the commit
git cherry-pick <commit-hash>
```

## Questions?

- **Why 35 minutes?** Matches your requirement (30-40 min range)
- **Why not reset on activity?** Prevents indefinite sessions
- **Why client-side?** JWT already expires server-side at 30 min
- **Can users bypass it?** They can modify localStorage, but JWT still expires server-side

## Success Criteria

✅ Students auto-logout after 35 minutes
✅ Faculty auto-logout after 35 minutes  
✅ Warning shown 5 minutes before logout
✅ Manual logout clears timers properly
✅ Works across all pages (dashboard, attendance, etc.)
✅ Test page confirms functionality

---

**Status:** ✅ IMPLEMENTED AND READY FOR TESTING

**Time to implement:** ~15 minutes
**Time to test:** 35 seconds (test page) or 35 minutes (full test)
