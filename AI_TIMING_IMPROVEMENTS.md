# AI Traffic Signal Timing Improvements

## Problem
Vehicles were only moving 4-5 at a time during green phases because signal timings were too short (often just default fallbacks).

## Solution
Enhanced the AI system to:
1. **Request proper timings from Gemini**: The AI backend now explicitly asks Gemini to analyze vehicle queues and calculate realistic green/red durations.
2. **Structured timing fields**: AI responses now include `greenDuration` and `redDuration` fields with numeric values.
3. **Intelligent duration extraction**: Frontend extracts numeric durations prioritizing:
   - Structured AI fields (greenDuration/redDuration) if available
   - Parsed timing strings (e.g., "green: 35s, red: 20s")
   - Estimated values based on detector flow data or vehicle counts

## Changes Made

### Backend (ai_server.py)
- **Line 35-86**: Enhanced prompt to explicitly request realistic signal timing based on:
  - Observed vehicle queue lengths in the image
  - Flow rate calculations
  - Typical cycle lengths (40-90 seconds)
  - Min/Max constraints (green: 10-60s, red: 5-40s)
- **Line 102-108**: Updated JSON response format to include:
  - `greenDuration`: integer seconds for green phase
  - `redDuration`: integer seconds for red phase
  - `timingRationale`: explanation of timing calculation

### Frontend (js/ai_suggestion.js)
- **Line 18-37**: New `extractTimingDurations(signal)` function:
  - Checks structured fields first (`greenDuration`, `redDuration`)
  - Falls back to parsing timing string
  - Returns numeric durations with source tracking
- **Line 1113-1144**: Updated `applyAllRecommendations()` to:
  - Use new extraction function
  - Always obtain numeric durations (AI or estimated)
  - Log durations with each signal application
  - Start controllers with realistic timings

## Key Improvements

### Traffic Flow
- Longer green phases allow more vehicles to pass per cycle
- Properly calculated cycles prevent gridlock
- Timings adapt to observed congestion

### Synchronization
- All timing calculations use simulation `time` (respects timewarp)
- Periodic enforcement prevents external interference
- Manual overrides still work (clicking TL stops AI control)

### Visibility
- Console logs show actual durations used (AI vs. estimated)
- Application log displays G=Xs R=Ys for each signal
- Can track whether timing came from AI or detector data

## Testing Checklist

1. **Run Analysis**:
   ```bash
   python app.py
   python ai_server.py  # in separate terminal
   ```
   Open simulation page, run AI analysis

2. **Check Signal Timings**:
   - Open browser DevTools (F12)
   - Click "Apply All Recommendations"
   - Look for messages: "✓ Traffic light applied with G=XXs R=XXs"

3. **Observe Vehicle Flow**:
   - With green phase, count vehicles passing through signal
   - Should be 10-30+ vehicles per cycle (depending on demand)
   - Red phase should completely stop vehicles

4. **Verify Synchronization**:
   - Pause/play simulation - cycles should sync to simulation time
   - Change timewarp slider - cycles should scale accordingly
   - Manual click on TL - AI control should stop

## Example Expected Behavior

- **Light traffic**: green: 15s, red: 15s (cycle 30s)
- **Heavy traffic**: green: 35-45s, red: 20s (cycle 55-65s)
- **Very heavy**: green: 50-60s, red: 20-30s (cycle 80-90s)

More vehicles should pass during each green phase, resulting in more realistic traffic flow and better congestion relief.
