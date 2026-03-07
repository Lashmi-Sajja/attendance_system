# Anti-Spoofing Liveness Detection Feature

**Date**: March 7, 2026  
**Feature**: Zoom + Liveness Detection for Faculty Scan

---

## Feature Overview

Add anti-spoofing capabilities to the faculty verification step during attendance marking. Students must zoom in on the faculty's face and wait for liveness detection (blink or head movement) before attendance is marked.

## Workflow

1. **Faculty Position**: Faculty stands at the center/front of the classroom
2. **Student Action**: All students simultaneously open the attendance marking feature on their devices
3. **Zoom Requirement**: Students must zoom their camera close enough to the faculty's face (proximity verification)
4. **Liveness Detection**: System detects faculty blink or head movement (anti-spoofing)
5. **Auto-Submit**: Once both conditions are met, attendance is automatically submitted
6. **Fallback**: Manual attendance override available for technical failures

## Key Benefits

### Security
- Prevents photo/video spoofing attacks
- Ensures students are physically present in the classroom (must be close enough to zoom)
- Verifies faculty is physically present in real-time
- Adds liveness verification without complex hardware

### Practicality
- **Parallel Processing**: All students scan simultaneously (no queue)
- **Time Efficient**: Takes ~30-45 seconds total for entire class
- **Non-Disruptive**: Faculty stays at natural teaching position
- **Scalable**: Works equally well for 10 or 100 students

### User Experience
- Natural workflow for classroom setting
- Clear visual feedback guides students
- Auto-capture reduces user interaction
- Existing manual override handles edge cases

---

## Technical Approach

### Frontend Implementation

**Components**:
1. **Liveness Detection Module** (`liveness.js`)
   - Eye Aspect Ratio (EAR) calculation for blink detection
   - Nose position tracking for head movement detection
   - Zoom level validation (face bounding box size)

2. **Enhanced Faculty Scan Page**
   - Real-time detection loop (not single capture)
   - Visual feedback indicators (zoom status, liveness status)
   - Auto-submission when conditions met
   - Retry mechanism (3 attempts)

**Detection Thresholds** (Lenient for MVP):
- Minimum face width: 120px (allows back-row students)
- Eye Aspect Ratio: < 0.25 for blink
- Head movement: > 15px displacement
- Detection confidence: > 0.5 (lowered for varied lighting)
- Capture window: 15-20 seconds

### Backend Implementation

**Changes**: Minimal to none
- Existing `/verify-faculty` endpoint handles verification
- Current authentication and session validation remain unchanged
- Optional: Add logging for liveness-enabled scans

---

## Challenges & Solutions

### Challenge 1: Concurrent Server Load
**Issue**: 50-100 simultaneous requests  
**Solution**: 
- FastAPI's async nature handles concurrency
- PostgreSQL connection pooling (verify pool size ~20-30)
- Existing infrastructure should handle this load

### Challenge 2: Network Reliability
**Issue**: Classroom WiFi congestion  
**Solution**:
- Automatic retry with exponential backoff (3 attempts)
- Clear status messages
- Extended session window (2-3 minutes)
- Manual override as fallback ✅ (already exists)

### Challenge 3: Distance/Zoom Variability
**Issue**: Back-row students can't zoom enough  
**Solution**:
- Lenient zoom threshold (120px face width)
- Faculty can move around classroom
- Clear "Move closer" feedback
- Manual override for genuine failures ✅

### Challenge 4: Liveness Timing
**Issue**: Faculty might not blink during specific student's capture  
**Solution**:
- 15-20 second capture window (continuous detection)
- Accept either blink OR movement (not both)
- Faculty instruction: "Look around naturally"
- Real-time feedback to students

### Challenge 5: False Negatives
**Issue**: Legitimate users failing due to technical issues  
**Solution**:
- 3 retry attempts allowed
- Manual attendance override ✅ (already exists)
- Clear error messages with troubleshooting tips
- Lowered detection thresholds

### Challenge 6: Camera Quality Variance
**Issue**: Different phone models, camera capabilities  
**Solution**:
- Adaptive thresholds based on detection quality
- Graceful degradation (lower requirements if needed)
- Test with various devices and adjust

### Challenge 7: Lighting Conditions
**Issue**: Poor classroom lighting  
**Solution**:
- Lower confidence thresholds (0.5 instead of 0.7)
- Provide lighting tips in UI
- Accept slightly lower quality detections

---

## Implementation Phases

### Phase 1: MVP (Current Implementation)
- ✅ Zoom detection (face size validation)
- ✅ Blink detection (Eye Aspect Ratio)
- ✅ Visual feedback UI (zoom status, liveness status)
- ✅ Auto-capture and submit
- ✅ Retry mechanism (3 attempts)
- ✅ Integration with existing verify-faculty endpoint

### Phase 2: Enhancements (Future)
- Head movement as alternative to blink
- Random challenges (look left/right, smile)
- Improved UI animations
- Performance analytics

### Phase 3: Production Hardening (Future)
- Backend optimization for high concurrency
- Comprehensive error handling
- Advanced spoofing detection
- Audit logging and reporting

---

## Design Decisions

### Why This Approach?

**Zoom Requirement**:
- Proves physical proximity (student must be in classroom)
- Improves face detection quality
- Natural deterrent against remote spoofing

**Blink Detection**:
- Simple, fast, and reliable
- Natural human behavior (no awkward poses)
- Hard to spoof with static photos
- Works with face-api.js landmarks

**Continuous Detection Loop**:
- More reliable than single-frame capture
- Gives faculty time to perform natural movements
- Better user experience (auto-capture)

**Lenient Thresholds**:
- Prioritizes usability over perfect security
- Reduces false negatives
- Manual override handles edge cases
- Good enough to deter casual fraud

### Why Not More Complex Solutions?

**Rejected: Depth Sensing**
- Requires specialized hardware (not available on all phones)
- Adds complexity without proportional benefit

**Rejected: Multiple Random Challenges**
- Too much friction for daily use
- Faculty cooperation burden too high
- Simple blink/movement is sufficient deterrent

**Rejected: Server-Side Processing**
- Violates privacy-first architecture
- Increases latency and server load
- Client-side processing already works well

---

## Success Criteria

### Technical
- ✅ 90%+ successful attendance marking rate
- ✅ < 3 second processing time per student
- ✅ Works on devices 2+ years old
- ✅ Handles 100 concurrent requests

### User Experience
- ✅ Clear instructions and feedback
- ✅ < 30 seconds total time for student
- ✅ < 1 minute total time for entire class
- ✅ Minimal faculty burden

### Security
- ✅ Blocks static photo attacks
- ✅ Blocks simple video replay attacks
- ✅ Verifies physical proximity
- ✅ Maintains audit trail

---

## Testing Plan

### Unit Testing
- Zoom detection with various face sizes
- Blink detection with different EAR values
- Head movement detection with position changes

### Integration Testing
- Full workflow from camera start to attendance marked
- Retry mechanism on failures
- Manual override fallback

### Real-World Testing
- Test in actual classroom with various lighting
- Test with different phone models (budget to flagship)
- Test from different distances (front row, back row)
- Test with faculty wearing glasses, masks, etc.

### Load Testing
- Simulate 50-100 concurrent requests
- Verify database performance
- Check for race conditions

---

## Maintenance & Monitoring

### Metrics to Track
- Success rate per session
- Average time to complete scan
- Failure reasons (zoom, liveness, network)
- Manual override frequency

### Adjustments
- Tune thresholds based on real usage data
- Update instructions based on common failure patterns
- Optimize for most common phone models in use

---

## Future Enhancements

### Potential Additions
- Multiple liveness challenges (random selection)
- Adaptive thresholds based on device capabilities
- Offline mode with sync when connection restored
- Voice confirmation as additional factor
- Geofencing for additional location verification

### Advanced Anti-Spoofing
- Texture analysis (detect printed photos)
- Motion consistency checks (detect video loops)
- 3D depth estimation (where hardware supports)
- Challenge-response system (faculty performs specific action)

---

## Conclusion

This anti-spoofing feature significantly improves attendance system security while maintaining practical usability in real classroom environments. The combination of zoom requirements and liveness detection creates a strong deterrent against casual fraud while keeping the process fast and user-friendly.

The existing manual override system provides a safety net for technical failures, making this enhancement low-risk and high-reward.
